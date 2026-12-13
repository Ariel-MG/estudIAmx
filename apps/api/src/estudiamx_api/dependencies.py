from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from estudiamx_api.auth import AuthenticatedClaims, SupabaseJWTVerifier
from estudiamx_api.repository import AspiranteRepository

WHITELIST_DENIED_DETAIL = "Tu correo no está autorizado para el piloto de estudIAmx."


def get_jwt_verifier(request: Request) -> SupabaseJWTVerifier:
    return request.app.state.jwt_verifier


def get_repository(request: Request) -> AspiranteRepository:
    return request.app.state.repository


def get_current_claims(
    verifier: Annotated[SupabaseJWTVerifier, Depends(get_jwt_verifier)],
    authorization: Annotated[str | None, Header()] = None,
) -> AuthenticatedClaims:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Encabezado Authorization faltante.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Formato de encabezado Authorization inválido. Usa 'Bearer <token>'.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return verifier.verify_token(parts[1].strip())


def get_whitelisted_claims(
    claims: Annotated[AuthenticatedClaims, Depends(get_current_claims)],
    repository: Annotated[AspiranteRepository, Depends(get_repository)],
) -> AuthenticatedClaims:
    if not repository.is_email_whitelisted(claims.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=WHITELIST_DENIED_DETAIL,
        )
    return claims
