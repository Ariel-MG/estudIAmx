from __future__ import annotations

import itertools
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
from estudiamx_api.patrones import (
    EntradaErrorSnapshot,
    detectar_patrones_desde_entradas,
    evaluar_resolucion_patron,
)
from estudiamx_api.planner import (
    DisponibilidadSlot,
    MateriaPlanInput,
    ObjetivoPlanInput,
    TemaPlanInput,
    generar_plan_y_calendario,
)
from estudiamx_api.repository import PostgresAspiranteRepository

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
BASE_MIGRATIONS = [
    MIGRATIONS_DIR / "0001_initial_aspirantes_whitelist_rls.sql",
    MIGRATIONS_DIR / "0002_catalogo_academico_taxonomia.sql",
    MIGRATIONS_DIR / "0003_seed_catalogo_oficial_mvp.sql",
    MIGRATIONS_DIR / "0004_entrevista_objetivos_admision.sql",
    MIGRATIONS_DIR / "0005_banco_contenido_reactivos_fichas.sql",
    MIGRATIONS_DIR / "0006_seed_contenido_ola_1.sql",
    MIGRATIONS_DIR / "0007_plan_estudio_calendario.sql",
    MIGRATIONS_DIR / "0008_sesiones_diagnostico_puntos_control.sql",
    MIGRATIONS_DIR / "0009_practica_intentos_cuarentena.sql",
    MIGRATIONS_DIR / "0010_cuaderno_errores.sql",
    MIGRATIONS_DIR / "0012_simulacros_patrones_reajuste.sql",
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

JWT_SECRET = "wave8-simulacros-jwt-secret-min-32-chars"
EMAIL_A = "mafer.wave8@ejemplo.mx"
EMAIL_B = "otro.wave8@ejemplo.mx"

EXAMEN_UAM_CAD = "30000000-0000-4000-8000-000000000008"
CARRERA_UAM_DI = "40000000-0000-4000-8000-000000000012"
MATERIA_MATEMATICAS = "70000000-0000-4000-8000-000000000001"
TEMA_ALGEBRA = "80000000-0000-4000-8000-000000000001"


# ---------------------------------------------------------------------------
# 1. Pruebas unitarias determinísticas de Patrones, Candado y Rotación
# ---------------------------------------------------------------------------
def test_patrones_detection_interventions_and_resolution() -> None:
    mat_id = uuid4()
    t1, t2 = uuid4(), uuid4()

    entradas = [
        EntradaErrorSnapshot(tema_id=t1, materia_id=mat_id, razon="no_sabia_concepto"),
        EntradaErrorSnapshot(tema_id=t1, materia_id=mat_id, razon="no_sabia_concepto"),
        EntradaErrorSnapshot(tema_id=t1, materia_id=mat_id, razon="no_sabia_concepto"),
        EntradaErrorSnapshot(tema_id=t2, materia_id=mat_id, razon="no_sabia_concepto"),
    ]
    detectados = detectar_patrones_desde_entradas(entradas)
    alcances = {p.alcance for p in detectados}
    assert alcances == {"tema_razon", "materia_razon"}
    assert all(p.intervencion_tipo == "ficha_y_prerrequisito" for p in detectados)

    # Resolución automática con >=80% sin atascos
    cnt, resolved = evaluar_resolucion_patron(
        practicas_previas=0, precision_practica=0.85, tuvo_atasco=False
    )
    assert cnt == 1 and resolved is True

    # Con atasco reinicia el conteo y no resuelve
    cnt_bad, resolved_bad = evaluar_resolucion_patron(
        practicas_previas=1, precision_practica=0.90, tuvo_atasco=True
    )
    assert cnt_bad == 0 and resolved_bad is False


def test_planner_prerequisite_lock_and_spaced_rotation() -> None:
    hoy = date(2027, 2, 1)  # Lunes
    t_base_id, t_avanzado_id, t_indep_id = uuid4(), uuid4(), uuid4()
    mat_math = MateriaPlanInput(
        materia_id=uuid4(),
        nombre="Matemáticas",
        temas=[
            TemaPlanInput(tema_id=t_base_id, nombre="Álgebra", orden=1),
            TemaPlanInput(tema_id=t_avanzado_id, nombre="Cálculo", orden=2),
        ],
    )
    mat_arte = MateriaPlanInput(
        materia_id=uuid4(),
        nombre="Historia del Arte",
        temas=[TemaPlanInput(tema_id=t_indep_id, nombre="Arte moderno", orden=1)],
    )
    obj = ObjetivoPlanInput(
        objetivo_id=uuid4(),
        carrera_id=uuid4(),
        carrera_nombre="Diseño Industrial",
        institucion_nombre="UAM",
        prioridad="principal",
        fecha_examen=date(2027, 6, 15),
        materias=[mat_math, mat_arte],
        componentes_practicos=[],
    )
    slots = [
        DisponibilidadSlot(dia_semana=d, tipo_ranura="corta", duracion_minutos=25, cantidad_ranuras=1)
        for d in range(5)
    ]

    plan = generar_plan_y_calendario(
        hoy=hoy,
        objetivos=[obj],
        disponibilidad=slots,
        cuota_practica_semanal_min=0,
        autopercepcion={},
        dominio_temas={t_base_id: 0.25, t_indep_id: 0.60},
        prerrequisitos_por_tema={t_avanzado_id: [t_base_id]},
        temas_estancados={t_base_id},
    )

    # Candado de prerrequisitos: Cálculo (dependiente de Álgebra <0.50) retenido; Historia del Arte NO bloqueada
    scheduled_temas = [b.tema_id for b in plan.bloques]
    assert t_avanzado_id not in scheduled_temas
    assert t_indep_id in scheduled_temas

    # Rotación espaciada: t_base_id nunca aparece en días consecutivos
    base_days = sorted(b.dia_semana for b in plan.bloques if b.tema_id == t_base_id)
    for d1, d2 in itertools.pairwise(base_days):
        assert d2 - d1 >= 2


# ---------------------------------------------------------------------------
# 2. Pruebas E2E y RLS contra PostgreSQL 16 (migraciones 0001..0012)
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
def wave8_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para pruebas Ola 8 en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-wave8-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_wave8",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_wave8"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def migrated_wave8_db(wave8_postgres_dsn: str) -> str:
    migrations = list(BASE_MIGRATIONS)
    seed_0011 = MIGRATIONS_DIR / "0011_seed_simulacros_ola_1.sql"
    if seed_0011.exists():
        migrations.insert(-1, seed_0011)

    with psycopg.connect(wave8_postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        for path in migrations:
            cur.execute(path.read_text(encoding="utf-8"))
        # Verificar idempotencia de 0012
        cur.execute(BASE_MIGRATIONS[-1].read_text(encoding="utf-8"))
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true), (%s, true)
            ON CONFLICT DO NOTHING
            """,
            (EMAIL_A, EMAIL_B),
        )
    return wave8_postgres_dsn


@pytest.fixture(scope="module")
def wave8_client(migrated_wave8_db: str) -> Generator[TestClient, None, None]:
    repo = PostgresAspiranteRepository(migrated_wave8_db)
    app = create_app(
        settings=Settings(database_url=migrated_wave8_db, supabase_jwt_secret=JWT_SECRET),
        repository=repo,
    )
    try:
        yield TestClient(app)
    finally:
        repo.close()


def test_e2e_simulacro_uam_patrones_reajustes_y_rls(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    asp_a = str(uuid4())
    asp_b = str(uuid4())
    headers_a = {"Authorization": f"Bearer {_make_token(asp_a, EMAIL_A)}"}
    headers_b = {"Authorization": f"Bearer {_make_token(asp_b, EMAIL_B)}"}

    # Completar entrevista con UAM CAD y promedio 9.0 (para validar ponderación 70/30)
    ent_payload = {
        "cuota_practica_semanal_min": 0,
        "promedio_bachillerato": 9.0,
        "objetivos": [
            {
                "carrera_id": CARRERA_UAM_DI,
                "prioridad": "principal",
                "estado": "activo",
                "fecha_examen_estimada": (date.today() + timedelta(weeks=18)).isoformat(),
            }
        ],
        "disponibilidad": [
            {"dia_semana": 0, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 2, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 4, "tipo_ranura": "larga", "duracion_minutos": 60, "cantidad_ranuras": 1},
        ],
        "autopercepcion": [{"materia_id": MATERIA_MATEMATICAS, "nivel": "regular"}],
    }
    assert wave8_client.put("/api/v1/entrevista", headers=headers_a, json=ent_payload).status_code == 200
    assert wave8_client.put("/api/v1/entrevista", headers=headers_b, json=ent_payload).status_code == 200

    # 1. Iniciar Simulacro UAM CAD (5 incisos, 120 min, frescura)
    sim_init = wave8_client.post(
        "/api/v1/simulacros/iniciar",
        headers=headers_a,
        json={"examen_id": EXAMEN_UAM_CAD},
    )
    assert sim_init.status_code == 200
    sim = sim_init.json()
    sim_id = sim["simulacro_id"]
    assert sim["num_incisos"] == 5
    assert sim["duracion_oficial_min"] == 120
    assert sim["frescura_resumen"]["nunca_vistos"] == sim["total_reactivos"]

    # 2. Guardar progreso + bandera + pausa de emergencia
    r_first = sim["reactivos"][0]["id"]
    prog = wave8_client.patch(
        f"/api/v1/simulacros/{sim_id}/progreso",
        headers=headers_a,
        json={
            "respuestas": {r_first: "A"},
            "banderas_revision": [r_first],
            "pausa_emergencia": {"motivo": "Corte breve de luz"},
        },
    )
    assert prog.status_code == 200
    assert len(prog.json()["pausas_emergencia"]) == 1

    # 3. Finalizar con corte automático y ponderación 70/30 UAM + envío al Cuaderno de errores
    fin = wave8_client.post(
        f"/api/v1/simulacros/{sim_id}/finalizar",
        headers=headers_a,
        json={"respuestas": {r_first: "A"}, "corte_por_tiempo": True},
    )
    assert fin.status_code == 200
    fin_body = fin.json()
    assert fin_body["estado"] == "corte_automatico"
    assert fin_body["detalle_ponderacion"]["tipo"] == "ponderado_bachillerato"
    assert fin_body["detalle_ponderacion"]["promedio_bachillerato"] == pytest.approx(9.0)
    assert fin_body["puntaje_ponderado"] is not None
    assert fin_body["errores_enviados_cuaderno"] >= 1
    assert len(wave8_client.get("/api/v1/simulacros", headers=headers_a).json()) == 1

    # 4. Ticket 13: Patrones de fallo (sembrar 3 errores en mismo tema+razón), detección y cierre automático
    with psycopg.connect(migrated_wave8_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id, respuesta_correcta FROM public.reactivos WHERE tema_id = %s AND estado = 'publicado' LIMIT 3",
            (TEMA_ALGEBRA,),
        )
        alg_reactivos = cur.fetchall()
        assert len(alg_reactivos) >= 3
        for rid, _ in alg_reactivos:
            cur.execute(
                """
                INSERT INTO public.entradas_error (
                    aspirante_id, reactivo_id, tema_id, materia_id, origen, estado, razon, ultimo_fallo_at
                )
                VALUES (%s, %s, %s, %s, 'practica', 'pendiente', 'error_procedimiento', now())
                ON CONFLICT (aspirante_id, reactivo_id) DO UPDATE SET
                    razon = 'error_procedimiento',
                    ultimo_fallo_at = now()
                """,
                (asp_a, rid, TEMA_ALGEBRA, MATERIA_MATEMATICAS),
            )

    pat_before = wave8_client.get("/api/v1/patrones", headers=headers_a).json()
    assert len(pat_before["patrones_activos"]) >= 1
    alg_pat = next(p for p in pat_before["patrones_activos"] if p["tema_id"] == TEMA_ALGEBRA)
    assert alg_pat["intervencion_tipo"] == "paso_a_paso"

    # Completar práctica limpia (100% sin atascos) en TEMA_ALGEBRA -> patrón se resuelve automáticamente
    prac_init = wave8_client.post(
        "/api/v1/practica/iniciar",
        headers=headers_a,
        json={"tema_id": TEMA_ALGEBRA, "limite": 2},
    ).json()
    prac_id = prac_init["practica_sesion_id"]
    with psycopg.connect(migrated_wave8_db) as conn, conn.cursor() as cur:
        for r in prac_init["reactivos"]:
            cur.execute("SELECT respuesta_correcta FROM public.reactivos WHERE id = %s", (r["id"],))
            ok_key = cur.fetchone()[0]
            wave8_client.post(
                f"/api/v1/practica/{prac_id}/intentos",
                headers=headers_a,
                json={
                    "client_intento_id": str(uuid4()),
                    "reactivo_id": r["id"],
                    "opcion_elegida": ok_key,
                    "tiempo_activo_seg": 25,
                },
            )
    wave8_client.post(
        f"/api/v1/practica/{prac_id}/cerrar",
        headers=headers_a,
        json={"completada": True},
    )

    pat_after = wave8_client.get("/api/v1/patrones", headers=headers_a).json()
    assert any(p["id"] == alg_pat["id"] for p in pat_after["patrones_resueltos"])

    # 5. Reajuste en dos velocidades: micro-ajuste semanal + revisión estructural confirmada
    micro = wave8_client.post("/api/v1/plan/micro-ajuste-semanal", headers=headers_a)
    assert micro.status_code == 200
    assert micro.json()["reajuste"]["estado"] == "aplicado"

    rev = wave8_client.post("/api/v1/plan/revision-estructural", headers=headers_a)
    assert rev.status_code == 200
    rev_id = rev.json()["id"]
    assert rev.json()["estado"] == "pendiente_confirmacion"

    conf = wave8_client.post(
        f"/api/v1/plan/revision-estructural/{rev_id}/confirmar",
        headers=headers_a,
        json={"confirmar": True},
    )
    assert conf.status_code == 200
    assert conf.json()["reajuste"]["estado"] == "confirmado"

    # 6. Verificar ENABLE + FORCE RLS y aislamiento Aspirante A vs B en las 3 tablas nuevas
    with psycopg.connect(migrated_wave8_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relname IN ('simulacros', 'patrones_fallo', 'reajustes_plan')
            ORDER BY relname
            """
        )
        assert cur.fetchall() == [
            ("patrones_fallo", True, True),
            ("reajustes_plan", True, True),
            ("simulacros", True, True),
        ]

    with psycopg.connect(migrated_wave8_db) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=asp_b, email=EMAIL_B)
            for table in ("simulacros", "patrones_fallo", "reajustes_plan"):
                cur.execute(f"SELECT DISTINCT aspirante_id::text FROM public.{table}")
                ids = [row[0] for row in cur.fetchall()]
                assert asp_a not in ids, f"Fuga RLS en {table}: {ids}"
        conn.commit()
