"""Material personal (ticket 15): subida, ingesta asíncrona, aislamiento, borrado y consulta MaIA.

Seams: la API HTTP `/api/v1/material-personal` con almacén, ejecutor de ingesta y proveedores
LLM falsos (sin silver-moose ni llave de Gemini).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient

from estudiamx_api.config import Settings
from estudiamx_api.maia.gasto import LibroGastoEnMemoria
from estudiamx_api.maia.servicio import ConfigMaia, MaiaService
from estudiamx_api.main import create_app
from estudiamx_api.material.almacen import AlmacenEnMemoria
from estudiamx_api.material.repositorio import RepositorioMaterialEnMemoria
from estudiamx_api.material.servicio import ConfigMaterial, MaterialService
from estudiamx_api.repository import InMemoryAspiranteRepository
from pdf_fixtures import pdf_con_paginas
from test_maia_servicio import ProveedorFalso

SECRET = "material-personal-test-secret-min-32-bytes"
EMAIL_A = "mafer@ejemplo.mx"
EMAIL_B = "otro@ejemplo.mx"
BASE = "/api/v1/material-personal"


class EjecutorManual:
    """Encola las tareas de ingesta para correrlas cuando la prueba lo decida."""

    def __init__(self) -> None:
        self.pendientes: list[Callable[[], None]] = []

    def __call__(self, tarea: Callable[[], None]) -> None:
        self.pendientes.append(tarea)

    def correr(self) -> None:
        while self.pendientes:
            self.pendientes.pop(0)()


def _token(sub: str, email: str) -> str:
    now = datetime.now(tz=UTC)
    return jwt.encode(
        {
            "sub": sub,
            "email": email,
            "aud": "authenticated",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
        },
        SECRET,
        algorithm="HS256",
    )


class Entorno:
    def __init__(self, *, local=None, respaldo=None, config_maia=None, config_material=None):
        self.almacen = AlmacenEnMemoria()
        self.repo = RepositorioMaterialEnMemoria()
        self.ejecutor = EjecutorManual()
        self.libro = LibroGastoEnMemoria()
        self.material = MaterialService(
            repositorio=self.repo,
            almacen=self.almacen,
            ejecutor=self.ejecutor,
            config=config_material or ConfigMaterial(),
        )
        maia = MaiaService(
            local=local,
            respaldo=respaldo,
            libro=self.libro,
            config=config_maia or ConfigMaia(),
        )
        app = create_app(
            settings=Settings(supabase_jwt_secret=SECRET),
            repository=InMemoryAspiranteRepository(whitelisted_emails={EMAIL_A, EMAIL_B}),
            maia_service=maia,
            material_service=self.material,
        )
        self.client = TestClient(app)
        self.id_a, self.id_b = str(uuid4()), str(uuid4())
        self.h_a = {"Authorization": f"Bearer {_token(self.id_a, EMAIL_A)}"}
        self.h_b = {"Authorization": f"Bearer {_token(self.id_b, EMAIL_B)}"}

    def subir(self, headers, contenido: bytes, nombre: str = "guia.pdf", tipo="application/pdf"):
        return self.client.post(
            BASE,
            params={"nombre": nombre},
            content=contenido,
            headers={**headers, "Content-Type": tipo},
        )


def _parsear_sse(cuerpo: str) -> list[tuple[str, dict]]:
    eventos = []
    for bloque in cuerpo.strip().split("\n\n"):
        nombre, datos = "message", ""
        for linea in bloque.splitlines():
            if linea.startswith("event:"):
                nombre = linea[6:].strip()
            elif linea.startswith("data:"):
                datos += linea[5:].strip()
        if datos:
            eventos.append((nombre, json.loads(datos)))
    return eventos


PDF_BIOLOGIA = pdf_con_paginas(
    [
        "La fotosintesis ocurre en los cloroplastos.\nLa clorofila absorbe luz roja y azul.",
        "La respiracion celular ocurre en las mitocondrias.\nProduce ATP a partir de glucosa.",
    ]
)


# ---------------------------------------------------------------------------
# Subida e ingesta asíncrona
# ---------------------------------------------------------------------------
def test_subir_pdf_responde_procesando_y_la_ingesta_asincrona_lo_deja_listo() -> None:
    env = Entorno()

    res = env.subir(env.h_a, PDF_BIOLOGIA, "Guia UNAM biologia.pdf")

    assert res.status_code == 202
    creado = res.json()
    assert creado["estado"] == "procesando"
    assert creado["nombre_archivo"] == "Guia UNAM biologia.pdf"
    assert creado["tamano_bytes"] == len(PDF_BIOLOGIA)

    # La navegación no se bloquea: el listado responde mientras la ingesta sigue pendiente.
    listado = env.client.get(BASE, headers=env.h_a).json()
    assert [m["estado"] for m in listado["materiales"]] == ["procesando"]

    env.ejecutor.correr()

    listado = env.client.get(BASE, headers=env.h_a).json()
    (material,) = listado["materiales"]
    assert material["id"] == creado["id"]
    assert material["estado"] == "listo"
    assert material["paginas"] == 2
    assert material["fragmentos"] >= 1


def test_se_pueden_subir_varios_pdfs_y_cada_uno_tiene_su_estado() -> None:
    env = Entorno()
    env.subir(env.h_a, PDF_BIOLOGIA, "biologia.pdf")
    env.subir(
        env.h_a,
        pdf_con_paginas(["Historia de Mexico: la Independencia inicia en 1810."]),
        "historia.pdf",
    )
    env.ejecutor.correr()

    nombres = {
        m["nombre_archivo"]: m["estado"]
        for m in env.client.get(BASE, headers=env.h_a).json()["materiales"]
    }
    assert nombres == {"biologia.pdf": "listo", "historia.pdf": "listo"}


def test_pdf_sin_texto_seleccionable_termina_en_error_con_mensaje_claro() -> None:
    env = Entorno()
    creado = env.subir(env.h_a, pdf_con_paginas(["", ""]), "escaneo.pdf").json()
    env.ejecutor.correr()

    material = env.client.get(f"{BASE}/{creado['id']}", headers=env.h_a).json()
    assert material["estado"] == "error"
    assert "texto seleccionable" in material["error"]


def test_archivo_corrupto_termina_en_error_sin_tumbar_la_api() -> None:
    env = Entorno()
    creado = env.subir(env.h_a, b"%PDF-1.4\nesto no es un pdf real", "roto.pdf").json()
    env.ejecutor.correr()

    material = env.client.get(f"{BASE}/{creado['id']}", headers=env.h_a).json()
    assert material["estado"] == "error"
    assert env.client.get("/health").status_code == 200


def test_solo_se_aceptan_pdfs() -> None:
    env = Entorno()
    res = env.subir(env.h_a, b"hola mundo", "notas.txt", tipo="text/plain")
    assert res.status_code == 422
    disfrazado = env.subir(env.h_a, b"MZ\x90\x00 ejecutable", "guia.pdf")
    assert disfrazado.status_code == 422
    assert env.almacen.objetos == {}


def test_pdf_que_excede_el_limite_de_tamano_se_rechaza_con_413() -> None:
    env = Entorno(config_material=ConfigMaterial(max_bytes=len(PDF_BIOLOGIA) - 1))
    res = env.subir(env.h_a, PDF_BIOLOGIA)
    assert res.status_code == 413
    assert env.almacen.objetos == {}


def test_cupo_maximo_de_materiales_por_aspirante() -> None:
    env = Entorno(config_material=ConfigMaterial(max_materiales=1))
    assert env.subir(env.h_a, PDF_BIOLOGIA).status_code == 202
    res = env.subir(env.h_a, PDF_BIOLOGIA)
    assert res.status_code == 422
    assert "máximo" in res.json()["detail"]
    # El cupo es por Aspirante: B no se ve afectado.
    assert env.subir(env.h_b, PDF_BIOLOGIA).status_code == 202


def test_el_archivo_vive_en_la_carpeta_privada_del_aspirante() -> None:
    env = Entorno()
    creado = env.subir(env.h_a, PDF_BIOLOGIA).json()
    (ruta,) = env.almacen.objetos
    assert ruta == f"{env.id_a}/{creado['id']}.pdf"


# ---------------------------------------------------------------------------
# Aislamiento estricto entre Aspirantes
# ---------------------------------------------------------------------------
def test_otro_aspirante_no_puede_ver_borrar_ni_consultar_material_ajeno() -> None:
    env = Entorno(local=ProveedorFalso("local", ["No debería responder."]))
    creado = env.subir(env.h_a, PDF_BIOLOGIA).json()
    env.ejecutor.correr()
    url = f"{BASE}/{creado['id']}"

    assert env.client.get(BASE, headers=env.h_b).json()["materiales"] == []
    assert env.client.get(url, headers=env.h_b).status_code == 404
    assert env.client.delete(url, headers=env.h_b).status_code == 404
    consulta = env.client.post(f"{url}/maia", headers=env.h_b, json={"pregunta": "¿De qué trata?"})
    assert consulta.status_code == 404

    # Nada cambió para A.
    assert env.client.get(url, headers=env.h_a).json()["estado"] == "listo"
    assert len(env.almacen.objetos) == 1


def test_material_requiere_sesion_autorizada() -> None:
    env = Entorno()
    assert env.client.get(BASE).status_code == 401
    assert env.subir({}, PDF_BIOLOGIA).status_code == 401


# ---------------------------------------------------------------------------
# Borrado total y verificable
# ---------------------------------------------------------------------------
def test_borrar_elimina_archivo_fragmentos_y_metadatos() -> None:
    env = Entorno()
    creado = env.subir(env.h_a, PDF_BIOLOGIA).json()
    otro = env.subir(env.h_a, pdf_con_paginas(["Quimica: el agua es H2O."]), "quimica.pdf").json()
    env.ejecutor.correr()
    fragmentos_otro = env.client.get(f"{BASE}/{otro['id']}", headers=env.h_a).json()["fragmentos"]

    res = env.client.delete(f"{BASE}/{creado['id']}", headers=env.h_a)

    assert res.status_code == 204
    assert env.client.get(f"{BASE}/{creado['id']}", headers=env.h_a).status_code == 404
    assert [m["id"] for m in env.client.get(BASE, headers=env.h_a).json()["materiales"]] == [
        otro["id"]
    ]
    assert list(env.almacen.objetos) == [f"{env.id_a}/{otro['id']}.pdf"]
    assert env.repo.total_fragmentos() == fragmentos_otro


def test_borrar_mientras_se_procesa_no_deja_restos() -> None:
    env = Entorno()
    creado = env.subir(env.h_a, PDF_BIOLOGIA).json()
    assert env.client.delete(f"{BASE}/{creado['id']}", headers=env.h_a).status_code == 204

    env.ejecutor.correr()  # la ingesta pendiente ya no encuentra el material

    assert env.almacen.objetos == {}
    assert env.repo.total_fragmentos() == 0
    assert env.client.get(BASE, headers=env.h_a).json()["materiales"] == []


def test_si_storage_falla_al_borrar_no_se_pierde_el_registro_para_reintentar() -> None:
    env = Entorno()
    creado = env.subir(env.h_a, PDF_BIOLOGIA).json()
    env.ejecutor.correr()

    from estudiamx_api.material.almacen import ErrorAlmacen

    def falla(_ruta: str) -> None:
        raise ErrorAlmacen("storage caído")

    env.almacen.eliminar = falla  # type: ignore[method-assign]
    res = env.client.delete(f"{BASE}/{creado['id']}", headers=env.h_a)

    assert res.status_code == 503
    assert env.client.get(f"{BASE}/{creado['id']}", headers=env.h_a).json()["estado"] == "listo"


# ---------------------------------------------------------------------------
# Mini-hilo de MaIA sobre el Material personal (SSE, 3–5 turnos, fallback por VRAM)
# ---------------------------------------------------------------------------
def _consultar(env: Entorno, material_id: str, pregunta: str, hilo_id=None, headers=None):
    with env.client.stream(
        "POST",
        f"{BASE}/{material_id}/maia",
        headers=headers or env.h_a,
        json={"pregunta": pregunta} | ({"hilo_id": hilo_id} if hilo_id else {}),
    ) as res:
        assert res.status_code == 200, res.read()
        assert res.headers["content-type"].startswith("text/event-stream")
        return _parsear_sse("".join(res.iter_text()))


def _material_listo(env: Entorno, contenido: bytes = PDF_BIOLOGIA) -> str:
    creado = env.subir(env.h_a, contenido).json()
    env.ejecutor.correr()
    return creado["id"]


def test_mini_hilo_responde_por_sse_usando_los_fragmentos_relevantes_del_pdf() -> None:
    local = ProveedorFalso("local", ["Según tu guía (p. 2), ", "en las mitocondrias."])
    env = Entorno(local=local)
    material_id = _material_listo(env)

    eventos = _consultar(env, material_id, "¿Dónde ocurre la respiración celular?")

    tipos = [t for t, _ in eventos]
    assert tipos == ["inicio", "fragmento", "fragmento", "fin"]
    assert eventos[0][1]["limite_turnos"] == 5
    assert eventos[-1][1]["proveedor"] == "local"
    assert eventos[-1][1]["turnos_restantes"] == 4
    sistema = local.llamadas[0][0]["content"]
    assert "mitocondrias" in sistema
    assert "[p. 2]" in sistema
    assert "Material personal" in sistema


def test_mini_hilo_no_procede_si_el_pdf_sigue_procesando() -> None:
    env = Entorno(local=ProveedorFalso("local", ["x"]))
    creado = env.subir(env.h_a, PDF_BIOLOGIA).json()
    res = env.client.post(
        f"{BASE}/{creado['id']}/maia", headers=env.h_a, json={"pregunta": "¿Qué es?"}
    )
    assert res.status_code == 409
    assert "procesando" in res.json()["detail"]


def test_mini_hilo_sobre_material_se_limita_a_5_turnos() -> None:
    env = Entorno(local=ProveedorFalso("local", ["ok"]))
    material_id = _material_listo(env)
    hilo_id = None
    for i in range(5):
        cuerpo = {"pregunta": f"pregunta {i}"} | ({"hilo_id": hilo_id} if hilo_id else {})
        res = env.client.post(f"{BASE}/{material_id}/maia", headers=env.h_a, json=cuerpo)
        assert res.status_code == 200
        hilo_id = hilo_id or dict(_parsear_sse(res.text))["inicio"]["hilo_id"]
    res = env.client.post(
        f"{BASE}/{material_id}/maia",
        headers=env.h_a,
        json={"pregunta": "una más", "hilo_id": hilo_id},
    )
    assert res.status_code == 409
    assert "límite" in res.json()["detail"]


def test_pdf_que_excede_la_vram_local_usa_respaldo_gemini_automaticamente() -> None:
    local = ProveedorFalso("local", ["no debería usarse"])
    respaldo = ProveedorFalso("respaldo", ["Respuesta ", "desde Gemini."])
    env = Entorno(
        local=local,
        respaldo=respaldo,
        config_maia=ConfigMaia(max_tokens_entrada_local=200),
    )
    paginas = [
        f"Capitulo {i}: la fotosintesis transforma energia luminosa. " * 12 for i in range(6)
    ]
    material_id = _material_listo(env, pdf_con_paginas(paginas))

    eventos = _consultar(env, material_id, "Explica la fotosíntesis")

    assert local.llamadas == []
    assert [t for t, _ in eventos][-1] == "fin"
    assert eventos[-1][1]["proveedor"] == "respaldo"
    assert "fotosintesis" in respaldo.llamadas[0][0]["content"]


def test_pdf_grande_sin_respaldo_configurado_degrada_limpio() -> None:
    local = ProveedorFalso("local", ["no debería usarse"])
    env = Entorno(local=local, config_maia=ConfigMaia(max_tokens_entrada_local=50))
    material_id = _material_listo(env)

    eventos = _consultar(env, material_id, "Resume la guía")

    assert local.llamadas == []
    assert [t for t, _ in eventos] == ["inicio", "no_disponible"]
    assert "Puedes seguir estudiando" in eventos[-1][1]["mensaje"]


def test_pdf_grande_respeta_el_tope_mensual_del_respaldo() -> None:
    from decimal import Decimal

    from estudiamx_api.maia.servicio import Tarifa

    respaldo = ProveedorFalso("respaldo", ["no debería usarse"])
    env = Entorno(
        local=ProveedorFalso("local", ["x"]),
        respaldo=respaldo,
        config_maia=ConfigMaia(
            max_tokens_entrada_local=50,
            tope_mensual_usd=Decimal("0.000001"),
            tarifa_respaldo=Tarifa(Decimal(1), Decimal(1)),
        ),
    )
    material_id = _material_listo(env)

    eventos = _consultar(env, material_id, "Resume la guía")

    assert eventos[-1] == ("no_disponible", eventos[-1][1])
    assert eventos[-1][1]["motivo"] == "tope_mensual"
    assert respaldo.llamadas == []


def test_el_chat_generico_no_acepta_contexto_de_material_personal() -> None:
    env = Entorno(local=ProveedorFalso("local", ["x"]))
    res = env.client.post(
        "/api/v1/maia/hilos/mensajes",
        headers=env.h_a,
        json={
            "contexto": {
                "tipo": "material_personal",
                "titulo": "Guía",
                "detalle": "texto inyectado",
            },
            "pregunta": "¿Qué dice?",
        },
    )
    assert res.status_code == 400
