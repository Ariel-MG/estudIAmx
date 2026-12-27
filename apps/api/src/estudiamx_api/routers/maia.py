"""Mini-hilos contextuales de MaIA. Aislados: si fallan, el resto de la API sigue igual."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from estudiamx_api.auth import AuthenticatedClaims
from estudiamx_api.dependencies import get_repository, get_whitelisted_claims
from estudiamx_api.maia.prompts import LIMITE_TURNOS
from estudiamx_api.maia.servicio import (
    MENSAJE_SIMULACRO,
    ConsultaNoPermitida,
    HiloAgotado,
    HiloNoEncontrado,
    MaiaService,
    TurnoReservado,
)
from estudiamx_api.maia.sse import serializar_eventos
from estudiamx_api.repository import AspiranteRepository
from estudiamx_api.routers.comun import SSE_HEADERS, get_maia_service
from estudiamx_api.schemas import EstadoMaiaResponse, SolicitudHiloMaia

router = APIRouter(tags=["maia"])


@router.get("/api/v1/maia/estado", response_model=EstadoMaiaResponse, tags=["maia"])
def estado_maia(
    _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    servicio: Annotated[MaiaService, Depends(get_maia_service)],
) -> EstadoMaiaResponse:
    try:
        disponible, motivo = servicio.estado()
    except (psycopg.Error, OSError):
        disponible, motivo = False, "sin_proveedor"
    return EstadoMaiaResponse(
        disponible=disponible,
        motivo=motivo,  # type: ignore[arg-type]
        limites_turnos=dict(LIMITE_TURNOS),
    )


@router.post("/api/v1/maia/hilos/mensajes", tags=["maia"])
def enviar_mensaje_maia(
    payload: SolicitudHiloMaia,
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
    servicio: Annotated[MaiaService, Depends(get_maia_service)],
) -> StreamingResponse:
    ctx = payload.contexto
    if ctx.tipo == "material_personal":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Las consultas sobre Material personal se hacen desde ese PDF.",
        )
    if ctx.tipo in ("reactivo", "reactivo_acierto"):
        # El servidor decide si hay un Simulacro en curso; no se confía en el cliente.
        bloqueados = repo.reactivos_en_simulacro_en_curso(claims.sub)
        if bloqueados is not None and (
            ctx.referencia_id is None or ctx.referencia_id in bloqueados
        ):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=MENSAJE_SIMULACRO)
    repo.get_or_create_aspirante(
        aspirante_id=claims.sub, email=claims.email, default_nombre=claims.nombre_sugerido
    )
    reservado = abrir_turno(servicio, claims.sub, payload)
    return StreamingResponse(
        serializar_eventos(servicio.responder(claims.sub, payload, reservado)),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


def abrir_turno(
    servicio: MaiaService, aspirante_id: UUID, solicitud: SolicitudHiloMaia
) -> TurnoReservado:
    """Reserva el turno en servidor antes de abrir el stream (los rechazos son HTTP, no SSE)."""
    try:
        return servicio.abrir_turno(aspirante_id, solicitud)
    except HiloAgotado as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except HiloNoEncontrado as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConsultaNoPermitida as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except (psycopg.Error, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MaIA no está disponible por ahora. Puedes seguir estudiando sin interrupciones.",
        ) from exc
