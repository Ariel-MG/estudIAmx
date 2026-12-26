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
    resumir_micro_ajuste,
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
    MIGRATIONS_DIR / "0013_maia_uso_llm.sql",
    MIGRATIONS_DIR / "0014_material_personal_privado.sql",
    MIGRATIONS_DIR / "0015_revision_simulacros_maia_rls.sql",
    MIGRATIONS_DIR / "0017_guias_componentes_practicos_inbal.sql",
]
MIGRACION_0012 = MIGRATIONS_DIR / "0012_simulacros_patrones_reajuste.sql"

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


def test_cuatro_errores_en_un_solo_tema_no_crean_ademas_un_patron_transversal() -> None:
    mat_id, t1 = uuid4(), uuid4()
    entradas = [EntradaErrorSnapshot(tema_id=t1, materia_id=mat_id, razon="error_lectura")] * 4

    detectados = detectar_patrones_desde_entradas(entradas)

    assert [p.alcance for p in detectados] == ["tema_razon"]


def test_patron_transversal_requiere_al_menos_dos_temas() -> None:
    mat_id, t1, t2 = uuid4(), uuid4(), uuid4()
    entradas = [
        EntradaErrorSnapshot(tema_id=t1, materia_id=mat_id, razon="error_lectura"),
        EntradaErrorSnapshot(tema_id=t1, materia_id=mat_id, razon="error_lectura"),
        EntradaErrorSnapshot(tema_id=t2, materia_id=mat_id, razon="error_lectura"),
        EntradaErrorSnapshot(tema_id=t2, materia_id=mat_id, razon="error_lectura"),
    ]

    detectados = detectar_patrones_desde_entradas(entradas)

    assert [(p.alcance, p.conteo_errores) for p in detectados] == [("materia_razon", 4)]


def test_un_patron_resuelto_solo_reaparece_con_errores_posteriores_a_su_resolucion() -> None:
    mat_id, t1 = uuid4(), uuid4()
    resuelto_at = datetime(2026, 12, 10, tzinfo=UTC)
    antes = resuelto_at - timedelta(days=3)
    despues = resuelto_at + timedelta(days=1)
    viejas = [
        EntradaErrorSnapshot(tema_id=t1, materia_id=mat_id, razon="error_lectura", fallo_at=antes)
    ] * 3
    resueltos = {("tema_razon", t1, mat_id, "error_lectura"): resuelto_at}

    assert detectar_patrones_desde_entradas(viejas, resueltos=resueltos) == []

    nuevas = [
        EntradaErrorSnapshot(tema_id=t1, materia_id=mat_id, razon="error_lectura", fallo_at=despues)
    ] * 3
    reactivados = detectar_patrones_desde_entradas(viejas + nuevas, resueltos=resueltos)
    assert [(p.alcance, p.conteo_errores) for p in reactivados] == [("tema_razon", 3)]


def test_resumen_del_micro_ajuste_describe_los_cambios_reales_en_2_a_3_lineas() -> None:
    lineas = resumir_micro_ajuste(
        antes=["Álgebra", "Álgebra", "Fracciones"],
        despues=["Álgebra", "Geometría", "Geometría"],
        temas_con_patron=["Álgebra"],
    )
    assert lineas == [
        "Entran a tu semana: Geometría. Salen: Fracciones.",
        "Se mantiene prioridad en Temas con Patrón de fallo activo: Álgebra.",
    ]

    sin_cambios = resumir_micro_ajuste(antes=["Álgebra"], despues=["Álgebra"], temas_con_patron=[])
    assert 2 <= len(sin_cambios) <= 3
    assert sin_cambios[0] == "Tu semana se mantiene: no hubo cambios de Temas."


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
        migrations.insert(migrations.index(MIGRACION_0012), seed_0011)

    with psycopg.connect(wave8_postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        for path in migrations:
            cur.execute(path.read_text(encoding="utf-8"))
        # Verificar idempotencia de 0012 y de la migración de revisión
        cur.execute(MIGRACION_0012.read_text(encoding="utf-8"))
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
    with psycopg.connect(migrated_wave8_db, autocommit=True) as conn:
        conn.execute("UPDATE public.simulacros SET expira_at = now() WHERE id = %s", (sim_id,))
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


# ---------------------------------------------------------------------------
# 3. Reglas del servidor para Simulacros (revisión de código, ticket 12)
# ---------------------------------------------------------------------------
def _aspirante_con_entrevista(
    client: TestClient, dsn: str, *, promedio: float | None = 9.0
) -> dict[str, str]:
    aspirante_id = str(uuid4())
    email = f"asp-{aspirante_id[:8]}@ejemplo.mx"
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute("INSERT INTO public.pilot_whitelist (email, active) VALUES (%s, true)", (email,))
    headers = {"Authorization": f"Bearer {_make_token(aspirante_id, email)}"}
    payload = {
        "cuota_practica_semanal_min": 0,
        "promedio_bachillerato": promedio,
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
            {"dia_semana": 3, "tipo_ranura": "larga", "duracion_minutos": 60, "cantidad_ranuras": 1},
        ],
        "autopercepcion": [{"materia_id": MATERIA_MATEMATICAS, "nivel": "regular"}],
    }
    assert client.put("/api/v1/entrevista", headers=headers, json=payload).status_code == 200
    return headers


