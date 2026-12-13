from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time
from collections.abc import Generator
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

from estudiamx_content.simulacros_generator import generar_sql_seed_simulacros_ola_1

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
SEED_0011_PATH = MIGRATIONS_DIR / "0011_seed_simulacros_ola_1.sql"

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
def simulacros_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para pruebas de simulacros en postgres:16-alpine")

    port = _find_free_port()
    container_name = f"estudiamx-sim-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_sim_test",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_sim_test"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            check=False,
            capture_output=True,
            text=True,
        )


def test_archivo_0011_coincide_deterministamente_con_generador() -> None:
    assert SEED_0011_PATH.exists(), "Debe existir supabase/migrations/0011_seed_simulacros_ola_1.sql"
    generado = generar_sql_seed_simulacros_ola_1()
    actual = SEED_0011_PATH.read_text(encoding="utf-8")
    assert actual == generado


def test_migraciones_0001_a_0011_idempotentes_y_cobertura_simulacros_completos(
    simulacros_postgres_dsn: str,
) -> None:
    prefixes = {f"{i:04d}" for i in range(1, 12)}
    migration_files = sorted(
        p for p in MIGRATIONS_DIR.glob("*.sql") if p.name[:4] in prefixes
    )
    assert any(p.name == "0011_seed_simulacros_ola_1.sql" for p in migration_files)

    # Ejecutar 0001..0011 DOS veces para demostrar idempotencia
    with psycopg.connect(simulacros_postgres_dsn, autocommit=True) as conn:
        conn.execute(SUPABASE_AUTH_SHIM_SQL)
        conteos_por_corrida: list[int] = []
        for _pass in range(2):
            for mig in migration_files:
                conn.execute(mig.read_text(encoding="utf-8"))
            total_pass = conn.execute("SELECT count(*) FROM public.reactivos").fetchone()[0]
            conteos_por_corrida.append(total_pass)

        assert conteos_por_corrida[0] == conteos_por_corrida[1]

        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT e.slug, count(*)
                FROM public.reactivos r
                JOIN public.examenes_admision e ON e.id = r.examen_referencia_id
                WHERE r.estado = 'publicado' AND r.origen = 'propio_verificado'
                GROUP BY e.slug
                """
            )
            por_examen = dict(cur.fetchall())

            # Verificar que ningún reactivo viola origen o número de incisos del examen
            cur.execute(
                """
                SELECT count(*)
                FROM public.reactivos r
                JOIN public.examenes_admision e ON e.id = r.examen_referencia_id
                WHERE r.origen <> 'propio_verificado'
                   OR jsonb_array_length(r.opciones) <> e.num_incisos
                """
            )
            invalidos = cur.fetchone()[0]

            # Verificar que cada Materia de cada Examen del piloto tiene >= num_reactivos oficial
            cur.execute(
                """
                SELECT
                    e.slug AS examen_slug,
                    m.slug AS materia_slug,
                    sm.num_reactivos AS requeridos,
                    count(r.id) AS disponibles
                FROM public.examenes_admision e
                JOIN public.secciones_teoricas st ON st.examen_id = e.id
                JOIN public.seccion_materias sm ON sm.seccion_id = st.id
                JOIN public.materias m ON m.id = sm.materia_id
                LEFT JOIN public.temas t ON t.materia_id = m.id
                LEFT JOIN public.reactivos r
                    ON r.tema_id = t.id
                   AND r.examen_referencia_id = e.id
                   AND r.estado = 'publicado'
                   AND r.origen = 'propio_verificado'
                WHERE e.slug IN ('unam-area-4', 'ipn-area-1', 'uam-cad', 'inbal-esmeralda-av')
                GROUP BY e.slug, m.slug, sm.num_reactivos
                ORDER BY e.slug, m.slug
                """
            )
            cobertura_materias = cur.fetchall()

    assert invalidos == 0
    assert por_examen["unam-area-4"] >= 120
    assert por_examen["ipn-area-1"] >= 140
    assert por_examen["uam-cad"] >= 80
    assert por_examen["inbal-esmeralda-av"] >= 20

    for examen_slug, materia_slug, requeridos, disponibles in cobertura_materias:
        assert disponibles >= requeridos, (
            f"Faltan reactivos para {examen_slug} / {materia_slug}: "
            f"disponibles={disponibles}, requeridos={requeridos}"
        )
