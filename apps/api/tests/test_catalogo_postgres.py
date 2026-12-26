from __future__ import annotations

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
from estudiamx_api.scoring import calcular_puntaje_ponderado

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
MIGRATION_0001 = MIGRATIONS_DIR / "0001_initial_aspirantes_whitelist_rls.sql"
MIGRATION_0002 = MIGRATIONS_DIR / "0002_catalogo_academico_taxonomia.sql"
MIGRATION_0003 = MIGRATIONS_DIR / "0003_seed_catalogo_oficial_mvp.sql"
MIGRATION_0017 = MIGRATIONS_DIR / "0017_guias_componentes_practicos_inbal.sql"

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

JWT_SECRET = "catalogo-e2e-jwt-secret-with-at-least-32-bytes"
PILOT_EMAIL = "mafer.catalogo@ejemplo.mx"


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


def _make_token(email: str = PILOT_EMAIL) -> str:
    now = datetime.now(tz=UTC)
    return jwt.encode(
        {
            "sub": str(uuid4()),
            "email": email,
            "aud": "authenticated",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
        },
        JWT_SECRET,
        algorithm="HS256",
    )


@pytest.fixture(scope="module")
def catalog_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para ejecutar pruebas de catálogo en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-cat-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_catalogo",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar contenedor postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_catalogo"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def seeded_catalog_db(catalog_postgres_dsn: str) -> str:
    for path in (MIGRATION_0001, MIGRATION_0002, MIGRATION_0003, MIGRATION_0017):
        assert path.exists(), f"Falta migración SQL en {path}"

    with psycopg.connect(catalog_postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        cur.execute(MIGRATION_0001.read_text(encoding="utf-8"))
        cur.execute(MIGRATION_0002.read_text(encoding="utf-8"))
        cur.execute(MIGRATION_0003.read_text(encoding="utf-8"))
        cur.execute(MIGRATION_0017.read_text(encoding="utf-8"))
        # Verificar idempotencia re-ejecutando 0002, 0003 y 0017
        cur.execute(MIGRATION_0002.read_text(encoding="utf-8"))
        cur.execute(MIGRATION_0003.read_text(encoding="utf-8"))
        cur.execute(MIGRATION_0017.read_text(encoding="utf-8"))
        cur.execute(
            "INSERT INTO public.pilot_whitelist (email, active) VALUES (%s, true) ON CONFLICT DO NOTHING",
            (PILOT_EMAIL,),
        )
    return catalog_postgres_dsn


@pytest.fixture(scope="module")
def catalog_client(seeded_catalog_db: str) -> Generator[TestClient, None, None]:
    repo = PostgresAspiranteRepository(seeded_catalog_db)
    settings = Settings(
        database_url=seeded_catalog_db,
        supabase_jwt_secret=JWT_SECRET,
        cors_origins="http://localhost:5173,https://estudiamx.pages.dev",
    )
    app = create_app(settings=settings, repository=repo)
    try:
        yield TestClient(app)
    finally:
        repo.close()


def test_health_reports_database_ok_with_real_postgres(catalog_client: TestClient) -> None:
    resp = catalog_client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok"}


def test_catalog_endpoints_require_auth_and_whitelist(catalog_client: TestClient) -> None:
    assert catalog_client.get("/api/v1/catalogo/instituciones").status_code == 401
    denied_headers = {"Authorization": f"Bearer {_make_token('bloqueado@ejemplo.mx')}"}
    assert catalog_client.get("/api/v1/catalogo/instituciones", headers=denied_headers).status_code == 403


def test_official_mvp_catalog_unam_ipn_uam_inbal(catalog_client: TestClient) -> None:
    headers = {"Authorization": f"Bearer {_make_token()}"}

    inst_resp = catalog_client.get("/api/v1/catalogo/instituciones", headers=headers)
    assert inst_resp.status_code == 200
    instituciones = {item["slug"]: item for item in inst_resp.json()}
    assert {"unam", "ipn", "uam", "inbal"}.issubset(instituciones.keys())

    # 1. UNAM: 4 áreas, Área 4 con Artes Visuales (120 reactivos, 4 incisos, 180 min, 10 materias incl. Filosofía)
    unam_areas = catalog_client.get(
        f"/api/v1/catalogo/instituciones/{instituciones['unam']['id']}/areas", headers=headers
    ).json()
    assert len(unam_areas) == 4
    area4 = next(a for a in unam_areas if a["slug"] == "area-4")
    area4_carreras = catalog_client.get(
        f"/api/v1/catalogo/areas/{area4['id']}/carreras", headers=headers
    ).json()
    artes_visuales = next(c for c in area4_carreras if c["slug"] == "artes-visuales")
    unam_exam = catalog_client.get(
        f"/api/v1/catalogo/carreras/{artes_visuales['id']}/examen", headers=headers
    ).json()
    assert unam_exam["num_incisos"] == 4
    assert unam_exam["duracion_minutos"] == 180
    assert unam_exam["total_reactivos"] == 120
    unam_materias = {
        m["materia_nombre"]: m["num_reactivos"]
        for s in unam_exam["secciones_teoricas"]
        for m in s["materias"]
    }
    assert len(unam_materias) == 10
    assert unam_materias["Filosofía"] == 10
    assert sum(unam_materias.values()) == 120

    # UNAM Área 1: Diseño Industrial con nota de admisión
    area1 = next(a for a in unam_areas if a["slug"] == "area-1")
    area1_carreras = catalog_client.get(
        f"/api/v1/catalogo/areas/{area1['id']}/carreras", headers=headers
    ).json()
    diseno_unam = next(c for c in area1_carreras if c["slug"] == "diseno-industrial")
    assert diseno_unam["nota_admision"] and "Área 1" in diseno_unam["nota_admision"]

    # 2. IPN: 3 áreas, Área 1 IyCFM con Ingeniería Bioquímica (140 reactivos, 4 incisos, 180 min, 8 materias)
    ipn_areas = catalog_client.get(
        f"/api/v1/catalogo/instituciones/{instituciones['ipn']['id']}/areas", headers=headers
    ).json()
    assert len(ipn_areas) == 3
    ipn_area1 = next(a for a in ipn_areas if a["slug"] == "area-1-iycfm")
    ipn_carreras = catalog_client.get(
        f"/api/v1/catalogo/areas/{ipn_area1['id']}/carreras", headers=headers
    ).json()
    ing_bioq = next(c for c in ipn_carreras if c["slug"] == "ingenieria-bioquimica")
    ipn_exam = catalog_client.get(
        f"/api/v1/catalogo/carreras/{ing_bioq['id']}/examen", headers=headers
    ).json()
    assert ipn_exam["num_incisos"] == 4
    assert ipn_exam["duracion_minutos"] == 180
    assert ipn_exam["total_reactivos"] == 140
    ipn_materias = [
        m for s in ipn_exam["secciones_teoricas"] for m in s["materias"]
    ]
    assert len(ipn_materias) == 8
    assert sum(m["num_reactivos"] for m in ipn_materias) == 140

    # 3. UAM División CAD: Diseño Industrial (80 reactivos, 5 incisos, 120 min, 70/30 promedio mín 7.0)
    uam_areas = catalog_client.get(
        f"/api/v1/catalogo/instituciones/{instituciones['uam']['id']}/areas", headers=headers
    ).json()
    uam_cad = next(a for a in uam_areas if a["slug"] == "division-cad")
    uam_carreras = catalog_client.get(
        f"/api/v1/catalogo/areas/{uam_cad['id']}/carreras", headers=headers
    ).json()
    diseno_uam = next(c for c in uam_carreras if c["slug"] == "diseno-industrial")
    uam_exam = catalog_client.get(
        f"/api/v1/catalogo/carreras/{diseno_uam['id']}/examen", headers=headers
    ).json()
    assert uam_exam["num_incisos"] == 5
    assert uam_exam["duracion_minutos"] == 120
    assert uam_exam["total_reactivos"] == 80
    assert uam_exam["reglas_ponderacion"]["tipo"] == "ponderado_bachillerato"
    assert uam_exam["reglas_ponderacion"]["peso_examen"] == pytest.approx(0.70)
    assert uam_exam["reglas_ponderacion"]["peso_promedio"] == pytest.approx(0.30)
    assert uam_exam["reglas_ponderacion"]["promedio_minimo"] == pytest.approx(7.0)

    # 4. INBAL: ENPEG La Esmeralda Artes Visuales con Componentes prácticos obligatorios
    inbal_areas = catalog_client.get(
        f"/api/v1/catalogo/instituciones/{instituciones['inbal']['id']}/areas", headers=headers
    ).json()
    enpeg = next(a for a in inbal_areas if a["slug"] == "enpeg-la-esmeralda")
    inbal_carreras = catalog_client.get(
        f"/api/v1/catalogo/areas/{enpeg['id']}/carreras", headers=headers
    ).json()
    inbal_av = next(c for c in inbal_carreras if c["slug"] == "artes-visuales")
    inbal_exam = catalog_client.get(
        f"/api/v1/catalogo/carreras/{inbal_av['id']}/examen", headers=headers
    ).json()
    assert len(inbal_exam["componentes_practicos"]) >= 3
    assert all(cp["obligatorio"] for cp in inbal_exam["componentes_practicos"])
    for cp in inbal_exam["componentes_practicos"]:
        guia = cp.get("guia_practica")
        assert guia is not None, f"Falta guia_practica en {cp['nombre']}"
        assert guia["entregable"].strip()
        assert 2 <= len(guia["acciones_bloque"]) <= 4
        assert 2 <= len(guia["criterios_basicos"]) <= 3
        assert guia.get("nota_convocatoria") and guia["nota_convocatoria"].strip()

    etapa_iii = next(
        s for s in inbal_exam["secciones_teoricas"] if "Etapa III" in s["nombre"]
    )
    assert etapa_iii.get("descripcion") and etapa_iii["descripcion"].strip()


def test_componente_practico_sin_guia_devuelve_none_limpiamente(
    seeded_catalog_db: str, catalog_client: TestClient
) -> None:
    inst_id, area_id, exam_id, carrera_id, cp_id = (uuid4() for _ in range(5))
    with psycopg.connect(seeded_catalog_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO public.instituciones (id, slug, nombre, nombre_corto, descripcion) VALUES (%s, 'demo-sin-guia', 'Demo', 'DEMO', '')",
            (inst_id,),
        )
        cur.execute(
            "INSERT INTO public.areas_divisiones (id, institucion_id, slug, nombre, descripcion) VALUES (%s, %s, 'a1', 'Área Demo', '')",
            (area_id, inst_id),
        )
        cur.execute(
            "INSERT INTO public.examenes_admision (id, institucion_id, area_id, slug, nombre, num_incisos, duracion_minutos, total_reactivos) VALUES (%s, %s, %s, 'ex-demo', 'Examen Demo', 4, 60, 10)",
            (exam_id, inst_id, area_id),
        )
        cur.execute(
            "INSERT INTO public.carreras (id, area_id, examen_id, slug, nombre) VALUES (%s, %s, %s, 'car-demo', 'Carrera Demo')",
            (carrera_id, area_id, exam_id),
        )
        cur.execute(
            "INSERT INTO public.componentes_practicos (id, examen_id, nombre, descripcion, obligatorio, orden, guia_practica) VALUES (%s, %s, 'Audición', 'Descripción corta sin guía.', true, 1, '{}'::jsonb)",
            (cp_id, exam_id),
        )
    try:
        headers = {"Authorization": f"Bearer {_make_token()}"}
        resp = catalog_client.get(
            f"/api/v1/catalogo/carreras/{carrera_id}/examen", headers=headers
        )
        assert resp.status_code == 200
        cp = resp.json()["componentes_practicos"][0]
        assert cp["descripcion"] == "Descripción corta sin guía."
        assert cp["guia_practica"] is None
    finally:
        with psycopg.connect(seeded_catalog_db, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM public.instituciones WHERE id = %s", (inst_id,))


def test_canonical_materias_shared_across_exams_and_prerequisites(
    catalog_client: TestClient,
) -> None:
    headers = {"Authorization": f"Bearer {_make_token()}"}
    resp = catalog_client.get("/api/v1/catalogo/materias", headers=headers)
    assert resp.status_code == 200
    materias = {m["slug"]: m for m in resp.json()}

    mat = materias["matematicas"]
    assert len(mat["examenes_que_la_comparten"]) >= 4
    assert len(mat["temas"]) >= 4
    assert any(len(t["prerrequisito_ids"]) > 0 for t in mat["temas"])


def test_postgres_rejects_prerequisite_self_loops_and_cycles(seeded_catalog_db: str) -> None:
    with psycopg.connect(seeded_catalog_db) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM public.materias WHERE slug = 'matematicas'")
            mat_id = cur.fetchone()[0]

            t1, t2, t3 = uuid4(), uuid4(), uuid4()
            cur.execute(
                """
                INSERT INTO public.temas (id, materia_id, slug, nombre, orden)
                VALUES
                    (%s, %s, 'ciclo-t1', 'Ciclo T1', 91),
                    (%s, %s, 'ciclo-t2', 'Ciclo T2', 92),
                    (%s, %s, 'ciclo-t3', 'Ciclo T3', 93)
                """,
                (t1, mat_id, t2, mat_id, t3, mat_id),
            )
            # Auto-bucle rechazado
            with pytest.raises(psycopg.errors.CheckViolation):
                cur.execute(
                    "INSERT INTO public.tema_prerrequisitos (tema_id, prerrequisito_id) VALUES (%s, %s)",
                    (t1, t1),
                )
        conn.rollback()

        with conn.cursor() as cur:
            cur.execute("SELECT id FROM public.materias WHERE slug = 'matematicas'")
            mat_id = cur.fetchone()[0]
            t1, t2, t3 = uuid4(), uuid4(), uuid4()
            cur.execute(
                """
                INSERT INTO public.temas (id, materia_id, slug, nombre, orden)
                VALUES
                    (%s, %s, 'ciclo-a', 'Ciclo A', 91),
                    (%s, %s, 'ciclo-b', 'Ciclo B', 92),
                    (%s, %s, 'ciclo-c', 'Ciclo C', 93)
                """,
                (t1, mat_id, t2, mat_id, t3, mat_id),
            )
            # Cadena acíclica válida: t2 depende de t1, t3 depende de t2
            cur.execute(
                "INSERT INTO public.tema_prerrequisitos (tema_id, prerrequisito_id) VALUES (%s, %s), (%s, %s)",
                (t2, t1, t3, t2),
            )
            # Cerrar ciclo t1 -> t3 debe fallar
            with pytest.raises(psycopg.errors.CheckViolation):
                cur.execute(
                    "INSERT INTO public.tema_prerrequisitos (tema_id, prerrequisito_id) VALUES (%s, %s)",
                    (t1, t3),
                )
        conn.rollback()


def test_extensibility_add_exani_ii_via_data_only(
    seeded_catalog_db: str, catalog_client: TestClient
) -> None:
    """Agrega EXANI-II puramente insertando filas en Postgres, sin cambios de esquema ni código."""
    inst_id, area_id, exam_id, carrera_id, seccion_id = (
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
    )
    with psycopg.connect(seeded_catalog_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM public.materias WHERE slug = 'matematicas'")
        mat_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO public.instituciones (id, slug, nombre, nombre_corto, descripcion)
            VALUES (%s, 'ceneval-exani-ii', 'CENEVAL EXANI-II', 'EXANI-II', 'Examen nacional de ingreso')
            """,
            (inst_id,),
        )
        cur.execute(
            """
            INSERT INTO public.areas_divisiones (id, institucion_id, slug, nombre, descripcion)
            VALUES (%s, %s, 'general', 'Módulo General', 'Áreas transversales EXANI-II')
            """,
            (area_id, inst_id),
        )
        cur.execute(
            """
            INSERT INTO public.examenes_admision
                (id, institucion_id, area_id, slug, nombre, num_incisos, duracion_minutos, total_reactivos, reglas_ponderacion)
            VALUES
                (%s, %s, %s, 'exani-ii-general', 'EXANI-II Admisión', 3, 270, 168,
                 '{"tipo": "aciertos_directos", "peso_examen": 1.0}'::jsonb)
            """,
            (exam_id, inst_id, area_id),
        )
        cur.execute(
            """
            INSERT INTO public.carreras (id, area_id, examen_id, slug, nombre)
            VALUES (%s, %s, %s, 'ingenieria-estatal', 'Ingeniería Estatal')
            """,
            (carrera_id, area_id, exam_id),
        )
        cur.execute(
            """
            INSERT INTO public.secciones_teoricas (id, examen_id, nombre, orden)
            VALUES (%s, %s, 'Pensamiento Matemático', 1)
            """,
            (seccion_id, exam_id),
        )
        cur.execute(
            """
            INSERT INTO public.seccion_materias (seccion_id, materia_id, num_reactivos, peso_porcentaje)
            VALUES (%s, %s, 30, 17.86)
            """,
            (seccion_id, mat_id),
        )

    try:
        headers = {"Authorization": f"Bearer {_make_token()}"}
        exam_resp = catalog_client.get(
            f"/api/v1/catalogo/carreras/{carrera_id}/examen", headers=headers
        )
        assert exam_resp.status_code == 200
        body = exam_resp.json()
        assert body["institucion_nombre"] == "CENEVAL EXANI-II"
        assert body["num_incisos"] == 3
        assert body["duracion_minutos"] == 270
        assert body["total_reactivos"] == 168
    finally:
        with psycopg.connect(seeded_catalog_db, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM public.instituciones WHERE id = %s", (inst_id,))


def test_ponderacion_uam_70_30_and_direct_scoring() -> None:
    uam_reglas = {
        "tipo": "ponderado_bachillerato",
        "peso_examen": 0.70,
        "peso_promedio": 0.30,
        "promedio_minimo": 7.0,
    }
    # 60/80 aciertos = 75.0 puntos examen -> 75 * 0.70 = 52.5
    # Promedio 9.0 -> 90.0 * 0.30 = 27.0 -> Total = 79.5
    res = calcular_puntaje_ponderado(
        aciertos=60,
        total_reactivos=80,
        reglas_ponderacion=uam_reglas,
        promedio_bachillerato=9.0,
    )
    assert res.cumple_promedio_minimo is True
    assert res.puntaje_final == pytest.approx(79.5)

    # Promedio por debajo de 7.0 marca incumplimiento
    res_bajo = calcular_puntaje_ponderado(
        aciertos=70,
        total_reactivos=80,
        reglas_ponderacion=uam_reglas,
        promedio_bachillerato=6.8,
    )
    assert res_bajo.cumple_promedio_minimo is False

    # Aciertos directos (UNAM/IPN)
    unam_res = calcular_puntaje_ponderado(
        aciertos=96,
        total_reactivos=120,
        reglas_ponderacion={"tipo": "aciertos_directos", "peso_examen": 1.0},
    )
    assert unam_res.cumple_promedio_minimo is True
    assert unam_res.puntaje_final == pytest.approx(80.0)


def test_uam_sin_promedio_muestra_solo_el_puntaje_del_examen_sin_ponderar() -> None:
    # 60/80 = 75.0: sin promedio no se aplica 70/30 ni se tope a 70.
    res = calcular_puntaje_ponderado(
        aciertos=60,
        total_reactivos=80,
        reglas_ponderacion={
            "tipo": "ponderado_bachillerato",
            "peso_examen": 0.70,
            "peso_promedio": 0.30,
            "promedio_minimo": 7.0,
        },
        promedio_bachillerato=None,
    )
    assert res.puntaje_final == pytest.approx(75.0)
    assert res.ponderacion_aplicada is False
