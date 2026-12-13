"""Serialización Server-Sent Events para los mini-hilos de MaIA."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator

from estudiamx_api.maia.servicio import EventoMaia, _no_disponible

logger = logging.getLogger(__name__)


def formatear_evento(evento: EventoMaia) -> str:
    datos = json.dumps(evento.datos, ensure_ascii=False)
    return f"event: {evento.tipo}\ndata: {datos}\n\n"


async def serializar_eventos(eventos: AsyncIterator[EventoMaia]) -> AsyncIterator[str]:
    # Comentario inicial: Cloudflare Tunnel recibe bytes de inmediato (evita el 524 a los 100 s).
    yield ": maia\n\n"
    try:
        async for evento in eventos:
            yield formatear_evento(evento)
    except Exception:  # degradación limpia: nunca un 500 a media respuesta
        logger.exception("MaIA: error inesperado en el stream")
        yield formatear_evento(_no_disponible("falla_proveedores"))
