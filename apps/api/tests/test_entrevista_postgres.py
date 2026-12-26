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
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
MIGRATIONS = [
    MIGRATIONS_DIR / "0001_initial_aspirantes_whitelist_rls.sql",
    MIGRATIONS_DIR / "0002_catalogo_academico_taxonomia.sql",
    MIGRATIONS_DIR / "0003_seed_catalogo_oficial_mvp.sql",
    MIGRATIONS_DIR / "0004_entrevista_objetivos_admision.sql",
    MIGRATIONS_DIR / "0017_guias_componentes_practicos_inbal.sql",
]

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

JWT_SECRET = "entrevista-e2e-jwt-secret-minimum-32-chars"
EMAIL_A = "mafer.entrevista@ejemplo.mx"
EMAIL_B = "segundo.piloto@ejemplo.mx"

# IDs determinísticos del seed 0003
CARRERA_UNAM_AV = "40000000-0000-4000-8000-000000000001"  # UNAM Área 4 Artes Visuales
CARRERA_UAM_DI = "40000000-0000-4000-8000-000000000012"   # UAM CAD Diseño Industrial
CARRERA_INBAL_AV = "40000000-0000-4000-8000-000000000016"  # INBAL Artes Visuales (con prácticos)
MATERIA_MATEMATICAS = "70000000-0000-4000-8000-000000000001"
MATERIA_FISICA = "70000000-0000-4000-8000-000000000003"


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


def _make_token(sub: str, email: str) -> str:
    now = datetime.now(tz=UTC)
    return jwt.encode(
        {
            "sub": sub,
            "email": email,
            "aud": "authenticated",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
        },
        JWT_SECRET,
        algorithm="HS256",
    )


def _set_supabase_session(cur: psycopg.Cursor, *, role: str, sub: str, email: str) -> None:
    cur.execute(f"SET LOCAL ROLE {role}")
    cur.execute(
        "SELECT set_config('request.jwt.claims', %s, true)",
        (json.dumps({"sub": sub, "email": email}),),
    )


