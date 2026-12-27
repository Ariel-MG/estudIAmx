from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from fastapi.testclient import TestClient

from estudiamx_api.config import Settings
from estudiamx_api.maia.gasto import LibroGastoEnMemoria
from estudiamx_api.maia.prompts import LIMITE_TURNOS, VOZ_SISTEMA, construir_mensajes
from estudiamx_api.maia.servicio import ConfigMaia, MaiaService
from estudiamx_api.main import create_app
from estudiamx_api.repository import InMemoryAspiranteRepository
from estudiamx_api.schemas import ContextoMaia, SolicitudHiloMaia
from test_maia_servicio import ProveedorFalso

SECRET = "maia-acierto-test-secret-with-at-least-32-bytes"
EMAIL = "marianita@ejemplo.mx"


def _token() -> str:
    now = datetime.now(tz=UTC)
    return jwt.encode(
        {
            "sub": str(uuid4()),
            "email": EMAIL,
            "aud": "authenticated",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
        },
        SECRET,
        algorithm="HS256",
    )


class _RepoConSimulacroEnCurso(InMemoryAspiranteRepository):
    def __init__(self, *, reactivos_bloqueados: set[str] | None, **kwargs) -> None:
        super().__init__(**kwargs)
        self._reactivos_bloqueados = reactivos_bloqueados

    def reactivos_en_simulacro_en_curso(self, _aspirante_id: UUID) -> set[str] | None:
        return self._reactivos_bloqueados


def _client(
    servicio: MaiaService, *, repo: InMemoryAspiranteRepository | None = None
) -> TestClient:
    app = create_app(
        settings=Settings(supabase_jwt_secret=SECRET),
        repository=repo or InMemoryAspiranteRepository(whitelisted_emails={EMAIL}),
        maia_service=servicio,
    )
    return TestClient(app)


def _servicio(local=None) -> MaiaService:
    return MaiaService(
        local=local,
        respaldo=None,
        libro=LibroGastoEnMemoria(),
        config=ConfigMaia(),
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


def _enviar(client: TestClient, token: str, cuerpo: dict) -> tuple[int, list[tuple[str, dict]]]:
    resp = client.post(
        "/api/v1/maia/hilos/mensajes",
        json=cuerpo,
        headers={"Authorization": f"Bearer {token}"},
    )
    eventos = _parsear_sse(resp.text) if resp.status_code == 200 else []
    return resp.status_code, eventos


CUERPO_ACIERTO = {
    "contexto": {
        "tipo": "reactivo_acierto",
        "titulo": "Aritmética básica",
        "referencia_id": "r-101",
        "detalle": (
            "Enunciado: Calcula 1 + 1.\n"
            "El Aspirante acertó con el inciso B (correcta: B).\n"
            "Desarrollo: Suma una unidad más otra."
        ),
    },
    "pregunta": "Elegí B porque juntar 1 y 1 da 2; lo asocié con sumar monedas.",
}


def test_limite_turnos_reactivo_acierto_y_estado_maia() -> None:
    assert LIMITE_TURNOS["reactivo_acierto"] == 4

    client = _client(_servicio(ProveedorFalso("local", ["Bien."])))
    resp = client.get("/api/v1/maia/estado", headers={"Authorization": f"Bearer {_token()}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["limites_turnos"]["reactivo_acierto"] == 4


def test_construir_mensajes_reactivo_acierto_incluye_instrucciones_y_voz() -> None:
    solicitud = SolicitudHiloMaia(
        contexto=ContextoMaia(
            tipo="reactivo_acierto",
            titulo="Ecuaciones lineales",
            referencia_id="r-42",
            detalle="El Aspirante acertó con el inciso C (correcta: C).",
        ),
        pregunta="Despejé x pasando el 3 restando; lo asocié con una balanza.",
    )

    mensajes = construir_mensajes(solicitud)
    assert mensajes[0]["role"] == "system"
    sistema = mensajes[0]["content"]
    assert VOZ_SISTEMA in sistema
    assert "propias palabras" in sistema
    assert "nunca exijas una redacción literal" in sistema
    assert "con qué lo asoció" in sistema
    assert "fallaste" in sistema  # prohibición explícita en voz y contexto
    assert "El Aspirante acertó con el inciso C" in sistema
    assert mensajes[-1] == {"role": "user", "content": solicitud.pregunta}


def test_endpoint_acepta_reactivo_acierto_hasta_4_turnos_y_rechaza_quinto_con_409() -> None:
    local = ProveedorFalso("local", ["Tu razonamiento ", "es sólido."])
    client = _client(_servicio(local))
    token = _token()

    codigo, eventos = _enviar(client, token, CUERPO_ACIERTO)
    assert codigo == 200
    assert [n for n, _ in eventos] == ["inicio", "fragmento", "fragmento", "fin"]
    inicio = dict(eventos)["inicio"]
    hilo_id = inicio["hilo_id"]
    assert inicio["limite_turnos"] == 4

    for turno in range(2, 5):
        codigo, eventos = _enviar(
            client,
            token,
            {**CUERPO_ACIERTO, "hilo_id": hilo_id, "pregunta": f"Turno {turno}"},
        )
        assert codigo == 200
        assert dict(eventos)["inicio"]["turno"] == turno

    llamadas_previas = len(local.llamadas)
    codigo, _ = _enviar(
        client,
        token,
        {**CUERPO_ACIERTO, "hilo_id": hilo_id, "pregunta": "Quinto turno"},
    )
    assert codigo == 409
    assert len(local.llamadas) == llamadas_previas


def test_rechaza_reactivo_acierto_con_403_si_hay_simulacro_en_curso_o_en_simulacro_true() -> None:
    local = ProveedorFalso("local", ["No debería responder."])
    repo = _RepoConSimulacroEnCurso(
        reactivos_bloqueados={"r-101"},
        whitelisted_emails={EMAIL},
    )
    client = _client(_servicio(local), repo=repo)
    token = _token()

    # Reactivo que pertenece al Simulacro en curso
    codigo, _ = _enviar(client, token, CUERPO_ACIERTO)
    assert codigo == 403
    assert local.llamadas == []

    # Sin referencia_id mientras hay Simulacro en curso
    sin_ref = {
        **CUERPO_ACIERTO,
        "contexto": {k: v for k, v in CUERPO_ACIERTO["contexto"].items() if k != "referencia_id"},
    }
    codigo, _ = _enviar(client, token, sin_ref)
    assert codigo == 403
    assert local.llamadas == []

    # Flag en_simulacro=True incluso sin simulacro registrado en repo
    client_sin_repo_sim = _client(_servicio(local))
    con_flag = {
        **CUERPO_ACIERTO,
        "contexto": {**CUERPO_ACIERTO["contexto"], "en_simulacro": True},
    }
    codigo, _ = _enviar(client_sin_repo_sim, _token(), con_flag)
    assert codigo == 403
    assert local.llamadas == []
