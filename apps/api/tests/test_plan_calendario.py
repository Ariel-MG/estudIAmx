from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
from collections.abc import Generator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jwt
import psycopg
import pytest
from fastapi.testclient import TestClient

from estudiamx_api.config import Settings
from estudiamx_api.main import create_app
from estudiamx_api.planner import (
    ComponentePracticoPlanInput,
    DisponibilidadSlot,
    MateriaPlanInput,
    ObjetivoPlanInput,
    TemaPlanInput,
    generar_plan_y_calendario,
)
from estudiamx_api.repository import PostgresAspiranteRepository

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
MIGRATIONS = [
    MIGRATIONS_DIR / "0001_initial_aspirantes_whitelist_rls.sql",
    MIGRATIONS_DIR / "0002_catalogo_academico_taxonomia.sql",
    MIGRATIONS_DIR / "0003_seed_catalogo_oficial_mvp.sql",
    MIGRATIONS_DIR / "0004_entrevista_objetivos_admision.sql",
    MIGRATIONS_DIR / "0007_plan_estudio_calendario.sql",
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

JWT_SECRET = "plan-e2e-jwt-secret-with-at-least-32-bytes"
EMAIL_MAFER = "mafer.plan@ejemplo.mx"
EMAIL_OTRO = "otro.plan@ejemplo.mx"

CARRERA_UNAM_AV = "40000000-0000-4000-8000-000000000001"
CARRERA_UAM_DI = "40000000-0000-4000-8000-000000000012"
CARRERA_INBAL_AV = "40000000-0000-4000-8000-000000000016"
MATERIA_MATEMATICAS = "70000000-0000-4000-8000-000000000001"
MATERIA_FISICA = "70000000-0000-4000-8000-000000000003"
MATERIA_FILOSOFIA = "70000000-0000-4000-8000-000000000010"


# ---------------------------------------------------------------------------
# 1. Pruebas unitarias puras y determinísticas del motor planner.py
# ---------------------------------------------------------------------------
def _sample_materia(nombre: str, temas: list[str]) -> MateriaPlanInput:
    mat_id = uuid4()
    return MateriaPlanInput(
        materia_id=mat_id,
        nombre=nombre,
        temas=[
            TemaPlanInput(tema_id=uuid4(), nombre=t, orden=idx + 1)
            for idx, t in enumerate(temas)
        ],
    )


def test_planner_long_horizon_caps_final_phases_and_adds_pulse_simulacros() -> None:
    hoy = date(2026, 6, 1)
    examen = date(2027, 6, 15)  # ~54 semanas (>6 meses)
    mat_math = _sample_materia("Matemáticas", ["Álgebra", "Funciones", "Trigonometría"])
    obj = ObjetivoPlanInput(
        objetivo_id=uuid4(),
        carrera_id=uuid4(),
        carrera_nombre="Artes Visuales",
        institucion_nombre="UNAM",
        prioridad="principal",
        fecha_examen=examen,
        materias=[mat_math],
        componentes_practicos=[],
    )
    slots = [
        DisponibilidadSlot(dia_semana=0, tipo_ranura="corta", duracion_minutos=25, cantidad_ranuras=1),
        DisponibilidadSlot(dia_semana=5, tipo_ranura="larga", duracion_minutos=60, cantidad_ranuras=1),
    ]

    result = generar_plan_y_calendario(
        hoy=hoy,
        objetivos=[obj],
        disponibilidad=slots,
        cuota_practica_semanal_min=0,
        autopercepcion={mat_math.materia_id: "en_cero"},
    )

    assert result.horizonte_tipo == "largo"
    assert len(result.fases) == 4
    nombres = [f.nombre for f in result.fases]
    assert nombres == [
        "Cimientos",
        "Refuerzo dirigido",
        "Simulacros por Institución",
        "Afinación final",
    ]
    # Últimas dos fases acotadas a 10–12 semanas
    semanas_finales = result.fases[2].semanas + result.fases[3].semanas
    assert 10 <= semanas_finales <= 12
    # Refuerzo dirigido incluye simulacro de pulso cada 6–8 semanas
    assert result.fases[1].simulacro_pulso_cada_semanas is not None
    assert 6 <= result.fases[1].simulacro_pulso_cada_semanas <= 8
    assert result.reparto_objetivos.porcentaje_principal == 100
    assert result.reparto_objetivos.porcentaje_secundario == 0


def test_planner_short_horizon_merges_cimientos_and_refuerzo() -> None:
    hoy = date(2027, 5, 1)
    examen = date(2027, 6, 12)  # 6 semanas (<8 semanas)
    mat_math = _sample_materia("Matemáticas", ["Álgebra", "Funciones"])
    obj = ObjetivoPlanInput(
        objetivo_id=uuid4(),
        carrera_id=uuid4(),
        carrera_nombre="Diseño Industrial",
        institucion_nombre="UAM",
        prioridad="principal",
        fecha_examen=examen,
        materias=[mat_math],
        componentes_practicos=[],
    )
    slots = [
        DisponibilidadSlot(dia_semana=1, tipo_ranura="corta", duracion_minutos=25, cantidad_ranuras=2),
        DisponibilidadSlot(dia_semana=3, tipo_ranura="larga", duracion_minutos=60, cantidad_ranuras=1),
    ]

    result = generar_plan_y_calendario(
        hoy=hoy,
        objetivos=[obj],
        disponibilidad=slots,
        cuota_practica_semanal_min=0,
        autopercepcion={},
    )

    assert result.horizonte_tipo == "corto"
    nombres = [f.nombre for f in result.fases]
    assert nombres == [
        "Refuerzo intensivo",
        "Simulacros por Institución",
        "Afinación final",
    ]


def test_planner_multi_objective_75_25_overlap_and_protected_practicals() -> None:
    hoy = date(2027, 2, 1)
    examen_unam = date(2027, 6, 1)  # ~17 semanas (estándar)
    mat_shared = _sample_materia("Matemáticas", ["Álgebra", "Funciones"])
    mat_filosofia = _sample_materia("Filosofía", ["Lógica", "Estética"])
    mat_arte = _sample_materia("Historia del Arte", ["Arte clásico", "Contemporáneo"])
    cp_taller = ComponentePracticoPlanInput(
        componente_practico_id=uuid4(),
        nombre="Taller práctico de dibujo y composición",
        descripcion="Práctica de observación y claroscuro",
    )

    obj_principal = ObjetivoPlanInput(
        objetivo_id=uuid4(),
        carrera_id=uuid4(),
        carrera_nombre="Artes Visuales",
        institucion_nombre="UNAM",
        prioridad="principal",
        fecha_examen=examen_unam,
        materias=[mat_shared, mat_filosofia],
        componentes_practicos=[],
    )
    obj_secundario = ObjetivoPlanInput(
        objetivo_id=uuid4(),
        carrera_id=uuid4(),
        carrera_nombre="Licenciatura en Artes Visuales",
        institucion_nombre="INBAL",
        prioridad="secundario",
        fecha_examen=date(2027, 7, 1),
        materias=[mat_shared, mat_arte],
        componentes_practicos=[cp_taller],
    )

    slots = [
        DisponibilidadSlot(dia_semana=0, tipo_ranura="corta", duracion_minutos=25, cantidad_ranuras=2),
        DisponibilidadSlot(dia_semana=2, tipo_ranura="corta", duracion_minutos=25, cantidad_ranuras=2),
        DisponibilidadSlot(dia_semana=4, tipo_ranura="larga", duracion_minutos=60, cantidad_ranuras=2),
        DisponibilidadSlot(dia_semana=5, tipo_ranura="larga", duracion_minutos=90, cantidad_ranuras=2),
    ]

    result = generar_plan_y_calendario(
        hoy=hoy,
        objetivos=[obj_principal, obj_secundario],
        disponibilidad=slots,
        cuota_practica_semanal_min=120,
        autopercepcion={
            mat_shared.materia_id: "en_cero",
            mat_filosofia.materia_id: "fuerte",
            mat_arte.materia_id: "regular",
        },
    )

    assert result.horizonte_tipo == "estandar"
    assert result.reparto_objetivos.porcentaje_principal == 75
    assert result.reparto_objetivos.porcentaje_secundario == 25
    assert "Matemáticas" in result.reparto_objetivos.materias_compartidas

    # Protección estricta de Componentes prácticos (>=120 min cubiertos y protegido=True)
    practicos = [b for b in result.bloques if b.tipo == "componente_practico"]
    assert len(practicos) >= 1
    assert all(b.protegido for b in practicos)
    assert sum(b.duracion_minutos for b in practicos) >= 120

    # Ranuras cortas (<=30 min) no-prácticas son exclusivamente practica_tema o repaso_errores
    cortos_teoricos = [
        b for b in result.bloques if not b.protegido and b.duracion_minutos <= 30
    ]
    assert len(cortos_teoricos) > 0
    assert all(b.tipo in ("practica_tema", "repaso_errores") for b in cortos_teoricos)

    # Ranuras largas (>=45 min) no-prácticas son tema_nuevo o simulacro, priorizando en_cero primero
    largos_teoricos = [
        b for b in result.bloques if not b.protegido and b.duracion_minutos >= 45
    ]
    assert len(largos_teoricos) > 0
    assert all(b.tipo in ("tema_nuevo", "simulacro") for b in largos_teoricos)
    assert largos_teoricos[0].materia_id == mat_shared.materia_id


# ---------------------------------------------------------------------------
# 2. Pruebas E2E y RLS contra PostgreSQL 16 real
# ---------------------------------------------------------------------------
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
def plan_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para pruebas de plan en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-plan-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_plan",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_plan"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def migrated_plan_db(plan_postgres_dsn: str) -> str:
    for path in MIGRATIONS:
        assert path.exists(), f"Falta migración SQL en {path}"

    with psycopg.connect(plan_postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        for path in MIGRATIONS:
            cur.execute(path.read_text(encoding="utf-8"))
        # Verificar idempotencia de 0007
        cur.execute(MIGRATIONS[-1].read_text(encoding="utf-8"))
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true), (%s, true)
            ON CONFLICT DO NOTHING
            """,
            (EMAIL_MAFER, EMAIL_OTRO),
        )
    return plan_postgres_dsn


@pytest.fixture(scope="module")
def plan_client(migrated_plan_db: str) -> Generator[TestClient, None, None]:
    repo = PostgresAspiranteRepository(migrated_plan_db)
    app = create_app(
        settings=Settings(database_url=migrated_plan_db, supabase_jwt_secret=JWT_SECRET),
        repository=repo,
    )
    try:
        yield TestClient(app)
    finally:
        repo.close()


def test_e2e_entrevista_auto_generates_plan_and_calendario(
    plan_client: TestClient, migrated_plan_db: str
) -> None:
    asp_a = str(uuid4())
    asp_b = str(uuid4())
    headers_a = {"Authorization": f"Bearer {_make_token(asp_a, EMAIL_MAFER)}"}
    headers_b = {"Authorization": f"Bearer {_make_token(asp_b, EMAIL_OTRO)}"}

    # Antes de entrevista -> GET /api/v1/plan devuelve 404
    assert plan_client.get("/api/v1/plan", headers=headers_a).status_code == 404

    # Concluir PUT /api/v1/entrevista genera automáticamente el plan y calendario inicial
    entrevista_payload = {
        "cuota_practica_semanal_min": 120,
        "promedio_bachillerato": 9.1,
        "contexto_abierto": "Piloto Mafer",
        "objetivos": [
            {
                "carrera_id": CARRERA_UNAM_AV,
                "prioridad": "principal",
                "estado": "activo",
                "fecha_examen_estimada": "2027-06-05",
            },
            {
                "carrera_id": CARRERA_UAM_DI,
                "prioridad": "principal",
                "estado": "activo",
                "fecha_examen_estimada": "2027-06-20",
            },
            {
                "carrera_id": CARRERA_INBAL_AV,
                "prioridad": "secundario",
                "estado": "activo",
                "fecha_examen_estimada": "2027-07-10",
            },
        ],
        "disponibilidad": [
            {"dia_semana": 0, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 2, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 4, "tipo_ranura": "larga", "duracion_minutos": 60, "cantidad_ranuras": 2},
            {"dia_semana": 5, "tipo_ranura": "larga", "duracion_minutos": 90, "cantidad_ranuras": 1},
        ],
        "autopercepcion": [
            {"materia_id": MATERIA_MATEMATICAS, "nivel": "en_cero"},
            {"materia_id": MATERIA_FISICA, "nivel": "regular"},
            {"materia_id": MATERIA_FILOSOFIA, "nivel": "fuerte"},
        ],
    }
    put_resp = plan_client.put("/api/v1/entrevista", headers=headers_a, json=entrevista_payload)
    assert put_resp.status_code == 200

    plan_resp = plan_client.get("/api/v1/plan", headers=headers_a)
    assert plan_resp.status_code == 200
    body = plan_resp.json()
    assert body["plan"]["estado"] == "preliminar"
    assert len(body["plan"]["fases"]) >= 3
    assert body["plan"]["reparto_objetivos"]["porcentaje_principal"] == 75
    assert body["plan"]["reparto_objetivos"]["porcentaje_secundario"] == 25
    assert len(body["calendario"]["bloques"]) >= 4
    practicos = [b for b in body["calendario"]["bloques"] if b["tipo"] == "componente_practico"]
    assert practicos and all(b["protegido"] for b in practicos)
    for b in practicos:
        assert b["componente_practico_id"] is not None
        assert b.get("componente_practico_descripcion")
        guia = b.get("guia_practica")
        assert guia is not None
        assert guia["entregable"]
        assert len(guia["acciones_bloque"]) >= 2
        assert len(guia["criterios_basicos"]) >= 2

    teoricos = [b for b in body["calendario"]["bloques"] if b["tipo"] != "componente_practico"]
    assert teoricos
    for b in teoricos:
        assert b.get("componente_practico_descripcion") is None
        assert b.get("guia_practica") is None

    # Resolución dinámica en vivo sin regenerar el Plan de estudio:
    # si cambia componentes_practicos en catálogo, GET /api/v1/plan y mover_bloque lo reflejan al instante.
    target_bloque = practicos[0]
    target_cp_id = target_bloque["componente_practico_id"]
    with psycopg.connect(migrated_plan_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT descripcion, guia_practica FROM public.componentes_practicos WHERE id = %s",
            (target_cp_id,),
        )
        orig_desc, orig_guia = cur.fetchone()
        cur.execute(
            """
            UPDATE public.componentes_practicos
            SET descripcion = 'Descripción actualizada en vivo.',
                guia_practica = NULL
            WHERE id = %s
            """,
            (target_cp_id,),
        )
    try:
        live_resp = plan_client.get("/api/v1/plan", headers=headers_a)
        assert live_resp.status_code == 200
        live_bloque = next(
            b for b in live_resp.json()["calendario"]["bloques"] if b["id"] == target_bloque["id"]
        )
        assert live_bloque["componente_practico_descripcion"] == "Descripción actualizada en vivo."
        assert live_bloque["guia_practica"] is None

        # Mover bloque también resuelve descripción/guía dinámicamente
        move_resp = plan_client.post(
            f"/api/v1/calendario/bloques/{target_bloque['id']}/mover",
            headers=headers_a,
            json={
                "fecha_destino": target_bloque["fecha"],
                "dia_semana_destino": target_bloque["dia_semana"],
            },
        )
        assert move_resp.status_code == 200
        moved_bloque = next(
            b for b in move_resp.json()["bloques"] if b["id"] == target_bloque["id"]
        )
        assert moved_bloque["componente_practico_descripcion"] == "Descripción actualizada en vivo."
        assert moved_bloque["guia_practica"] is None
    finally:
        with psycopg.connect(migrated_plan_db, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE public.componentes_practicos
                SET descripcion = %s, guia_practica = %s
                WHERE id = %s
                """,
                (orig_desc, psycopg.types.json.Jsonb(orig_guia) if orig_guia is not None else None, target_cp_id),
            )

    # POST /api/v1/plan/regenerar regenera limpiamente
    regen_resp = plan_client.post("/api/v1/plan/regenerar", headers=headers_a)
    assert regen_resp.status_code == 200
    assert regen_resp.json()["plan"]["estado"] == "preliminar"

    # Crear plan para Aspirante B y verificar aislamiento RLS en las 3 tablas nuevas
    plan_client.put("/api/v1/entrevista", headers=headers_b, json=entrevista_payload)

    with psycopg.connect(migrated_plan_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relname IN ('planes_estudio', 'calendarios_semanales', 'bloques_estudio')
            ORDER BY relname
            """
        )
        assert cur.fetchall() == [
            ("bloques_estudio", True, True),
            ("calendarios_semanales", True, True),
            ("planes_estudio", True, True),
        ]

    with psycopg.connect(migrated_plan_db) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=asp_a, email=EMAIL_MAFER)
            for table in ("planes_estudio", "calendarios_semanales", "bloques_estudio"):
                cur.execute(f"SELECT DISTINCT aspirante_id::text FROM public.{table}")
                ids = [row[0] for row in cur.fetchall()]
                assert ids == [asp_a], f"Fuga RLS en {table}: {ids}"
        conn.commit()
