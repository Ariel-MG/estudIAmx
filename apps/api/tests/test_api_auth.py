from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from estudiamx_api.auth import SupabaseJWTVerifier
from estudiamx_api.config import Settings
from estudiamx_api.main import create_app
from estudiamx_api.repository import InMemoryAspiranteRepository

TEST_JWT_SECRET = "test-supabase-jwt-secret-with-at-least-32-bytes"
WHITELISTED_EMAIL = "mafer@ejemplo.mx"
UNAUTHORIZED_EMAIL = "intruso@ejemplo.mx"


def make_hs256_token(
    *,
    sub: str | None = None,
    email: str | None = WHITELISTED_EMAIL,
    secret: str = TEST_JWT_SECRET,
    expires_delta: timedelta = timedelta(hours=1),
    extra_claims: dict[str, Any] | None = None,
    aud: str = "authenticated",
) -> str:
    now = datetime.now(tz=UTC)
    payload: dict[str, Any] = {
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "aud": aud,
        "role": "authenticated",
    }
    if sub is not None:
        payload["sub"] = sub
    if email is not None:
        payload["email"] = email
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, secret, algorithm="HS256")


@pytest.fixture
def repo() -> InMemoryAspiranteRepository:
    return InMemoryAspiranteRepository(whitelisted_emails={WHITELISTED_EMAIL})


@pytest.fixture
def client(repo: InMemoryAspiranteRepository) -> TestClient:
    settings = Settings(
        supabase_jwt_secret=TEST_JWT_SECRET,
        cors_origins="http://localhost:5173,https://estudiamx.pages.dev",
    )
    app = create_app(settings=settings, repository=repo)
    return TestClient(app)


def test_health_is_public(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "unconfigured"}


def test_health_returns_503_without_leaking_secrets_when_db_fails() -> None:
    class FailingHealthRepo(InMemoryAspiranteRepository):
        def check_database_health(self) -> str:
            return "error"

    app = create_app(
        settings=Settings(
            database_url="postgresql://postgres:super-secret-password@db.internal:5432/estudiamx",
            supabase_jwt_secret=TEST_JWT_SECRET,
        ),
        repository=FailingHealthRepo(),
    )
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "error"}
    assert "super-secret-password" not in response.text
    assert "db.internal" not in response.text


