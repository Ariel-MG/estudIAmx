"""Ticket 12: Simulacros completos por Institución y revisión desacoplada."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from estudiamx_api.auth import AuthenticatedClaims
from estudiamx_api.dependencies import get_repository, get_whitelisted_claims
from estudiamx_api.repository import AspiranteRepository
from estudiamx_api.routers.comun import encontrado_o_404
from estudiamx_api.schemas import (
    FinalizarSimulacroRequest,
    FinalizarSimulacroResponse,
    IniciarSimulacroRequest,
    IniciarSimulacroResponse,
    ProgresoSimulacroRequest,
    ProgresoSimulacroResponse,
    SimulacroResumenOut,
)
from estudiamx_api.simulacros_ops import SimulacroCerrado

router = APIRouter(tags=["simulacros"])


@router.get(
    "/api/v1/simulacros",
    response_model=list[SimulacroResumenOut],
    tags=["simulacros"],
)
def listar_simulacros(
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
) -> list[SimulacroResumenOut]:
    return repo.listar_simulacros(claims.sub)


@router.post(
    "/api/v1/simulacros/iniciar",
    response_model=IniciarSimulacroResponse,
    tags=["simulacros"],
)
def iniciar_simulacro(
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
    payload: IniciarSimulacroRequest | None = None,
) -> IniciarSimulacroResponse:
    res = repo.iniciar_simulacro(claims.sub, payload or IniciarSimulacroRequest())
    return encontrado_o_404(res, "Examen de admisión no encontrado o sin reactivos publicados.")


@router.patch(
    "/api/v1/simulacros/{simulacro_id}/progreso",
    response_model=ProgresoSimulacroResponse,
    tags=["simulacros"],
)
def guardar_progreso_simulacro(
    simulacro_id: UUID,
    payload: ProgresoSimulacroRequest,
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
) -> ProgresoSimulacroResponse:
    try:
        res = repo.guardar_progreso_simulacro(claims.sub, simulacro_id, payload)
    except SimulacroCerrado as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return encontrado_o_404(res, "Simulacro no encontrado.")


@router.post(
    "/api/v1/simulacros/{simulacro_id}/finalizar",
    response_model=FinalizarSimulacroResponse,
    tags=["simulacros"],
)
def finalizar_simulacro(
    simulacro_id: UUID,
    payload: FinalizarSimulacroRequest,
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
) -> FinalizarSimulacroResponse:
    res = repo.finalizar_simulacro(claims.sub, simulacro_id, payload)
    return encontrado_o_404(res, "Simulacro no encontrado.")
