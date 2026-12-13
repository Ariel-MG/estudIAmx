from __future__ import annotations

from typing import Any
from uuid import UUID

import jwt
from fastapi import HTTPException, status
from jwt import InvalidTokenError, PyJWKClient
from pydantic import BaseModel

HS_ALGORITHMS = {"HS256", "HS384", "HS512"}
ASYMMETRIC_ALGORITHMS = {"RS256", "ES256"}


class AuthenticatedClaims(BaseModel):
    sub: UUID
    email: str
    role: str = "aspirante"
    nombre_sugerido: str | None = None
    raw_claims: dict[str, Any] = {}


def _unauthorized(detail: str = "Token de autenticación inválido o faltante.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


class SupabaseJWTVerifier:
    """Valida JWTs emitidos por Supabase Auth (HS256 vía secreto o RS256/ES256 vía JWKS)."""

    def __init__(
        self,
        *,
        jwt_secret: str | None = None,
        supabase_url: str | None = None,
        audience: str = "authenticated",
        jwks_client: PyJWKClient | None = None,
    ) -> None:
        self._jwt_secret = jwt_secret
        self._supabase_url = supabase_url.rstrip("/") if supabase_url else None
        self._audience = audience
        self._jwks_client = jwks_client

    def _get_jwks_client(self) -> PyJWKClient:
        if self._jwks_client is not None:
            return self._jwks_client
        if not self._supabase_url:
            raise _unauthorized("No hay fuente JWKS configurada para validar el token.")
        jwks_url = f"{self._supabase_url}/auth/v1/.well-known/jwks.json"
        self._jwks_client = PyJWKClient(jwks_url)
        return self._jwks_client

    def verify_token(self, token: str) -> AuthenticatedClaims:
        if not token or not token.strip():
            raise _unauthorized("Token de autenticación faltante.")

        try:
            header = jwt.get_unverified_header(token)
        except InvalidTokenError as exc:
            raise _unauthorized("Encabezado JWT inválido.") from exc

        alg = header.get("alg")
        if not isinstance(alg, str) or alg.lower() == "none":
            raise _unauthorized("Algoritmo JWT no permitido.")

        decode_options = {
            "require": ["exp", "sub", "email"],
            "verify_signature": True,
            "verify_exp": True,
            "verify_aud": bool(self._audience),
        }

        try:
            if alg in HS_ALGORITHMS:
                if not self._jwt_secret:
                    raise _unauthorized("Secreto JWT de Supabase no configurado.")
                payload = jwt.decode(
                    token,
                    self._jwt_secret,
                    algorithms=[alg],
                    audience=self._audience if self._audience else None,
                    options=decode_options,
                )
            elif alg in ASYMMETRIC_ALGORITHMS:
                signing_key = self._get_jwks_client().get_signing_key_from_jwt(token)
                payload = jwt.decode(
                    token,
                    signing_key.key,
                    algorithms=[alg],
                    audience=self._audience if self._audience else None,
                    options=decode_options,
                )
            else:
                raise _unauthorized("Algoritmo JWT no soportado.")
        except HTTPException:
            raise
        except InvalidTokenError as exc:
            raise _unauthorized("Token de autenticación inválido o expirado.") from exc
        except Exception as exc:
            raise _unauthorized("No se pudo verificar el token de autenticación.") from exc

        raw_sub = payload.get("sub")
        raw_email = payload.get("email")
        if not isinstance(raw_sub, str) or not isinstance(raw_email, str) or not raw_email.strip():
            raise _unauthorized("El token no contiene identidad válida (sub/email).")

        try:
            aspirante_id = UUID(raw_sub)
        except ValueError as exc:
            raise _unauthorized("El identificador sub del token no es un UUID válido.") from exc

        user_metadata = payload.get("user_metadata")
        nombre_sugerido: str | None = None
        if isinstance(user_metadata, dict):
            candidate = user_metadata.get("full_name") or user_metadata.get("name")
            if isinstance(candidate, str) and candidate.strip():
                nombre_sugerido = candidate.strip()

        return AuthenticatedClaims(
            sub=aspirante_id,
            email=raw_email.strip().lower(),
            role="aspirante",
            nombre_sugerido=nombre_sugerido,
            raw_claims=payload,
        )