def _iniciar_uam(client: TestClient, headers: dict[str, str]) -> dict:
    res = client.post("/api/v1/simulacros/iniciar", headers=headers, json={"examen_id": EXAMEN_UAM_CAD})
    assert res.status_code == 200, res.text
    return res.json()


def _vencer(dsn: str, simulacro_id: str, *, minutos: int = 10) -> None:
    """Simula el paso del reloj: el Simulacro expiró hace `minutos`."""
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(
            "UPDATE public.simulacros SET expira_at = now() - make_interval(mins => %s) WHERE id = %s",
            (minutos, simulacro_id),
        )


def _entradas_por_reactivo(client: TestClient, headers: dict[str, str]) -> dict[str, dict]:
    res = client.get("/api/v1/errores", headers=headers)
    assert res.status_code == 200
    return {e["reactivo_id"]: e for e in res.json()["entradas"]}


def test_simulacro_vencido_rechaza_respuestas_y_corta_por_reloj(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
    sim = _iniciar_uam(wave8_client, headers)
    r1, r2 = sim["reactivos"][0]["id"], sim["reactivos"][1]["id"]
    ok = wave8_client.patch(
        f"/api/v1/simulacros/{sim['simulacro_id']}/progreso",
        headers=headers,
        json={"respuestas": {r1: "A"}},
    )
    assert ok.status_code == 200
    _vencer(migrated_wave8_db, sim["simulacro_id"])

    tarde = wave8_client.patch(
        f"/api/v1/simulacros/{sim['simulacro_id']}/progreso",
        headers=headers,
        json={"respuestas": {r2: "B"}},
    )
    assert tarde.status_code == 409

    # El cliente dice que no fue por tiempo y manda respuestas nuevas: el servidor manda.
    fin = wave8_client.post(
        f"/api/v1/simulacros/{sim['simulacro_id']}/finalizar",
        headers=headers,
        json={"respuestas": {r2: "B"}, "corte_por_tiempo": False},
    )
    assert fin.status_code == 200
    assert fin.json()["estado"] == "corte_automatico"

    entradas = _entradas_por_reactivo(wave8_client, headers)
    # r2 llegó tarde: cuenta como blanco por reloj.
    assert entradas[r2]["razon"] == "falta_tiempo_atasco"


def test_blanco_en_finalizacion_manual_no_se_etiqueta_como_falta_de_tiempo(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
    sim = _iniciar_uam(wave8_client, headers)
    blanco = sim["reactivos"][0]["id"]

    fin = wave8_client.post(
        f"/api/v1/simulacros/{sim['simulacro_id']}/finalizar",
        headers=headers,
        json={"respuestas": {}, "corte_por_tiempo": True},
    )
    assert fin.status_code == 200
    # Faltaba casi todo el tiempo: no es corte automático aunque el cliente lo diga.
    assert fin.json()["estado"] == "finalizado"
    entradas = _entradas_por_reactivo(wave8_client, headers)
    assert entradas[blanco]["razon"] is None


def test_finalizar_dos_veces_no_duplica_intentos_ni_errores(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
    sim = _iniciar_uam(wave8_client, headers)
    url = f"/api/v1/simulacros/{sim['simulacro_id']}/finalizar"

    primero = wave8_client.post(url, headers=headers, json={"respuestas": {}})
    segundo = wave8_client.post(url, headers=headers, json={"respuestas": {}})

    assert primero.status_code == segundo.status_code == 200
    assert segundo.json() == primero.json()
    entradas = _entradas_por_reactivo(wave8_client, headers)
    assert entradas and all(e["veces_fallado"] == 1 for e in entradas.values())


def test_simulacro_abandonado_se_cierra_solo_y_sus_errores_llegan_al_cuaderno(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
    sim = _iniciar_uam(wave8_client, headers)
    _vencer(migrated_wave8_db, sim["simulacro_id"], minutos=60)

    lista = wave8_client.get("/api/v1/simulacros", headers=headers).json()
    assert [s["estado"] for s in lista if s["simulacro_id"] == sim["simulacro_id"]] == [
        "corte_automatico"
    ]
    entradas = _entradas_por_reactivo(wave8_client, headers)
    assert sim["reactivos"][0]["id"] in entradas
    assert entradas[sim["reactivos"][0]["id"]]["razon"] == "falta_tiempo_atasco"


def _cuotas_oficiales(dsn: str, examen_id: str) -> dict[str, int]:
    with psycopg.connect(dsn) as conn:
        rows = conn.execute(
            """
            SELECT sm.materia_id::text, SUM(sm.num_reactivos)::int
            FROM public.secciones_teoricas st
            INNER JOIN public.seccion_materias sm ON sm.seccion_id = st.id
            WHERE st.examen_id = %s
            GROUP BY sm.materia_id
            """,
            (examen_id,),
        ).fetchall()
    return dict(rows)


def test_simulacro_respeta_distribucion_oficial_sin_rellenar_con_otras_materias(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    cuotas = _cuotas_oficiales(migrated_wave8_db, EXAMEN_UAM_CAD)
    materia_corta = "70000000-0000-4000-8000-000000000016"  # cuota 10, banco 10
    # Deja la Materia con 3 reactivos menos que su cuota oficial.
    with psycopg.connect(migrated_wave8_db, autocommit=True) as conn:
        conn.execute(
            """
            UPDATE public.reactivos SET estado = 'cuarentena'
            WHERE id IN (
                SELECT r.id FROM public.reactivos r
                INNER JOIN public.temas t ON t.id = r.tema_id
                WHERE r.examen_referencia_id = %s AND t.materia_id = %s AND r.estado = 'publicado'
                ORDER BY r.slug LIMIT 3
            )
            """,
            (EXAMEN_UAM_CAD, materia_corta),
        )
    try:
        headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
        sim = _iniciar_uam(wave8_client, headers)
    finally:
        with psycopg.connect(migrated_wave8_db, autocommit=True) as conn:
            conn.execute(
                """
                UPDATE public.reactivos SET estado = 'publicado'
                WHERE examen_referencia_id = %s AND estado = 'cuarentena'
                """,
                (EXAMEN_UAM_CAD,),
            )

    por_materia: dict[str, int] = {}
    for r in sim["reactivos"]:
        por_materia[r["materia_id"]] = por_materia.get(r["materia_id"], 0) + 1
        assert len(r["opciones"]) == sim["num_incisos"]
    for materia_id, cuota in cuotas.items():
        esperado = cuota - 3 if materia_id == materia_corta else cuota
        assert por_materia.get(materia_id, 0) == esperado, materia_id
    assert sim["total_reactivos"] == sum(cuotas.values()) - 3
    assert sim["advertencias"], "Debe avisar que la distribución oficial quedó incompleta"


def test_maia_no_ayuda_con_un_reactivo_del_simulacro_en_curso_aunque_el_cliente_no_lo_diga(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
    sim = _iniciar_uam(wave8_client, headers)
    reactivo_id = sim["reactivos"][0]["id"]
    consulta = {
        "contexto": {"tipo": "reactivo", "titulo": "Reactivo 1", "referencia_id": reactivo_id},
        "pregunta": "¿Cuál es la correcta?",
    }

    bloqueada = wave8_client.post("/api/v1/maia/hilos/mensajes", headers=headers, json=consulta)
    assert bloqueada.status_code == 403

    wave8_client.post(
        f"/api/v1/simulacros/{sim['simulacro_id']}/finalizar", headers=headers, json={}
    )
    # En la revisión, ya cerrado el Simulacro, MaIA sí puede atender la duda.
    revision = wave8_client.post("/api/v1/maia/hilos/mensajes", headers=headers, json=consulta)
    assert revision.status_code == 200


# ---------------------------------------------------------------------------
# 4. Reajuste en dos velocidades (revisión de código, ticket 13)
# ---------------------------------------------------------------------------
def _envejecer_plan(dsn: str, headers: dict[str, str], *, dias: int) -> None:
    """Simula que el Plan de estudio se creó hace `dias` días."""
    sub = jwt.decode(headers["Authorization"][7:], options={"verify_signature": False})["sub"]
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(
            "UPDATE public.planes_estudio SET created_at = now() - make_interval(days => %s) "
            "WHERE aspirante_id = %s",
            (dias, sub),
        )
        conn.execute(
            "UPDATE public.reajustes_plan SET created_at = now() - make_interval(days => %s) "
            "WHERE aspirante_id = %s",
            (dias, sub),
        )


def test_micro_ajuste_semanal_corre_solo_al_abrir_el_plan_sin_rehacer_el_plan(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
    plan_antes = wave8_client.get("/api/v1/plan", headers=headers).json()
    assert wave8_client.get("/api/v1/patrones", headers=headers).json()["ultimo_micro_ajuste"] is None

    _envejecer_plan(migrated_wave8_db, headers, dias=8)
    plan = wave8_client.get("/api/v1/plan", headers=headers).json()

    reajustes = wave8_client.get("/api/v1/patrones", headers=headers).json()
    micro = reajustes["ultimo_micro_ajuste"]
    assert micro is not None and micro["estado"] == "aplicado"
    lineas = micro["resumen_lineas"].splitlines()
    assert 2 <= len(lineas) <= 3
    assert plan["calendario"]["resumen_ajuste"] == micro["resumen_lineas"]
    # Micro = solo la semana: el Plan (fases, reparto) sigue siendo el mismo.
    assert plan["plan"]["id"] == plan_antes["plan"]["id"]
    assert plan["plan"]["fases"] == plan_antes["plan"]["fases"]

    # No se repite en la misma semana.
    wave8_client.get("/api/v1/plan", headers=headers)
    otra = wave8_client.get("/api/v1/patrones", headers=headers).json()["ultimo_micro_ajuste"]
    assert otra["id"] == micro["id"]


def test_revision_estructural_se_propone_sola_cada_4_semanas_y_espera_confirmacion(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
    plan_antes = wave8_client.get("/api/v1/plan", headers=headers).json()
    _envejecer_plan(migrated_wave8_db, headers, dias=29)

    plan = wave8_client.get("/api/v1/plan", headers=headers).json()
    pendiente = wave8_client.get("/api/v1/patrones", headers=headers).json()[
        "revision_estructural_pendiente"
    ]
    assert pendiente is not None and pendiente["estado"] == "pendiente_confirmacion"
    assert plan["plan"]["id"] == plan_antes["plan"]["id"]  # nada estructural sin confirmar

    url = f"/api/v1/plan/revision-estructural/{pendiente['id']}/confirmar"
    assert wave8_client.post(url, headers=headers, json={"confirmar": True}).status_code == 200
    # Una propuesta ya resuelta no se puede volver a confirmar ni descartar.
    assert wave8_client.post(url, headers=headers, json={"confirmar": True}).status_code == 409
    assert wave8_client.post(url, headers=headers, json={"confirmar": False}).status_code == 409


def test_patron_resuelto_no_resucita_con_los_mismos_errores_de_la_ventana(
    wave8_client: TestClient, migrated_wave8_db: str
) -> None:
    headers = _aspirante_con_entrevista(wave8_client, migrated_wave8_db)
    sub = jwt.decode(headers["Authorization"][7:], options={"verify_signature": False})["sub"]
    wave8_client.get("/api/v1/me", headers=headers)
    with psycopg.connect(migrated_wave8_db, autocommit=True) as conn:
        rids = [
            r[0]
            for r in conn.execute(
                "SELECT id FROM public.reactivos WHERE tema_id = %s AND estado = 'publicado' LIMIT 3",
                (TEMA_ALGEBRA,),
            ).fetchall()
        ]
        for rid in rids:
            conn.execute(
                """
                INSERT INTO public.entradas_error (
                    aspirante_id, reactivo_id, tema_id, materia_id, origen, estado, razon,
                    ultimo_fallo_at
                )
                VALUES (%s, %s, %s, %s, 'practica', 'pendiente', 'error_lectura', now())
                """,
                (sub, rid, TEMA_ALGEBRA, MATERIA_MATEMATICAS),
            )
    activos = wave8_client.get("/api/v1/patrones", headers=headers).json()["patrones_activos"]
    patron = next(p for p in activos if p["tema_id"] == TEMA_ALGEBRA)
    with psycopg.connect(migrated_wave8_db, autocommit=True) as conn:
        conn.execute(
            "UPDATE public.patrones_fallo SET estado = 'resuelto', resuelto_at = now() WHERE id = %s",
            (patron["id"],),
        )

    despues = wave8_client.get("/api/v1/patrones", headers=headers).json()
    assert [p for p in despues["patrones_activos"] if p["tema_id"] == TEMA_ALGEBRA] == []
    assert any(p["id"] == patron["id"] for p in despues["patrones_resueltos"])