@pytest.fixture(scope="module")
def entrevista_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para ejecutar pruebas de entrevista en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-entr-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_entrevista",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar contenedor postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_entrevista"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def migrated_entrevista_db(entrevista_postgres_dsn: str) -> str:
    for path in MIGRATIONS:
        assert path.exists(), f"Falta migración SQL en {path}"

    with psycopg.connect(entrevista_postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        for path in MIGRATIONS:
            cur.execute(path.read_text(encoding="utf-8"))
        # Verificar idempotencia de 0004
        cur.execute(MIGRATIONS[-1].read_text(encoding="utf-8"))
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true), (%s, true)
            ON CONFLICT DO NOTHING
            """,
            (EMAIL_A, EMAIL_B),
        )
    return entrevista_postgres_dsn


@pytest.fixture(scope="module")
def entrevista_client(migrated_entrevista_db: str) -> Generator[TestClient, None, None]:
    repo = PostgresAspiranteRepository(migrated_entrevista_db)
    app = create_app(
        settings=Settings(database_url=migrated_entrevista_db, supabase_jwt_secret=JWT_SECRET),
        repository=repo,
    )
    try:
        yield TestClient(app)
    finally:
        repo.close()


def test_entrevista_crud_dedup_and_non_destructive_edit(entrevista_client: TestClient) -> None:
    aspirante_id = str(uuid4())
    headers = {"Authorization": f"Bearer {_make_token(aspirante_id, EMAIL_A)}"}

    # Antes de completar la entrevista, /me reporta entrevista_completada=False
    me_before = entrevista_client.get("/api/v1/me", headers=headers)
    assert me_before.status_code == 200
    assert me_before.json()["entrevista_completada"] is False

    # GET /api/v1/entrevista inicial devuelve estado vacío
    empty_resp = entrevista_client.get("/api/v1/entrevista", headers=headers)
    assert empty_resp.status_code == 200
    assert empty_resp.json()["completada"] is False
    assert empty_resp.json()["objetivos"] == []
    assert empty_resp.json()["tiene_componentes_practicos"] is False
    assert empty_resp.json()["componentes_practicos"] == []

    # PUT /api/v1/entrevista con 3 objetivos (UNAM, UAM, INBAL) y materias duplicadas intencionalmente
    payload = {
        "cuota_practica_semanal_min": 180,
        "promedio_bachillerato": 8.9,
        "contexto_abierto": "Trabajo en cafetería por las tardes; tengo huecos cortos de 25 min.",
        "objetivos": [
            {
                "carrera_id": CARRERA_UNAM_AV,
                "prioridad": "principal",
                "estado": "activo",
                "ventana_inicio": "2027-05-15",
                "ventana_fin": "2027-06-15",
                "fecha_examen_estimada": "2027-06-05",
            },
            {
                "carrera_id": CARRERA_UAM_DI,
                "prioridad": "principal",
                "estado": "activo",
                "ventana_inicio": "2027-06-01",
                "ventana_fin": "2027-07-01",
                "fecha_examen_estimada": "2027-06-20",
            },
            {
                "carrera_id": CARRERA_INBAL_AV,
                "prioridad": "secundario",
                "estado": "activo",
                "ventana_inicio": "2027-06-15",
                "ventana_fin": "2027-07-20",
                "fecha_examen_estimada": "2027-07-10",
            },
        ],
        "disponibilidad": [
            {"dia_semana": 1, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 2},
            {"dia_semana": 6, "tipo_ranura": "larga", "duracion_minutos": 90, "cantidad_ranuras": 1},
        ],
        "autopercepcion": [
            # Matemáticas repetida (compartida entre UNAM/UAM/INBAL) -> debe deduplicarse
            {"materia_id": MATERIA_MATEMATICAS, "nivel": "en_cero"},
            {"materia_id": MATERIA_MATEMATICAS, "nivel": "regular"},
            {"materia_id": MATERIA_FISICA, "nivel": "fuerte"},
        ],
    }

    put_resp = entrevista_client.put("/api/v1/entrevista", headers=headers, json=payload)
    assert put_resp.status_code == 200
    data = put_resp.json()
    assert data["completada"] is True
    assert data["cuota_practica_semanal_min"] == 180
    assert data["promedio_bachillerato"] == pytest.approx(8.9)
    assert data["tiene_componentes_practicos"] is True
    assert len(data["componentes_practicos"]) == 3
    assert all(cp["nombre"] and cp["descripcion"] for cp in data["componentes_practicos"])
    inbal_obj = next(o for o in data["objetivos"] if o["carrera_id"] == CARRERA_INBAL_AV)
    unam_obj = next(o for o in data["objetivos"] if o["carrera_id"] == CARRERA_UNAM_AV)
    assert len(inbal_obj["componentes_practicos"]) == 3
    assert unam_obj["componentes_practicos"] == []
    assert len(data["objetivos"]) == 3
    assert len(data["disponibilidad"]) == 2
    # Deduplicación canónica: solo 2 materias (Matemáticas en último valor "regular", Física "fuerte")
    auto_by_id = {item["materia_id"]: item for item in data["autopercepcion"]}
    assert len(auto_by_id) == 2
    assert auto_by_id[MATERIA_MATEMATICAS]["nivel"] == "regular"
    assert auto_by_id[MATERIA_FISICA]["nivel"] == "fuerte"

    # Ahora /me reporta entrevista_completada=True
    me_after = entrevista_client.get("/api/v1/me", headers=headers)
    assert me_after.status_code == 200
    assert me_after.json()["entrevista_completada"] is True

    # Edición posterior preserva ID de objetivo existente y mantiene completada=True
    unam_obj_id = next(o["id"] for o in data["objetivos"] if o["carrera_id"] == CARRERA_UNAM_AV)
    edit_payload = {
        **payload,
        "cuota_practica_semanal_min": 0,
        "objetivos": [
            {
                "carrera_id": CARRERA_UNAM_AV,
                "prioridad": "secundario",
                "estado": "activo",
                "ventana_inicio": "2027-05-15",
                "ventana_fin": "2027-06-15",
                "fecha_examen_estimada": "2027-06-05",
            },
            {
                "carrera_id": CARRERA_UAM_DI,
                "prioridad": "principal",
                "estado": "activo",
                "ventana_inicio": "2027-06-01",
                "ventana_fin": "2027-07-01",
                "fecha_examen_estimada": "2027-06-20",
            },
        ],
    }
    edit_resp = entrevista_client.put("/api/v1/entrevista", headers=headers, json=edit_payload)
    assert edit_resp.status_code == 200
    edited = edit_resp.json()
    assert edited["completada"] is True
    assert edited["tiene_componentes_practicos"] is False
    assert edited["componentes_practicos"] == []
    unam_edited = next(o for o in edited["objetivos"] if o["carrera_id"] == CARRERA_UNAM_AV)
    assert unam_edited["id"] == unam_obj_id
    assert unam_edited["prioridad"] == "secundario"


def test_entrevista_validation_errors(entrevista_client: TestClient) -> None:
    headers = {"Authorization": f"Bearer {_make_token(str(uuid4()), EMAIL_A)}"}

    # Sin objetivos activos -> 422
    no_objectives = entrevista_client.put(
        "/api/v1/entrevista",
        headers=headers,
        json={"objetivos": [], "disponibilidad": [], "autopercepcion": []},
    )
    assert no_objectives.status_code == 422

    # Promedio fuera de rango (5.5) -> 422
    bad_avg = entrevista_client.put(
        "/api/v1/entrevista",
        headers=headers,
        json={
            "promedio_bachillerato": 5.5,
            "objetivos": [{"carrera_id": CARRERA_UNAM_AV, "prioridad": "principal"}],
            "disponibilidad": [],
            "autopercepcion": [],
        },
    )
    assert bad_avg.status_code == 422

    # Duración inválida en ranura corta (15 min) y larga (120 min) -> 422
    bad_short = entrevista_client.put(
        "/api/v1/entrevista",
        headers=headers,
        json={
            "objetivos": [{"carrera_id": CARRERA_UNAM_AV, "prioridad": "principal"}],
            "disponibilidad": [
                {"dia_semana": 1, "tipo_ranura": "corta", "duracion_minutos": 15, "cantidad_ranuras": 1}
            ],
            "autopercepcion": [],
        },
    )
    assert bad_short.status_code == 422

    bad_long = entrevista_client.put(
        "/api/v1/entrevista",
        headers=headers,
        json={
            "objetivos": [{"carrera_id": CARRERA_UNAM_AV, "prioridad": "principal"}],
            "disponibilidad": [
                {"dia_semana": 2, "tipo_ranura": "larga", "duracion_minutos": 120, "cantidad_ranuras": 1}
            ],
            "autopercepcion": [],
        },
    )
    assert bad_long.status_code == 422


def test_rls_isolation_across_all_four_entrevista_tables(migrated_entrevista_db: str) -> None:
    asp_a = str(uuid4())
    asp_b = str(uuid4())
    rls_email_a = "rls.entrevista.a@ejemplo.mx"
    rls_email_b = "rls.entrevista.b@ejemplo.mx"

    # Verificar ENABLE + FORCE RLS en las 4 tablas y sembrar lista blanca para esta prueba
    with psycopg.connect(migrated_entrevista_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true), (%s, true)
            ON CONFLICT DO NOTHING
            """,
            (rls_email_a, rls_email_b),
        )
        cur.execute(
            """
            SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relname IN (
                  'entrevista_inicial',
                  'objetivos_admision',
                  'disponibilidad_semanal',
                  'autopercepcion_materias'
              )
            ORDER BY relname
            """
        )
        assert cur.fetchall() == [
            ("autopercepcion_materias", True, True),
            ("disponibilidad_semanal", True, True),
            ("entrevista_inicial", True, True),
            ("objetivos_admision", True, True),
        ]

    # Insertar datos para Aspirante A y Aspirante B bajo sus respectivos roles RLS
    for asp_id, email, contexto in [
        (asp_a, rls_email_a, "Contexto privado de A"),
        (asp_b, rls_email_b, "Contexto privado de B"),
    ]:
        with psycopg.connect(migrated_entrevista_db) as conn:
            with conn.cursor() as cur:
                _set_supabase_session(cur, role="authenticated", sub=asp_id, email=email)
                cur.execute(
                    "INSERT INTO public.aspirantes (id, email) VALUES (%s, %s)",
                    (asp_id, email),
                )
                cur.execute(
                    """
                    INSERT INTO public.entrevista_inicial (aspirante_id, completada, contexto_abierto)
                    VALUES (%s, true, %s)
                    """,
                    (asp_id, contexto),
                )
                cur.execute(
                    """
                    INSERT INTO public.objetivos_admision (aspirante_id, carrera_id, prioridad)
                    VALUES (%s, %s, 'principal')
                    """,
                    (asp_id, CARRERA_UNAM_AV),
                )
                cur.execute(
                    """
                    INSERT INTO public.disponibilidad_semanal
                        (aspirante_id, dia_semana, tipo_ranura, duracion_minutos, cantidad_ranuras)
                    VALUES (%s, 1, 'corta', 25, 1)
                    """,
                    (asp_id,),
                )
                cur.execute(
                    """
                    INSERT INTO public.autopercepcion_materias (aspirante_id, materia_id, nivel)
                    VALUES (%s, %s, 'regular')
                    """,
                    (asp_id, MATERIA_MATEMATICAS),
                )
            conn.commit()

    # Aspirante A solo ve sus propias filas y NO puede modificar ni leer nada de Aspirante B
    with psycopg.connect(migrated_entrevista_db) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=asp_a, email=rls_email_a)

            for table in (
                "entrevista_inicial",
                "objetivos_admision",
                "disponibilidad_semanal",
                "autopercepcion_materias",
            ):
                cur.execute(f"SELECT aspirante_id::text FROM public.{table}")
                ids = [row[0] for row in cur.fetchall()]
                assert ids == [asp_a], f"Fuga RLS en {table}: {ids}"

            cur.execute(
                "UPDATE public.entrevista_inicial SET contexto_abierto = 'Hack' WHERE aspirante_id = %s",
                (asp_b,),
            )
            assert cur.rowcount == 0
        conn.commit()
