"""Utilidades compartidas por los routers."""

from __future__ import annotations

from typing import TypeVar

from fastapi import HTTPException, Request, status

from estudiamx_api.maia.servicio import MaiaService
from estudiamx_api.material.servicio import MaterialService

T = TypeVar("T")

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}


def encontrado_o_404[T](res: T | None, detalle: str) -> T:
    """Devuelve `res` o responde 404 con `detalle` (un recurso ajeno se trata como inexistente)."""
    if res is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detalle)
    return res


def get_maia_service(request: Request) -> MaiaService:
    return request.app.state.maia_service


def get_material_service(request: Request) -> MaterialService:
    return request.app.state.material_service
