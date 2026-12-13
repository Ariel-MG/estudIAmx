from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from estudiamx_api.config import Settings
from estudiamx_api.maia.gasto import LibroGastoEnMemoria
from estudiamx_api.maia.proveedores import ProveedorNoDisponible
from estudiamx_api.maia.servicio import ConfigMaia, MaiaService, crear_servicio_maia
from estudiamx_api.main import create_app
from estudiamx_api.repository import InMemoryAspiranteRepository
from test_maia_servicio import ProveedorFalso

SECRET = "maia-api-test-secret-with-at-least-32-bytes"
EMAIL = "mafer@ejemplo.mx"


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


CUERPO = {
    "contexto": {"tipo": "tema", "titulo": "Fracciones", "detalle": "Suma de fracciones."},
    "pregunta": "¿Por qué necesito común denominador?",
}


def _servicio(local=None, respaldo=None, **config) -> MaiaService:
    return MaiaService(
        local=local, respaldo=respaldo, libro=LibroGastoEnMemoria(), config=ConfigMaia(**config)
    )


def test_hilo_responde_por_sse() -> None:
    client = _client(_servicio(ProveedorFalso("local", ["Porque ", "sumas partes iguales."])))

    with client.stream(
        "POST",
        "/api/v1/maia/hilos/mensajes",
        json=CUERPO,
        headers={"Authorization": f"Bearer {_token()}"},
    ) as resp:
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/event-stream")
        assert resp.headers["cache-control"] == "no-cache"
        assert resp.headers["x-accel-buffering"] == "no"
        cuerpo = "".join(resp.iter_text())

    eventos = _parsear_sse(cuerpo)
    assert [n for n, _ in eventos] == ["inicio", "fragmento", "fragmento", "fin"]
    assert "".join(d["texto"] for n, d in eventos if n == "fragmento") == (
        "Porque sumas partes iguales."
    )


def test_hilo_requiere_aspirante_autenticado() -> None:
    client = _client(_servicio(ProveedorFalso("local", ["x"])))
    assert client.post("/api/v1/maia/hilos/mensajes", json=CUERPO).status_code == 401


def _enviar(client: TestClient, token: str, cuerpo: dict) -> tuple[int, list[tuple[str, dict]]]:
    resp = client.post(
        "/api/v1/maia/hilos/mensajes", json=cuerpo, headers={"Authorization": f"Bearer {token}"}
    )
    eventos = _parsear_sse(resp.text) if resp.status_code == 200 else []
    return resp.status_code, eventos


def test_el_servidor_cuenta_los_turnos_del_hilo_sin_confiar_en_el_cliente() -> None:
    local = ProveedorFalso("local", ["ok"])
    client = _client(_servicio(local))
    token = _token()

    codigo, eventos = _enviar(client, token, CUERPO)
    assert codigo == 200
    inicio = dict(eventos)["inicio"]
    hilo_id, limite = inicio["hilo_id"], inicio["limite_turnos"]
    assert limite == 5
    for _ in range(limite - 1):
        # El cliente no manda historial: el servidor lo lleva.
        codigo, _ = _enviar(client, token, {**CUERPO, "hilo_id": hilo_id})
        assert codigo == 200

    llamadas = len(local.llamadas)
    codigo, _ = _enviar(client, token, {**CUERPO, "hilo_id": hilo_id})
    assert codigo == 409
    assert len(local.llamadas) == llamadas


def test_el_historial_del_prompt_sale_del_servidor() -> None:
    local = ProveedorFalso("local", ["Porque sumas partes iguales."])
    client = _client(_servicio(local))
    token = _token()
    _, eventos = _enviar(client, token, CUERPO)
    hilo_id = dict(eventos)["inicio"]["hilo_id"]

    _enviar(client, token, {**CUERPO, "hilo_id": hilo_id, "pregunta": "¿Y si son iguales?"})

    mensajes = local.llamadas[-1]
    assert [m["role"] for m in mensajes[1:]] == ["user", "assistant", "user"]
    assert mensajes[1]["content"] == CUERPO["pregunta"]
    assert mensajes[2]["content"] == "Porque sumas partes iguales."


def test_un_hilo_ajeno_o_inexistente_responde_404() -> None:
    client = _client(_servicio(ProveedorFalso("local", ["ok"])))
    _, eventos = _enviar(client, _token(), CUERPO)
    hilo_ajeno = dict(eventos)["inicio"]["hilo_id"]

    codigo, _ = _enviar(client, _token(), {**CUERPO, "hilo_id": hilo_ajeno})
    assert codigo == 404
    codigo, _ = _enviar(client, _token(), {**CUERPO, "hilo_id": str(uuid4())})
    assert codigo == 404


def test_no_hay_contexto_de_chat_libre_global() -> None:
    client = _client(_servicio(ProveedorFalso("local", ["x"])))
    resp = client.post(
        "/api/v1/maia/hilos/mensajes",
        json={**CUERPO, "contexto": {"tipo": "chat_libre", "titulo": "Hola"}},
        headers={"Authorization": f"Bearer {_token()}"},
    )
    assert resp.status_code == 422


def test_estado_informa_degradacion_y_limites() -> None:
    client = _client(_servicio(None, None))
    resp = client.get("/api/v1/maia/estado", headers={"Authorization": f"Bearer {_token()}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["disponible"] is False
    assert data["motivo"] == "sin_proveedor"
    assert data["limites_turnos"]["reactivo"] == 5
    assert data["limites_turnos"]["patron_fallo"] == 3


def test_maia_caida_no_bloquea_el_resto_de_la_api() -> None:
    caido = ProveedorFalso("local", [], falla_antes=ProveedorNoDisponible("caído"))
    client = _client(_servicio(caido, None))
    headers = {"Authorization": f"Bearer {_token()}"}

    with client.stream(
        "POST", "/api/v1/maia/hilos/mensajes", json=CUERPO, headers=headers
    ) as resp:
        eventos = _parsear_sse("".join(resp.iter_text()))
    assert eventos[-1][0] == "no_disponible"

    assert client.get("/api/v1/me", headers=headers).status_code == 200
    assert client.get("/api/v1/errores", headers=headers).status_code == 200


def test_configuracion_por_variables_de_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAIA_LOCAL_BASE_URL", "http://silver-moose:8001/v1")
    monkeypatch.setenv("MAIA_LOCAL_MODEL", "qwen2.5-7b-instruct")
    monkeypatch.setenv("MAIA_FALLBACK_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
    monkeypatch.setenv("MAIA_FALLBACK_MODEL", "gemini-2.5-flash")
    monkeypatch.setenv("MAIA_FALLBACK_API_KEY", "k")
    monkeypatch.setenv("MAIA_TOPE_MENSUAL_USD", "3.5")
    monkeypatch.setenv("MAIA_PLAZO_TOTAL_S", "80")

    servicio = crear_servicio_maia(Settings(_env_file=None))

    assert servicio.config.tope_mensual_usd == Decimal("3.5")
    assert servicio.config.plazo_total_s == 80
    assert servicio.proveedores == ("local", "respaldo")


def test_respaldo_sin_api_key_no_se_configura(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAIA_FALLBACK_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
    monkeypatch.delenv("MAIA_FALLBACK_API_KEY", raising=False)
    monkeypatch.delenv("MAIA_LOCAL_BASE_URL", raising=False)

    servicio = crear_servicio_maia(Settings(_env_file=None))

    assert servicio.proveedores == ()
    assert servicio.estado() == (False, "sin_proveedor")
