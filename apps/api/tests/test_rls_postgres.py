from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jwt
import psycopg
import pytest
from fastapi.testclient import TestClient

from estudiamx_api.config import Settings
from estudiamx_api.main import create_app
from estudiamx_api.repository import PostgresAspiranteRepository

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATION_PATH = REPO_ROOT / "supabase" / "migrations" / "0001_initial_aspirantes_whitelist_rls.sql"

SUPABASE_AUTH_SHIM_SQL = """
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        CREATE ROLE anon NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        CREATE ROLE authenticated NOLOGIN;
    END IF;
END $$;

CREATE SCHEMA IF NOT EXISTS auth;
GRANT USAGE ON SCHEMA auth TO anon, authenticated;
GRANT USAGE ON SCHEMA public TO anon, authenticated;

CREATE OR REPLACE FUNCTION auth.jwt()
RETURNS jsonb
LANGUAGE sql
STABLE
AS $$
    SELECT COALESCE(
        NULLIF(current_setting('request.jwt.claims', true), ''),
        '{}'
    )::jsonb;
$$;

CREATE OR REPLACE FUNCTION auth.uid()
RETURNS uuid
LANGUAGE sql
STABLE
AS $$
    SELECT NULLIF(auth.jwt() ->> 'sub', '')::uuid;
$$;

GRANT EXECUTE ON FUNCTION auth.jwt() TO anon, authenticated;
GRANT EXECUTE ON FUNCTION auth.uid() TO anon, authenticated;
"""


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_postgres(dsn: str, timeout_seconds: float = 30.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with psycopg.connect(dsn, connect_timeout=2) as conn, conn.cursor() as cur:
                cur.execute("SELECT 1")
                return
        except psycopg.Error as exc:  # pragma: no cover - startup polling
            last_error = exc
            time.sleep(0.3)
    raise RuntimeError(f"PostgreSQL no estuvo listo en {timeout_seconds}s: {last_error}")


@pytest.fixture(scope="module")
def postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para ejecutar prueba RLS en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-rls-test-{uuid4().hex[:10]}"
    cmd = [
        "docker",
        "run",
        "--rm",
        "-d",
        "--name",
        container_name,
        "-e",
        "POSTGRES_USER=postgres",
        "-e",
        "POSTGRES_PASSWORD=postgres",
        "-e",
        "POSTGRES_DB=estudiamx_test",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar contenedor postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_test"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def migrated_postgres(postgres_dsn: str) -> str:
    assert MIGRATION_PATH.exists(), f"Falta migración SQL en {MIGRATION_PATH}"
    migration_sql = MIGRATION_PATH.read_text(encoding="utf-8")

    with psycopg.connect(postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        cur.execute(migration_sql)
        # Re-ejecutar migración para verificar idempotencia aditiva
        cur.execute(migration_sql)
    return postgres_dsn


def _set_supabase_session(cur: psycopg.Cursor, *, role: str, sub: str | None, email: str | None) -> None:
    cur.execute(f"SET LOCAL ROLE {role}")
    claims: dict[str, str] = {}
    if sub is not None:
        claims["sub"] = sub
    if email is not None:
        claims["email"] = email
    cur.execute("SELECT set_config('request.jwt.claims', %s, true)", (json.dumps(claims),))


def test_rls_enforces_strict_aspirante_isolation_and_whitelist(migrated_postgres: str) -> None:
    aspirante_a_id = str(uuid4())
    aspirante_b_id = str(uuid4())
    aspirante_c_id = str(uuid4())
    aspirante_d_id = str(uuid4())

    email_a = "mafer@ejemplo.mx"
    email_b = "otro.piloto@ejemplo.mx"
    email_c = "fuera.lista@ejemplo.mx"
    email_d = "inactivo@ejemplo.mx"

    # Sembrar lista blanca como superusuario (como lo haría el operador del piloto)
    with psycopg.connect(migrated_postgres, autocommit=True) as admin_conn, admin_conn.cursor() as cur:
        cur.execute("TRUNCATE public.aspirantes, public.pilot_whitelist")
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true), (%s, true), (%s, false)
            """,
            (email_a, email_b, email_d),
        )

        # Verificar RLS habilitado y forzado en ambas tablas
        cur.execute(
            """
            SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relname IN ('aspirantes', 'pilot_whitelist')
            ORDER BY relname
            """
        )
        rls_flags = cur.fetchall()
        assert rls_flags == [
            ("aspirantes", True, True),
            ("pilot_whitelist", True, True),
        ]

    # 1. anon y authenticated NO tienen acceso directo a pilot_whitelist ni anon a aspirantes
    with psycopg.connect(migrated_postgres) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="anon", sub=None, email=None)
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                cur.execute("SELECT * FROM public.pilot_whitelist")
        conn.rollback()

        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=aspirante_a_id, email=email_a)
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                cur.execute("SELECT * FROM public.pilot_whitelist")
        conn.rollback()

        with conn.cursor() as cur:
            _set_supabase_session(cur, role="anon", sub=None, email=None)
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                cur.execute("SELECT * FROM public.aspirantes")
        conn.rollback()

    # 2. Aspirante A (en lista blanca) crea y actualiza su propio registro
    with psycopg.connect(migrated_postgres) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=aspirante_a_id, email=email_a)
            cur.execute(
                "INSERT INTO public.aspirantes (id, email, nombre) VALUES (%s, %s, %s)",
                (aspirante_a_id, email_a, "Mafer"),
            )
            cur.execute(
                "UPDATE public.aspirantes SET tema_preferido = 'oscuro' WHERE id = %s",
                (aspirante_a_id,),
            )
            assert cur.rowcount == 1
        conn.commit()

    # 3. Aspirante B (en lista blanca) crea su propio registro
    with psycopg.connect(migrated_postgres) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=aspirante_b_id, email=email_b)
            cur.execute(
                "INSERT INTO public.aspirantes (id, email, nombre) VALUES (%s, %s, %s)",
                (aspirante_b_id, email_b, "Aspirante B"),
            )
        conn.commit()

    # 4. Aislamiento estricto: Aspirante A NO puede leer, modificar ni suplantar a Aspirante B
    with psycopg.connect(migrated_postgres) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=aspirante_a_id, email=email_a)

            cur.execute("SELECT id::text, email::text, nombre FROM public.aspirantes")
            rows = cur.fetchall()
            assert rows == [(aspirante_a_id, email_a, "Mafer")]

            cur.execute("SELECT * FROM public.aspirantes WHERE id = %s", (aspirante_b_id,))
            assert cur.fetchall() == []

            cur.execute(
                "UPDATE public.aspirantes SET nombre = 'Modificado por A' WHERE id = %s",
                (aspirante_b_id,),
            )
            assert cur.rowcount == 0
        conn.commit()

        # Aspirante A no puede insertar con el UUID de B
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=aspirante_a_id, email=email_a)
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                cur.execute(
                    "INSERT INTO public.aspirantes (id, email, nombre) VALUES (%s, %s, %s)",
                    (str(uuid4()), "suplantado@ejemplo.mx", "Fake"),
                )
        conn.rollback()

    # Confirmar que la fila de Aspirante B permaneció intacta
    with psycopg.connect(migrated_postgres) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=aspirante_b_id, email=email_b)
            cur.execute("SELECT nombre FROM public.aspirantes WHERE id = %s", (aspirante_b_id,))
            assert cur.fetchone() == ("Aspirante B",)
        conn.commit()

    # 5. Aspirante C (fuera de lista blanca) y Aspirante D (active=false) bloqueados por RLS
    for blocked_id, blocked_email in [(aspirante_c_id, email_c), (aspirante_d_id, email_d)]:
        with psycopg.connect(migrated_postgres) as conn:
            with conn.cursor() as cur:
                _set_supabase_session(
                    cur, role="authenticated", sub=blocked_id, email=blocked_email
                )
                cur.execute("SELECT * FROM public.aspirantes")
                assert cur.fetchall() == []

                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    cur.execute(
                        "INSERT INTO public.aspirantes (id, email, nombre) VALUES (%s, %s, %s)",
                        (blocked_id, blocked_email, "Bloqueado"),
                    )
            conn.rollback()


def test_fastapi_with_postgres_repository_end_to_end(migrated_postgres: str) -> None:
    secret = "e2e-supabase-jwt-secret-minimum-32-chars"
    email_ok = "e2e.mafer@ejemplo.mx"
    email_denied = "e2e.rechazado@ejemplo.mx"

    with psycopg.connect(migrated_postgres, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO public.pilot_whitelist (email, active) VALUES (%s, true) ON CONFLICT DO NOTHING",
            (email_ok,),
        )

    repo = PostgresAspiranteRepository(migrated_postgres)
    app = create_app(settings=Settings(supabase_jwt_secret=secret), repository=repo)
    client = TestClient(app)

    def sign(sub: str, email: str) -> str:
        now = datetime.now(tz=UTC)
        return jwt.encode(
            {
                "sub": sub,
                "email": email,
                "aud": "authenticated",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(hours=1)).timestamp()),
            },
            secret,
            algorithm="HS256",
        )

    ok_id = str(uuid4())
    ok_headers = {"Authorization": f"Bearer {sign(ok_id, email_ok)}"}
    res = client.get("/api/v1/me", headers=ok_headers)
    assert res.status_code == 200
    assert res.json() == {
        "aspirante_id": ok_id,
        "email": email_ok,
        "nombre": None,
        "tema_preferido": "claro",
        "rol": "aspirante",
        "entrevista_completada": False,
    }

    patch_res = client.patch(
        "/api/v1/me",
        headers=ok_headers,
        json={"nombre": "Mafer E2E", "tema_preferido": "oscuro"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["nombre"] == "Mafer E2E"
    assert patch_res.json()["tema_preferido"] == "oscuro"

    denied_headers = {"Authorization": f"Bearer {sign(str(uuid4()), email_denied)}"}
    denied_res = client.get("/api/v1/me", headers=denied_headers)
    assert denied_res.status_code == 403
    assert denied_res.json() == {
        "detail": "Tu correo no está autorizado para el piloto de estudIAmx."
    }
    repo.close()
