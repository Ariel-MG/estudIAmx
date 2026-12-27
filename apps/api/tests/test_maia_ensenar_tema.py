from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient

from estudiamx_api.config import Settings
from estudiamx_api.maia.gasto import LibroGastoEnMemoria
from estudiamx_api.maia.prompts import LIMITE_TURNOS, construir_mensajes
from estudiamx_api.maia.servicio import ConfigMaia, MaiaService
from estudiamx_api.main import create_app
from estudiamx_api.repository import InMemoryAspiranteRepository
from estudiamx_api.schemas import ContextoMaia, SolicitudHiloMaia
from test_maia_servicio import ProveedorFalso

SECRET = "maia-ensenar-tema-test-secret-32-bytes"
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


def _client(servicio: MaiaService) -> TestClient:
    app = create_app(
        settings=Settings(supabase_jwt_secret=SECRET),
        repository=InMemoryAspiranteRepository(whitelisted_emails={EMAIL}),
        maia_service=servicio,
    )
    return TestClient(app)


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


def _servicio(local=None) -> MaiaService:
    return MaiaService(
        local=local, respaldo=None, libro=LibroGastoEnMemoria(), config=ConfigMaia()
    )


CUERPO_ENSENAR = {
    "contexto": {
        "tipo": "ensenar_tema",
        "titulo": "Matemáticas · Ecuaciones lineales",
        "referencia_id": "tema-ecuaciones-1",
        "detalle": (
            "Materia: Matemáticas\n"
            "Tema: Ecuaciones lineales\n"
            "Idea central (Ficha de concepto): Aislar la incógnita aplicando la misma "
            "operación en ambos lados."
        ),
    },
    "pregunta": "Para resolver una ecuación lineal se despeja la x manteniendo el equilibrio.",
}


def test_limite_turnos_ensenar_tema_y_estado_maia() -> None:
    assert LIMITE_TURNOS["ensenar_tema"] == 5

    client = _client(_servicio(ProveedorFalso("local", ["ok"])))
    resp = client.get("/api/v1/maia/estado", headers={"Authorization": f"Bearer {_token()}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["limites_turnos"]["ensenar_tema"] == 5


def test_construir_mensajes_ensenar_tema_incluye_instrucciones_y_tono() -> None:
    solicitud = SolicitudHiloMaia(
        contexto=ContextoMaia(
            tipo="ensenar_tema",
            titulo="Matemáticas · Ecuaciones lineales",
            referencia_id="tema-ecuaciones-1",
            detalle="Idea central (Ficha de concepto): Aislar la incógnita.",
        ),
        pregunta="Se despeja la x haciendo la misma operación de los dos lados.",
    )

    mensajes = construir_mensajes(solicitud)
    assert len(mensajes) == 2
    sistema = mensajes[0]["content"]
    assert mensajes[0]["role"] == "system"
    assert "explica un Tema" in sistema
    assert "Ficha de concepto" in sistema
    assert "sin usar 'fallaste'" in sistema
    assert "Aislar la incógnita." in sistema
    assert mensajes[1] == {
        "role": "user",
        "content": "Se despeja la x haciendo la misma operación de los dos lados.",
    }


def test_endpoint_ensenar_tema_mantiene_historial_permite_5_turnos_y_rechaza_sexto() -> None:
    local = ProveedorFalso("local", ["Bien planteado. ¿Qué pasa si multiplicas por -1?"])
    client = _client(_servicio(local))
    token = _token()
    headers = {"Authorization": f"Bearer {token}"}

    resp1 = client.post("/api/v1/maia/hilos/mensajes", json=CUERPO_ENSENAR, headers=headers)
    assert resp1.status_code == 200
    eventos1 = _parsear_sse(resp1.text)
    inicio = dict(eventos1)["inicio"]
    hilo_id = inicio["hilo_id"]
    assert inicio["limite_turnos"] == 5
    assert inicio["turno"] == 1

    # Turno 2 verifica que el historial del turno 1 se mantiene en servidor
    resp2 = client.post(
        "/api/v1/maia/hilos/mensajes",
        json={
            **CUERPO_ENSENAR,
            "hilo_id": hilo_id,
            "pregunta": "Si multiplico por -1 en ambos lados cambia el signo de todos los términos.",
        },
        headers=headers,
    )
    assert resp2.status_code == 200
    mensajes_turno_2 = local.llamadas[-1]
    assert [m["role"] for m in mensajes_turno_2[1:]] == ["user", "assistant", "user"]
    assert mensajes_turno_2[1]["content"] == CUERPO_ENSENAR["pregunta"]
    assert mensajes_turno_2[2]["content"] == "Bien planteado. ¿Qué pasa si multiplicas por -1?"

    # Turnos 3, 4 y 5 deben pasar
    for turno in range(3, 6):
        resp = client.post(
            "/api/v1/maia/hilos/mensajes",
            json={**CUERPO_ENSENAR, "hilo_id": hilo_id, "pregunta": f"Aclaración turno {turno}"},
            headers=headers,
        )
        assert resp.status_code == 200

    # Turno 6 debe rechazarse con 409 (HiloAgotado) sin invocar al proveedor
    llamadas_previas = len(local.llamadas)
    resp6 = client.post(
        "/api/v1/maia/hilos/mensajes",
        json={**CUERPO_ENSENAR, "hilo_id": hilo_id, "pregunta": "Un turno extra"},
        headers=headers,
    )
    assert resp6.status_code == 409
    assert len(local.llamadas) == llamadas_previas
