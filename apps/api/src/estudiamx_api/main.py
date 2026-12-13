from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from estudiamx_api.auth import AuthenticatedClaims, SupabaseJWTVerifier
from estudiamx_api.config import Settings
from estudiamx_api.dependencies import get_repository, get_whitelisted_claims
from estudiamx_api.repository import (
    AspiranteRepository,
    InMemoryAspiranteRepository,
    PostgresAspiranteRepository,
)
from estudiamx_api.schemas import AspiranteProfile, AspiranteUpdate, HealthResponse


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
        version="0.1.0",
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
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/health", response_model=HealthResponse, tags=["sistema"])
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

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

    return app


app = create_app()
