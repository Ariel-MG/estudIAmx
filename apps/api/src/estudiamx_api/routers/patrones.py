"""Ticket 13: Patrones de fallo, intervenciones y reajuste en dos velocidades."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from estudiamx_api.auth import AuthenticatedClaims
from estudiamx_api.dependencies import get_repository, get_whitelisted_claims
from estudiamx_api.patrones_ops import ReajusteYaResuelto
from estudiamx_api.repository import AspiranteRepository
from estudiamx_api.routers.comun import encontrado_o_404
from estudiamx_api.schemas import (
    ConfirmarRevisionRequest,
    ConfirmarRevisionResponse,
    MicroAjusteResponse,
    PatronesYReajustesResponse,
    ReajustePlanOut,
)

router = APIRouter(tags=["patrones"])


@router.get(
    "/api/v1/patrones",
    response_model=PatronesYReajustesResponse,
    tags=["patrones"],
)
def get_patrones(
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
) -> PatronesYReajustesResponse:
    return repo.get_patrones_y_reajustes(claims.sub)


@router.post(
    "/api/v1/plan/micro-ajuste-semanal",
    response_model=MicroAjusteResponse,
    tags=["patrones"],
)
def ejecutar_micro_ajuste_semanal(
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
) -> MicroAjusteResponse:
    res = repo.ejecutar_micro_ajuste_semanal(claims.sub)
    return encontrado_o_404(
        res, "Completa tu Entrevista inicial antes de ejecutar el micro-ajuste."
    )


@router.post(
    "/api/v1/plan/revision-estructural",
    response_model=ReajustePlanOut,
    tags=["patrones"],
)
def proponer_revision_estructural(
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
) -> ReajustePlanOut:
    res = repo.proponer_revision_estructural(claims.sub)
    return encontrado_o_404(res, "No existe un Plan de estudio activo para revisar.")


@router.post(
    "/api/v1/plan/revision-estructural/{reajuste_id}/confirmar",
    response_model=ConfirmarRevisionResponse,
    tags=["patrones"],
)
def confirmar_revision_estructural(
    reajuste_id: UUID,
    payload: ConfirmarRevisionRequest,
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
) -> ConfirmarRevisionResponse:
    try:
        res = repo.confirmar_revision_estructural(
            claims.sub, reajuste_id, confirmar=payload.confirmar
        )
    except ReajusteYaResuelto as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return encontrado_o_404(res, "Propuesta de revisión estructural no encontrada.")