def test_cors_allows_configured_origin_and_blocks_unknown(client: TestClient) -> None:
    allowed = client.options(
        "/api/v1/me",
        headers={
            "Origin": "https://estudiamx.pages.dev",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization, Content-Type, CF-Access-Jwt-Assertion",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "https://estudiamx.pages.dev"
    allow_headers = (allowed.headers.get("access-control-allow-headers") or "").lower()
    assert "cf-access-jwt-assertion" in allow_headers

    blocked = client.options(
        "/api/v1/me",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert blocked.headers.get("access-control-allow-origin") is None


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Basic abc123"},
        {"Authorization": "Bearer"},
        {"Authorization": "Bearer not.a.valid.jwt"},
    ],
)
def test_me_rejects_missing_or_malformed_token_with_401(
    client: TestClient, headers: dict[str, str]
) -> None:
    response = client.get("/api/v1/me", headers=headers)
    assert response.status_code == 401


def test_me_rejects_invalid_signature_with_401(client: TestClient) -> None:
    token = make_hs256_token(sub=str(uuid4()), secret="wrong-secret-key-that-does-not-match-32b")
    response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_me_rejects_expired_token_with_401(client: TestClient) -> None:
    token = make_hs256_token(sub=str(uuid4()), expires_delta=timedelta(minutes=-5))
    response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_me_rejects_token_missing_sub_or_email_with_401(client: TestClient) -> None:
    no_sub = make_hs256_token(sub=None, email=WHITELISTED_EMAIL)
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {no_sub}"}).status_code == 401

    bad_sub = make_hs256_token(sub="not-a-uuid", email=WHITELISTED_EMAIL)
    assert (
        client.get("/api/v1/me", headers={"Authorization": f"Bearer {bad_sub}"}).status_code == 401
    )

    no_email = make_hs256_token(sub=str(uuid4()), email=None)
    assert (
        client.get("/api/v1/me", headers={"Authorization": f"Bearer {no_email}"}).status_code == 401
    )


def test_me_rejects_alg_none_token_with_401(client: TestClient) -> None:
    unsigned_token = jwt.encode(
        {
            "sub": str(uuid4()),
            "email": WHITELISTED_EMAIL,
            "exp": int((datetime.now(tz=UTC) + timedelta(hours=1)).timestamp()),
            "aud": "authenticated",
        },
        key=None,
        algorithm="none",
    )
    response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {unsigned_token}"})
    assert response.status_code == 401


def test_non_whitelisted_email_gets_403_on_get_and_patch(client: TestClient) -> None:
    token = make_hs256_token(sub=str(uuid4()), email=UNAUTHORIZED_EMAIL)
    headers = {"Authorization": f"Bearer {token}"}

    get_resp = client.get("/api/v1/me", headers=headers)
    assert get_resp.status_code == 403
    assert get_resp.json() == {
        "detail": "Tu correo no está autorizado para el piloto de estudIAmx."
    }

    patch_resp = client.patch("/api/v1/me", headers=headers, json={"tema_preferido": "oscuro"})
    assert patch_resp.status_code == 403
    assert patch_resp.json() == {
        "detail": "Tu correo no está autorizado para el piloto de estudIAmx."
    }


def test_whitelisted_aspirante_first_login_upsert_and_profile_update(client: TestClient) -> None:
    aspirante_id = uuid4()
    token = make_hs256_token(
        sub=str(aspirante_id),
        email="Mafer@Ejemplo.MX",  # case-insensitive match
        extra_claims={"user_metadata": {"full_name": "Mafer"}},
    )
    headers = {"Authorization": f"Bearer {token}"}

    first_resp = client.get("/api/v1/me", headers=headers)
    assert first_resp.status_code == 200
    assert first_resp.json() == {
        "aspirante_id": str(aspirante_id),
        "email": "mafer@ejemplo.mx",
        "nombre": "Mafer",
        "tema_preferido": "claro",
        "rol": "aspirante",
        "entrevista_completada": False,
    }

    patch_resp = client.patch(
        "/api/v1/me",
        headers=headers,
        json={"nombre": "María Fernanda", "tema_preferido": "oscuro"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json() == {
        "aspirante_id": str(aspirante_id),
        "email": "mafer@ejemplo.mx",
        "nombre": "María Fernanda",
        "tema_preferido": "oscuro",
        "rol": "aspirante",
        "entrevista_completada": False,
    }

    second_get = client.get("/api/v1/me", headers=headers)
    assert second_get.status_code == 200
    assert second_get.json()["nombre"] == "María Fernanda"
    assert second_get.json()["tema_preferido"] == "oscuro"


def test_patch_me_validates_tema_preferido_and_forbids_extra_fields(client: TestClient) -> None:
    token = make_hs256_token(sub=str(uuid4()), email=WHITELISTED_EMAIL)
    headers = {"Authorization": f"Bearer {token}"}

    bad_theme = client.patch("/api/v1/me", headers=headers, json={"tema_preferido": "sepia"})
    assert bad_theme.status_code == 422

    extra_field = client.patch("/api/v1/me", headers=headers, json={"rol": "admin"})
    assert extra_field.status_code == 422


def test_rs256_jwks_verification_succeeds(repo: InMemoryAspiranteRepository) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()

    class StubSigningKey:
        def __init__(self, key: Any) -> None:
            self.key = key

    class StubJWKClient:
        def get_signing_key_from_jwt(self, _token: str) -> StubSigningKey:
            return StubSigningKey(public_key)

    verifier = SupabaseJWTVerifier(
        supabase_url="https://demo.supabase.co",
        jwt_secret=None,
        jwks_client=StubJWKClient(),  # type: ignore[arg-type]
    )
    app = create_app(settings=Settings(), repository=repo, jwt_verifier=verifier)
    client = TestClient(app)

    aspirante_id = UUID("11111111-1111-4111-8111-111111111111")
    now = datetime.now(tz=UTC)
    rs256_token = jwt.encode(
        {
            "sub": str(aspirante_id),
            "email": WHITELISTED_EMAIL,
            "aud": "authenticated",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-kid"},
    )

    resp = client.get("/api/v1/me", headers={"Authorization": f"Bearer {rs256_token}"})
    assert resp.status_code == 200
    assert resp.json()["aspirante_id"] == str(aspirante_id)
