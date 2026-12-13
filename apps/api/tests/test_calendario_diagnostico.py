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
from estudiamx_api.diagnostico import calcular_dominio_tema, evaluar_brecha_objetivo
from estudiamx_api.main import create_app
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
MIGRATIONS = [
    MIGRATIONS_DIR / "0001_initial_aspirantes_whitelist_rls.sql",
    MIGRATIONS_DIR / "0002_catalogo_academico_taxonomia.sql",
    MIGRATIONS_DIR / "0003_seed_catalogo_oficial_mvp.sql",
    MIGRATIONS_DIR / "0004_entrevista_objetivos_admision.sql",
    MIGRATIONS_DIR / "0005_banco_contenido_reactivos_fichas.sql",
    MIGRATIONS_DIR / "0006_seed_contenido_ola_1.sql",
    MIGRATIONS_DIR / "0007_plan_estudio_calendario.sql",
    MIGRATIONS_DIR / "0008_sesiones_diagnostico_puntos_control.sql",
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

JWT_SECRET = "wave5-e2e-jwt-secret-with-at-least-32-bytes"
EMAIL_A = "mafer.wave5@ejemplo.mx"
EMAIL_B = "otro.wave5@ejemplo.mx"

CARRERA_UNAM_AV = "40000000-0000-4000-8000-000000000001"
CARRERA_UAM_DI = "40000000-0000-4000-8000-000000000012"
CARRERA_INBAL_AV = "40000000-0000-4000-8000-000000000016"
MATERIA_MATEMATICAS = "70000000-0000-4000-8000-000000000001"
MATERIA_FISICA = "70000000-0000-4000-8000-000000000003"
TEMA_ALGEBRA = "80000000-0000-4000-8000-000000000001"


# ---------------------------------------------------------------------------
# 1. Pruebas unitarias de sesgo de cercanía, arranque ligero y brecha crítica
# ---------------------------------------------------------------------------
def test_planner_proximity_bias_boosts_exam_within_28_days() -> None:
    hoy = date(2027, 5, 20)
    mat_lejana = MateriaPlanInput(
        materia_id=uuid4(),
        nombre="Historia del Arte",
        temas=[TemaPlanInput(tema_id=uuid4(), nombre="Arte moderno", orden=1)],
    )
    mat_cercana = MateriaPlanInput(
        materia_id=uuid4(),
        nombre="Filosofía",
        temas=[TemaPlanInput(tema_id=uuid4(), nombre="Lógica", orden=1)],
    )
    obj_lejano = ObjetivoPlanInput(
        objetivo_id=uuid4(),
        carrera_id=uuid4(),
        carrera_nombre="Diseño Industrial",
        institucion_nombre="UAM",
        prioridad="principal",
        fecha_examen=date(2027, 7, 25),  # >28 días
        materias=[mat_lejana],
        componentes_practicos=[],
    )
    obj_cercano = ObjetivoPlanInput(
        objetivo_id=uuid4(),
        carrera_id=uuid4(),
        carrera_nombre="Artes Visuales",
        institucion_nombre="UNAM",
        prioridad="secundario",
        fecha_examen=date(2027, 6, 5),  # 16 días -> sesgo de cercanía activo
        materias=[mat_cercana],
        componentes_practicos=[],
    )
    slots = [
        DisponibilidadSlot(dia_semana=0, tipo_ranura="larga", duracion_minutos=60, cantidad_ranuras=1),
        DisponibilidadSlot(dia_semana=1, tipo_ranura="corta", duracion_minutos=25, cantidad_ranuras=1),
    ]

    plan = generar_plan_y_calendario(
        hoy=hoy,
        objetivos=[obj_lejano, obj_cercano],
        disponibilidad=slots,
        cuota_practica_semanal_min=0,
        autopercepcion={mat_lejana.materia_id: "regular", mat_cercana.materia_id: "regular"},
    )
    # El primer bloque teórico debe priorizar la materia del examen próximo (<=28 días)
    assert plan.bloques[0].materia_id == mat_cercana.materia_id


def test_planner_light_restart_caps_first_three_days() -> None:
    hoy = date(2027, 3, 1)  # Lunes
    mat = MateriaPlanInput(
        materia_id=uuid4(),
        nombre="Matemáticas",
        temas=[
            TemaPlanInput(tema_id=uuid4(), nombre="Álgebra", orden=1),
            TemaPlanInput(tema_id=uuid4(), nombre="Funciones", orden=2),
        ],
    )
    obj = ObjetivoPlanInput(
        objetivo_id=uuid4(),
        carrera_id=uuid4(),
        carrera_nombre="Artes Visuales",
        institucion_nombre="UNAM",
        prioridad="principal",
        fecha_examen=date(2027, 6, 15),
        materias=[mat],
        componentes_practicos=[],
    )
    # 3 ranuras por día en lunes, martes y miércoles
    slots = [
        DisponibilidadSlot(dia_semana=d, tipo_ranura="corta", duracion_minutos=25, cantidad_ranuras=2)
        for d in range(3)
    ] + [
        DisponibilidadSlot(dia_semana=d, tipo_ranura="larga", duracion_minutos=60, cantidad_ranuras=1)
        for d in range(3)
    ]

    plan = generar_plan_y_calendario(
        hoy=hoy,
        objetivos=[obj],
        disponibilidad=slots,
        cuota_practica_semanal_min=0,
        autopercepcion={},
        arranque_ligero=True,
    )
    for d in range(3):
        day_blocks = [b for b in plan.bloques if b.dia_semana == d and not b.protegido]
        assert len(day_blocks) <= 1


def test_diagnostico_brecha_critica_evaluation() -> None:
    assert calcular_dominio_tema(3, 10) == pytest.approx(0.3)

    critica = evaluar_brecha_objetivo(
        carrera_nombre="Ingeniería Bioquímica",
        institucion_nombre="IPN",
        dominio_promedio=0.25,
        semanas_restantes=16,
        es_principal=True,
        hoy=date(2027, 2, 1),
    )
    assert critica.brecha_critica is True
    assert critica.punto_control_sugerido_fecha == date(2027, 3, 8)  # 5 semanas

    solida = evaluar_brecha_objetivo(
        carrera_nombre="Artes Visuales",
        institucion_nombre="UNAM",
        dominio_promedio=0.78,
        semanas_restantes=20,
        es_principal=True,
        hoy=date(2027, 2, 1),
    )
    assert solida.brecha_critica is False
    assert solida.punto_control_sugerido_fecha is None


# ---------------------------------------------------------------------------
# 2. Pruebas E2E y RLS contra PostgreSQL 16 (migraciones 0001..0008)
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
def wave5_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para pruebas Ola 5 en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-wave5-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_wave5",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_wave5"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def migrated_wave5_db(wave5_postgres_dsn: str) -> str:
    for path in MIGRATIONS:
        assert path.exists(), f"Falta migración SQL en {path}"

    with psycopg.connect(wave5_postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        for path in MIGRATIONS:
            cur.execute(path.read_text(encoding="utf-8"))
        # Idempotencia de 0008
        cur.execute(MIGRATIONS[-1].read_text(encoding="utf-8"))
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true), (%s, true)
            ON CONFLICT DO NOTHING
            """,
            (EMAIL_A, EMAIL_B),
        )
    return wave5_postgres_dsn


@pytest.fixture(scope="module")
def wave5_client(migrated_wave5_db: str) -> Generator[TestClient, None, None]:
    repo = PostgresAspiranteRepository(migrated_wave5_db)
    app = create_app(
        settings=Settings(database_url=migrated_wave5_db, supabase_jwt_secret=JWT_SECRET),
        repository=repo,
    )
    try:
        yield TestClient(app)
    finally:
        repo.close()


def test_e2e_ticket06_and_ticket08_and_rls(
    wave5_client: TestClient, migrated_wave5_db: str
) -> None:
    asp_a = str(uuid4())
    asp_b = str(uuid4())
    headers_a = {"Authorization": f"Bearer {_make_token(asp_a, EMAIL_A)}"}
    headers_b = {"Authorization": f"Bearer {_make_token(asp_b, EMAIL_B)}"}

    entrevista_payload = {
        "cuota_practica_semanal_min": 90,
        "promedio_bachillerato": 9.0,
        "contexto_abierto": "Piloto Ola 5",
        "objetivos": [
            {
                "carrera_id": CARRERA_UNAM_AV,
                "prioridad": "principal",
                "estado": "activo",
                "fecha_examen_estimada": (date.today() + timedelta(weeks=18)).isoformat(),
            },
            {
                "carrera_id": CARRERA_INBAL_AV,
                "prioridad": "secundario",
                "estado": "activo",
                "fecha_examen_estimada": (date.today() + timedelta(weeks=22)).isoformat(),
            },
        ],
        "disponibilidad": [
            {"dia_semana": 0, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 1, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 4, "tipo_ranura": "larga", "duracion_minutos": 60, "cantidad_ranuras": 1},
            {"dia_semana": 5, "tipo_ranura": "larga", "duracion_minutos": 90, "cantidad_ranuras": 1},
        ],
        "autopercepcion": [
            {"materia_id": MATERIA_MATEMATICAS, "nivel": "en_cero"},
            {"materia_id": MATERIA_FISICA, "nivel": "regular"},
        ],
    }
    assert wave5_client.put("/api/v1/entrevista", headers=headers_a, json=entrevista_payload).status_code == 200
    assert wave5_client.put("/api/v1/entrevista", headers=headers_b, json=entrevista_payload).status_code == 200

    plan_data = wave5_client.get("/api/v1/plan", headers=headers_a).json()
    bloques = plan_data["calendario"]["bloques"]
    semana_inicio = date.fromisoformat(plan_data["calendario"]["semana_inicio"])

    # 1. Mover bloque dentro de la semana
    bloque_teorico = next(b for b in bloques if not b["protegido"])
    nueva_fecha = semana_inicio + timedelta(days=3)
    move_resp = wave5_client.post(
        f"/api/v1/calendario/bloques/{bloque_teorico['id']}/mover",
        headers=headers_a,
        json={"fecha_destino": nueva_fecha.isoformat(), "dia_semana_destino": 3},
    )
    assert move_resp.status_code == 200
    moved = next(b for b in move_resp.json()["bloques"] if b["id"] == bloque_teorico["id"])
    assert moved["dia_semana"] == 3

    # 2. Completar Componente práctico manualmente (sin evaluación automática)
    bloque_practico = next(b for b in bloques if b["protegido"])
    comp_resp = wave5_client.post(
        f"/api/v1/calendario/bloques/{bloque_practico['id']}/completar",
        headers=headers_a,
        json={"duracion_real_minutos": 85, "notas": "Bocetos de figura humana terminados"},
    )
    assert comp_resp.status_code == 200
    assert comp_resp.json()["bloque"]["estado"] == "completado"
    assert comp_resp.json()["sesion"]["tipo"] == "componente_practico"

    # 3. Sesión de estudio libre: sugiere bloque coincidente y luego lo marca completado
    tema_bloque = next(b for b in bloques if b["tema_id"] is not None and b["estado"] == "planeado")
    libre_resp = wave5_client.post(
        "/api/v1/sesiones/libres",
        headers=headers_a,
        json={"tema_id": tema_bloque["tema_id"], "duracion_real_minutos": 25},
    )
    assert libre_resp.status_code == 200
    assert libre_resp.json()["bloque_coincidente_sugerido"]["id"] == tema_bloque["id"]

    libre_mark = wave5_client.post(
        "/api/v1/sesiones/libres",
        headers=headers_a,
        json={
            "tema_id": tema_bloque["tema_id"],
            "duracion_real_minutos": 25,
            "marcar_bloque_id": tema_bloque["id"],
        },
    )
    assert libre_mark.status_code == 200
    assert libre_mark.json()["bloque_marcado"]["estado"] == "completado"

    # 4. Anti-deuda + detección de pausa larga (>=7 días) + recálculo con arranque ligero
    future_ref = (date.today() + timedelta(days=10)).isoformat()
    anti_resp = wave5_client.post(
        "/api/v1/calendario/aplicar-anti-deuda",
        headers=headers_a,
        json={"fecha_referencia": future_ref},
    )
    assert anti_resp.status_code == 200
    assert anti_resp.json()["bloques_omitidos"] >= 1
    assert anti_resp.json()["pausa_larga_detectada"] is True

    pausa_resp = wave5_client.post(
        "/api/v1/calendario/recalcular-tras-pausa",
        headers=headers_a,
        json={"fecha_referencia": future_ref},
    )
    assert pausa_resp.status_code == 200
    assert pausa_resp.json()["arranque_ligero"] is True

    # 5. Ticket 08: Diagnóstico fraccionado, calibración de dominio_temas y Punto de control
    resumen_resp = wave5_client.get("/api/v1/diagnostico/resumen", headers=headers_a)
    assert resumen_resp.status_code == 200
    mat_ids = [m["materia_id"] for m in resumen_resp.json()["materias"]]
    assert MATERIA_MATEMATICAS in mat_ids

    init_resp = wave5_client.post(
        f"/api/v1/diagnostico/materias/{MATERIA_MATEMATICAS}/iniciar",
        headers=headers_a,
    )
    assert init_resp.status_code == 200
    diag_bloque = init_resp.json()
    assert len(diag_bloque["reactivos"]) >= 4
    # Nunca expone respuesta_correcta ni explicacion_md durante el diagnóstico
    for r in diag_bloque["reactivos"]:
        assert "respuesta_correcta" not in r
        for opt in r["opciones"]:
            assert "explicacion_md" not in opt

    respuestas = [
        {
            "reactivo_id": r["id"],
            "opcion_elegida": None if idx == 0 else "A",
            "saltado": idx == 0,
            "tiempo_seg": 35,
        }
        for idx, r in enumerate(diag_bloque["reactivos"])
    ]
    comp_diag = wave5_client.post(
        f"/api/v1/diagnostico/bloques/{diag_bloque['diagnostico_bloque_id']}/completar",
        headers=headers_a,
        json={"respuestas": respuestas},
    )
    assert comp_diag.status_code == 200
    diag_result = comp_diag.json()
    assert diag_result["saltados"] == 1
    assert diag_result["total"] == len(respuestas)
    assert len(diag_result["resumen_temas"]) >= 1

    # Crear y resolver Punto de control voluntario (bajar a Secundario)
    entrevista_a = wave5_client.get("/api/v1/entrevista", headers=headers_a).json()
    unam_obj_id = next(o["id"] for o in entrevista_a["objetivos"] if o["carrera_id"] == CARRERA_UNAM_AV)
    inbal_obj_id = next(o["id"] for o in entrevista_a["objetivos"] if o["carrera_id"] == CARRERA_INBAL_AV)

    pc_resp = wave5_client.post(
        "/api/v1/puntos-control",
        headers=headers_a,
        json={
            "objetivo_id": unam_obj_id,
            "fecha_programada": (date.today() + timedelta(weeks=5)).isoformat(),
        },
    )
    assert pc_resp.status_code == 200
    pc_id = pc_resp.json()["id"]

    res_pc = wave5_client.post(
        f"/api/v1/puntos-control/{pc_id}/resolver",
        headers=headers_a,
        json={"decision": "bajar_a_secundario"},
    )
    assert res_pc.status_code == 200
    assert res_pc.json()["punto_control"]["estado"] == "resuelto"
    assert res_pc.json()["punto_control"]["decision"] == "bajar_a_secundario"

    # 6. Presentar objetivo -> reasigna 100% presupuesto a objetivos restantes
    pres_resp = wave5_client.post(
        f"/api/v1/objetivos/{inbal_obj_id}/presentar",
        headers=headers_a,
    )
    assert pres_resp.status_code == 200
    inbal_after = next(o for o in pres_resp.json()["objetivos"] if o["id"] == inbal_obj_id)
    assert inbal_after["estado"] == "presentado"
    assert pres_resp.json()["plan"]["reparto_objetivos"]["porcentaje_principal"] == 100
    assert pres_resp.json()["plan"]["reparto_objetivos"]["porcentaje_secundario"] == 0

    # 7. Verificar ENABLE + FORCE RLS y aislamiento Aspirante A vs B en las 5 tablas nuevas
    with psycopg.connect(migrated_wave5_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relname IN (
                  'sesiones_estudio',
                  'dominio_temas',
                  'diagnostico_bloques',
                  'diagnostico_intentos',
                  'puntos_control'
              )
            ORDER BY relname
            """
        )
        assert cur.fetchall() == [
            ("diagnostico_bloques", True, True),
            ("diagnostico_intentos", True, True),
            ("dominio_temas", True, True),
            ("puntos_control", True, True),
            ("sesiones_estudio", True, True),
        ]

    # Aspirante B no puede ver ninguna fila de Aspirante A en ninguna de las 5 tablas
    with psycopg.connect(migrated_wave5_db) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=asp_b, email=EMAIL_B)
            for table in (
                "sesiones_estudio",
                "dominio_temas",
                "diagnostico_bloques",
                "diagnostico_intentos",
                "puntos_control",
            ):
                cur.execute(f"SELECT DISTINCT aspirante_id::text FROM public.{table}")
                ids = [row[0] for row in cur.fetchall()]
                assert asp_a not in ids, f"Fuga RLS en {table}: {ids}"
        conn.commit()
