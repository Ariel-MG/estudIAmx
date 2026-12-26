from __future__ import annotations

import itertools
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

from estudiamx_api.repository import PostgresAspiranteRepository
from estudiamx_api.schemas import IniciarPracticaRequest

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
TEMA_CINEMATICA = "80000000-0000-4000-8000-000000000006"
MATERIA_FISICA = "70000000-0000-4000-8000-000000000003"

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
RETURNS jsonb LANGUAGE sql STABLE AS $$
    SELECT COALESCE(NULLIF(current_setting('request.jwt.claims', true), ''), '{}')::jsonb;
$$;

CREATE OR REPLACE FUNCTION auth.uid()
RETURNS uuid LANGUAGE sql STABLE AS $$
    SELECT NULLIF(auth.jwt() ->> 'sub', '')::uuid;
$$;

GRANT EXECUTE ON FUNCTION auth.jwt() TO anon, authenticated;
GRANT EXECUTE ON FUNCTION auth.uid() TO anon, authenticated;
"""


def _norm(texto: str) -> str:
    return " ".join(texto.strip().lower().split())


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
def full_db_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para pruebas de selección en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-sel-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_sel",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_sel"
    try:
        _wait_for_postgres(dsn)
        migrations = sorted(MIGRATIONS_DIR.glob("*.sql"))
        with psycopg.connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute(SUPABASE_AUTH_SHIM_SQL)
            for path in migrations:
                cur.execute(path.read_text(encoding="utf-8"))
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def seeded_repo_and_asp(full_db_dsn: str) -> Generator[tuple[PostgresAspiranteRepository, str], None, None]:
    asp_id = uuid4()
    email = f"sel-{asp_id.hex[:8]}@ejemplo.mx"
    with psycopg.connect(full_db_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO public.pilot_whitelist (email, active) VALUES (%s, true) ON CONFLICT DO NOTHING",
            (email,),
        )
        cur.execute(
            "INSERT INTO public.aspirantes (id, email) VALUES (%s, %s)",
            (asp_id, email),
        )
    repo = PostgresAspiranteRepository(full_db_dsn)
    try:
        yield repo, str(asp_id)
    finally:
        repo.close()


def test_practica_cinematica_no_repite_enunciados_ni_grupos_consecutivos(
    full_db_dsn: str,
    seeded_repo_and_asp: tuple[PostgresAspiranteRepository, str],
) -> None:
    repo, asp_str = seeded_repo_and_asp
    from uuid import UUID

    sesion = repo.iniciar_practica(
        UUID(asp_str),
        IniciarPracticaRequest(tema_id=UUID(TEMA_CINEMATICA), limite=6),
    )
    assert sesion is not None
    assert len(sesion.reactivos) == 6

    enunciados = [_norm(r.enunciado_md) for r in sesion.reactivos]
    assert len(set(enunciados)) == len(enunciados), (
        f"Enunciados repetidos en Práctica de Cinemática y vectores: {enunciados}"
    )

    ids = [r.id for r in sesion.reactivos]
    with psycopg.connect(full_db_dsn) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id, grupo_variacion_id FROM public.reactivos WHERE id = ANY(%s::uuid[])",
            (ids,),
        )
        grp_by_id = dict(cur.fetchall())

    grupos = [grp_by_id[rid] for rid in ids]
    for prev, cur_grp in itertools.pairwise(grupos):
        if prev is not None and cur_grp is not None:
            assert prev != cur_grp, f"Grupos de variación consecutivos en Cinemática: {grupos}"


def test_practica_todos_los_temas_sin_enunciados_duplicados(
    full_db_dsn: str,
    seeded_repo_and_asp: tuple[PostgresAspiranteRepository, str],
) -> None:
    repo, asp_str = seeded_repo_and_asp
    from uuid import UUID

    with psycopg.connect(full_db_dsn) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT t.id, t.slug
            FROM public.temas t
            INNER JOIN public.reactivos r ON r.tema_id = t.id
            WHERE r.estado = 'publicado'
            ORDER BY t.slug
            """
        )
        temas = cur.fetchall()

    assert len(temas) >= 20
    repetidos: list[str] = []
    for tema_id, tema_slug in temas:
        sesion = repo.iniciar_practica(
            UUID(asp_str),
            IniciarPracticaRequest(tema_id=tema_id, limite=6),
        )
        assert sesion is not None
        enunciados = [_norm(r.enunciado_md) for r in sesion.reactivos]
        if len(set(enunciados)) != len(enunciados):
            repetidos.append(f"{tema_slug} ({len(enunciados) - len(set(enunciados))} dup)")

    assert not repetidos, f"Temas con enunciados repetidos en Práctica: {repetidos}"


def test_diagnostico_todas_las_materias_sin_enunciados_duplicados(
    full_db_dsn: str,
    seeded_repo_and_asp: tuple[PostgresAspiranteRepository, str],
) -> None:
    repo, asp_str = seeded_repo_and_asp
    from uuid import UUID

    with psycopg.connect(full_db_dsn) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT m.id, m.slug
            FROM public.materias m
            INNER JOIN public.temas t ON t.materia_id = m.id
            INNER JOIN public.reactivos r ON r.tema_id = t.id
            WHERE r.estado = 'publicado'
            ORDER BY m.slug
            """
        )
        materias = cur.fetchall()

    assert len(materias) >= 5
    repetidos: list[str] = []
    for mat_id, mat_slug in materias:
        diag = repo.iniciar_diagnostico_materia(UUID(asp_str), mat_id)
        assert diag is not None
        enunciados = [_norm(r.enunciado_md) for r in diag.reactivos]
        if len(set(enunciados)) != len(enunciados):
            repetidos.append(f"{mat_slug} ({len(enunciados) - len(set(enunciados))} dup)")
        if str(mat_id) == MATERIA_FISICA:
            assert len(diag.reactivos) == 10

    assert not repetidos, f"Materias con enunciados repetidos en Diagnóstico: {repetidos}"
