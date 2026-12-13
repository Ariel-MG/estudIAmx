"""Adaptador multimodelo con interfaz OpenAI-compatible (vLLM/llama.cpp/Ollama/LiteLLM/Gemini)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass(frozen=True)
class Uso:
    tokens_entrada: int
    tokens_salida: int


@dataclass(frozen=True)
class Fragmento:
    texto: str = ""
    uso: Uso | None = None


class ProveedorNoDisponible(Exception):
    """El proveedor falló, está saturado o no respondió."""


class ProveedorChat(Protocol):
    nombre: str

    def transmitir(
        self, mensajes: list[dict[str, str]], *, max_tokens: int
    ) -> AsyncIterator[Fragmento]: ...


class ProveedorOpenAICompatible:
    """Cliente de `/chat/completions` con `stream: true` (SSE estilo OpenAI).

    Sirve tanto para el microservicio local en silver-moose (vLLM, llama.cpp server,
    Ollama o un proxy LiteLLM) como para el endpoint OpenAI-compatible de Gemini.
    """

    def __init__(
        self,
        *,
        nombre: str,
        base_url: str,
        modelo: str,
        api_key: str | None = None,
        timeout_conexion_s: float = 5.0,
        cliente: httpx.AsyncClient | None = None,
        reasoning_effort: str | None = None,
    ) -> None:
        self.nombre = nombre
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._modelo = modelo
        self._api_key = api_key
        self._timeout = httpx.Timeout(connect=timeout_conexion_s, read=60.0, write=10.0, pool=5.0)
        self._cliente = cliente
        # Modelos con razonamiento (p. ej. gemma4 en Ollama) gastan el tope de tokens
        # pensando; "none" los hace responder directo.
        self._reasoning_effort = reasoning_effort

    async def transmitir(
        self, mensajes: list[dict[str, str]], *, max_tokens: int
    ) -> AsyncIterator[Fragmento]:
        headers = {"Accept": "text/event-stream", "Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        cuerpo = {
            "model": self._modelo,
            "messages": mensajes,
            "stream": True,
            "stream_options": {"include_usage": True},
            "max_tokens": max_tokens,
            "temperature": 0.3,
        }
        if self._reasoning_effort:
            cuerpo["reasoning_effort"] = self._reasoning_effort
        cliente = self._cliente or httpx.AsyncClient(timeout=self._timeout)
        try:
            async with cliente.stream("POST", self._url, json=cuerpo, headers=headers) as resp:
                if resp.status_code >= 400:
                    raise ProveedorNoDisponible(f"{self.nombre} respondió HTTP {resp.status_code}")
                async for linea in resp.aiter_lines():
                    fragmento = _parsear_linea_sse(linea)
                    if fragmento is _FIN:
                        break
                    if fragmento is not None:
                        yield fragmento
        except httpx.HTTPError as exc:
            raise ProveedorNoDisponible(f"{self.nombre} no disponible: {type(exc).__name__}") from exc
        finally:
            if self._cliente is None:
                await cliente.aclose()


_FIN = Fragmento(texto="\x00fin")


def _parsear_linea_sse(linea: str) -> Fragmento | None:
    linea = linea.strip()
    if not linea.startswith("data:"):
        return None
    datos = linea[5:].strip()
    if datos == "[DONE]":
        return _FIN
    try:
        evento = json.loads(datos)
    except json.JSONDecodeError:
        return None
    uso_crudo = evento.get("usage")
    uso = None
    if isinstance(uso_crudo, dict):
        uso = Uso(
            tokens_entrada=int(uso_crudo.get("prompt_tokens") or 0),
            tokens_salida=int(uso_crudo.get("completion_tokens") or 0),
        )
    texto = ""
    for opcion in evento.get("choices") or []:
        contenido = (opcion.get("delta") or {}).get("content")
        if isinstance(contenido, str):
            texto += contenido
    if not texto and uso is None:
        return None
    return Fragmento(texto=texto, uso=uso)
