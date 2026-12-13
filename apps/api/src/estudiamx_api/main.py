from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from estudiamx_api.auth import AuthenticatedClaims, SupabaseJWTVerifier
from estudiamx_api.config import Settings
from estudiamx_api.dependencies import get_repository, get_whitelisted_claims
from estudiamx_api.repository import (
    AspiranteRepository,
    InMemoryAspiranteRepository,
    PostgresAspiranteRepository,
)
from estudiamx_api.schemas import (
    AreaDivisionOut,
    AspiranteProfile,
    AspiranteUpdate,
    CarreraOut,
    EntrevistaResponse,
    EntrevistaUpsertRequest,
    ExamenDetalleOut,
    HealthResponse,
    InstitucionOut,
    MateriaTaxonomiaOut,
    PlanConCalendarioResponse,
)


def create_app(
    *,
    settings: Settings | None = None,
    repository: AspiranteRepository | None = None,
    jwt_verifier: SupabaseJWTVerifier | None = None,
) -> FastAPI:
    effective_settings = settings or Settings()
    owns_repository = repository is None

    if repository is not None:
        effective_repository: AspiranteRepository = repository
    elif effective_settings.database_url:
        effective_repository = PostgresAspiranteRepository(
            effective_settings.database_url,
            fallback_whitelist=effective_settings.pilot_whitelist_set,
        )
    else:
        effective_repository = InMemoryAspiranteRepository(
            whitelisted_emails=effective_settings.pilot_whitelist_set
        )

    effective_verifier = jwt_verifier or SupabaseJWTVerifier(
        jwt_secret=effective_settings.supabase_jwt_secret,
        supabase_url=effective_settings.supabase_url,
        audience=effective_settings.supabase_jwt_aud,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            if owns_repository:
                effective_repository.close()

    app = FastAPI(
        title="estudIAmx API",
        version="0.2.0",
        lifespan=lifespan,
    )
    app.state.settings = effective_settings
    app.state.repository = effective_repository
    app.state.jwt_verifier = effective_verifier

    app.add_middleware(
        CORSMiddleware,
        allow_origins=effective_settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "PATCH", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "CF-Access-Jwt-Assertion"],
    )

    @app.get(
        "/health",
        response_model=HealthResponse,
        responses={503: {"model": HealthResponse}},
        tags=["sistema"],
    )
    def health(
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> HealthResponse | JSONResponse:
        db_status = repo.check_database_health()
        if db_status == "error":
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content=HealthResponse(status="degraded", database="error").model_dump(),
            )
        return HealthResponse(status="ok", database=db_status)

    @app.get("/api/v1/me", response_model=AspiranteProfile, tags=["aspirante"])
    def get_me(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> AspiranteProfile:
        return repo.get_or_create_aspirante(
            aspirante_id=claims.sub,
            email=claims.email,
            default_nombre=claims.nombre_sugerido,
        )

    @app.patch("/api/v1/me", response_model=AspiranteProfile, tags=["aspirante"])
    def patch_me(
        payload: AspiranteUpdate,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> AspiranteProfile:
        return repo.update_aspirante(
            aspirante_id=claims.sub,
            email=claims.email,
            update=payload,
            default_nombre=claims.nombre_sugerido,
        )

    @app.get(
        "/api/v1/catalogo/instituciones",
        response_model=list[InstitucionOut],
        tags=["catalogo"],
    )
    def list_instituciones(
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[InstitucionOut]:
        return repo.list_instituciones()

    @app.get(
        "/api/v1/catalogo/instituciones/{institucion_id}/areas",
        response_model=list[AreaDivisionOut],
        tags=["catalogo"],
    )
    def list_areas(
        institucion_id: UUID,
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[AreaDivisionOut]:
        areas = repo.list_areas_by_institucion(institucion_id)
        if areas is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Institución no encontrada.",
            )
        return areas

    @app.get(
        "/api/v1/catalogo/areas/{area_id}/carreras",
        response_model=list[CarreraOut],
        tags=["catalogo"],
    )
    def list_carreras(
        area_id: UUID,
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[CarreraOut]:
        carreras = repo.list_carreras_by_area(area_id)
        if carreras is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Área o División no encontrada.",
            )
        return carreras

    @app.get(
        "/api/v1/catalogo/carreras/{carrera_id}/examen",
        response_model=ExamenDetalleOut,
        tags=["catalogo"],
    )
    def get_carrera_examen(
        carrera_id: UUID,
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> ExamenDetalleOut:
        examen = repo.get_examen_by_carrera(carrera_id)
        if examen is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Carrera o Examen de admisión no encontrado.",
            )
        return examen

    @app.get(
        "/api/v1/catalogo/materias",
        response_model=list[MateriaTaxonomiaOut],
        tags=["catalogo"],
    )
    def list_materias(
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[MateriaTaxonomiaOut]:
        return repo.list_materias_taxonomia()

    @app.get(
        "/api/v1/entrevista",
        response_model=EntrevistaResponse,
        tags=["entrevista"],
    )
    def get_entrevista(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> EntrevistaResponse:
        return repo.get_entrevista(claims.sub)

    @app.put(
        "/api/v1/entrevista",
        response_model=EntrevistaResponse,
        tags=["entrevista"],
    )
    def put_entrevista(
        payload: EntrevistaUpsertRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> EntrevistaResponse:
        try:
            return repo.upsert_entrevista(
                aspirante_id=claims.sub,
                email=claims.email,
                payload=payload,
                default_nombre=claims.nombre_sugerido,
            )
        except psycopg.errors.ForeignKeyViolation as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Alguna Carrera o Materia indicada no existe en el catálogo oficial.",
            ) from exc

    @app.get(
        "/api/v1/plan",
        response_model=PlanConCalendarioResponse,
        tags=["plan"],
    )
    def get_plan(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> PlanConCalendarioResponse:
        plan = repo.get_plan_y_calendario(claims.sub)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Completa tu Entrevista inicial para generar tu Plan de estudio.",
            )
        return plan

    @app.post(
        "/api/v1/plan/regenerar",
        response_model=PlanConCalendarioResponse,
        tags=["plan"],
    )
    def regenerar_plan(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> PlanConCalendarioResponse:
        plan = repo.regenerar_plan_y_calendario(claims.sub)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Completa tu Entrevista inicial antes de regenerar tu Plan de estudio.",
            )
        return plan

    return app


app = create_app()
