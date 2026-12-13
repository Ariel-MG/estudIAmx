from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from estudiamx_api.maia.proveedores import (
    Fragmento,
    ProveedorNoDisponible,
    ProveedorOpenAICompatible,
    Uso,
)

CUERPO_SSE = (
    'data: {"choices":[{"delta":{"role":"assistant"}}]}\n\n'
    'data: {"choices":[{"delta":{"content":"Resta "}}]}\n\n'
    ": keep-alive\n\n"
    'data: {"choices":[{"delta":{"content":"3."}}]}\n\n'
    'data: {"choices":[],"usage":{"prompt_tokens":120,"completion_tokens":8}}\n\n'
    "data: [DONE]\n\n"
)


def _proveedor(
    handler, **extra
) -> tuple[ProveedorOpenAICompatible, list[httpx.Request]]:
    vistas: list[httpx.Request] = []

    def registrar(request: httpx.Request) -> httpx.Response:
        vistas.append(request)
        return handler(request)

    cliente = httpx.AsyncClient(transport=httpx.MockTransport(registrar))
    proveedor = ProveedorOpenAICompatible(
        nombre="gemini",
        base_url="https://llm.ejemplo/v1/",
        modelo="modelo-x",
        api_key="clave-secreta",
        cliente=cliente,
        **extra,
    )
    return proveedor, vistas


def _consumir(proveedor: ProveedorOpenAICompatible) -> list[Fragmento]:
    async def run() -> list[Fragmento]:
        return [
            f
            async for f in proveedor.transmitir(
                [{"role": "user", "content": "hola"}], max_tokens=50
            )
        ]

    return asyncio.run(run())


def test_transmite_chat_completions_compatible_con_openai() -> None:
    proveedor, vistas = _proveedor(
        lambda r: httpx.Response(
            200, text=CUERPO_SSE, headers={"content-type": "text/event-stream"}
        )
    )

    fragmentos = _consumir(proveedor)

    assert "".join(f.texto for f in fragmentos) == "Resta 3."
    assert fragmentos[-1].uso == Uso(tokens_entrada=120, tokens_salida=8)
    request = vistas[0]
    assert str(request.url) == "https://llm.ejemplo/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer clave-secreta"
    cuerpo = json.loads(request.content)
    assert cuerpo["model"] == "modelo-x"
    assert cuerpo["stream"] is True
    assert cuerpo["max_tokens"] == 50
    assert "reasoning_effort" not in cuerpo


def test_envia_reasoning_effort_cuando_se_configura() -> None:
    proveedor, vistas = _proveedor(
        lambda r: httpx.Response(
            200, text=CUERPO_SSE, headers={"content-type": "text/event-stream"}
        ),
        reasoning_effort="none",
    )

    _consumir(proveedor)

    assert json.loads(vistas[0].content)["reasoning_effort"] == "none"


@pytest.mark.parametrize("status", [429, 500, 503])
def test_errores_http_se_reportan_como_proveedor_no_disponible(status: int) -> None:
    proveedor, _ = _proveedor(lambda r: httpx.Response(status, text="saturado"))
    with pytest.raises(ProveedorNoDisponible):
        _consumir(proveedor)


def test_error_de_conexion_se_reporta_como_proveedor_no_disponible() -> None:
    def caido(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sin ruta a silver-moose", request=request)

    proveedor, _ = _proveedor(caido)
    with pytest.raises(ProveedorNoDisponible) as exc:
        _consumir(proveedor)
    assert "clave-secreta" not in str(exc.value)
