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
from estudiamx_api.practica import (
    actualizar_dominio_con_intento,
    es_atasco_tiempo,
    normalizar_opcion_elegida,
    razon_automatica_error,
    seleccionar_reactivos_sin_repeticion,
)
from estudiamx_api.repository import PostgresAspiranteRepository
from estudiamx_api.schemas import (
    IntentoPracticaRequest,
    IntentoSincronizacionItem,
    ResponderRepasoErrorRequest,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
MIGRATIONS = sorted(MIGRATIONS_DIR.glob("*.sql"))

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

JWT_SECRET = "wave6-practica-jwt-secret-minimum-32-chars"
EMAIL_A = "mafer.practica@ejemplo.mx"
EMAIL_B = "otro.practica@ejemplo.mx"
EMAIL_NO_SE = "nose.practica@ejemplo.mx"
TEMA_ALGEBRA = "80000000-0000-4000-8000-000000000001"


# ---------------------------------------------------------------------------
# 1. Pruebas unitarias puras de atasco de tiempo y actualización de dominio
# ---------------------------------------------------------------------------
def test_atasco_tiempo_threshold_2x_only_when_correct() -> None:
    assert es_atasco_tiempo(es_correcto=True, tiempo_activo_seg=180, tiempo_objetivo_seg=90) is True
    assert es_atasco_tiempo(es_correcto=True, tiempo_activo_seg=179, tiempo_objetivo_seg=90) is False
    assert es_atasco_tiempo(es_correcto=False, tiempo_activo_seg=300, tiempo_objetivo_seg=90) is False


def test_actualizar_dominio_attenuates_gain_on_atasco() -> None:
    agil = actualizar_dominio_con_intento(
        dominio_actual=0.5, intentos_previos=4, es_correcto=True, atasco_tiempo=False
    )
    atascado = actualizar_dominio_con_intento(
        dominio_actual=0.5, intentos_previos=4, es_correcto=True, atasco_tiempo=True
    )
    fallido = actualizar_dominio_con_intento(
        dominio_actual=0.5, intentos_previos=4, es_correcto=False, atasco_tiempo=False
    )
    assert agil > atascado > 0.5 > fallido


def test_no_se_schemas_y_helpers() -> None:
    req_prac = IntentoPracticaRequest(client_intento_id=uuid4(), reactivo_id=uuid4())
    req_sync = IntentoSincronizacionItem(client_intento_id=uuid4(), reactivo_id=uuid4())
    req_repaso = ResponderRepasoErrorRequest(
        entrada_error_id=uuid4(), reactivo_id=uuid4(), client_intento_id=uuid4()
    )
    assert req_prac.opcion_elegida is None
    assert req_sync.opcion_elegida is None
    assert req_repaso.opcion_elegida is None
    assert normalizar_opcion_elegida(None) is None
    assert normalizar_opcion_elegida("  b ") == "B"
    assert razon_automatica_error(opcion_elegida=None, atasco_tiempo=False) == "no_sabia_concepto"
    assert razon_automatica_error(opcion_elegida="B", atasco_tiempo=True) == "falta_tiempo_atasco"
    assert razon_automatica_error(opcion_elegida="A", atasco_tiempo=False) is None


def test_seleccionar_reactivos_sin_repeticion_dedup_y_rondas() -> None:
    candidatos = [
        # Duplicados exactos de enunciado con distintos grupo_variacion_id (sim-*)
        ("sim-ipn-fis-cin-01", "Un tren avanza 4 m/s  por 3 s.", "grp-ipn", False),
        ("sim-uam-fis-cin-01", "un tren avanza 4 m/s por 3 s.", "grp-uam", False),
        ("sim-unam-fis-cin-01", "Un tren avanza 4 m/s por 3 s.", "grp-unam", False),
        # Base propia y variación del mismo grupo
        ("fis-cai-base", "Esfera cae 3 s.", "grp-cai", False),
        ("fis-cai-var1", "Esfera cae 4 s.", "grp-cai", True),
        ("fis-cin-base", "Móvil acelera 5 s.", "grp-mrua", False),
        ("fis-cin-var1", "Móvil acelera 3 s.", "grp-mrua", True),
        # Variaciones simulacro con enunciado idéntico entre instituciones
        ("sim-ipn-fis-cin-04", "Un tren avanza 10 m/s por 4 s.", "grp-ipn", True),
        ("sim-uam-fis-cin-04", "Un tren avanza 10 m/s por 4 s.", "grp-uam", True),
    ]
    elegidos = seleccionar_reactivos_sin_repeticion(
        candidatos,
        limite=6,
        enunciado_of=lambda r: r[1],
        grupo_of=lambda r: r[2],
        slug_of=lambda r: r[0],
        es_variacion_of=lambda r: r[3],
    )
    slugs = [r[0] for r in elegidos]
    assert slugs == [
        "fis-cai-base",
        "fis-cin-base",
        "sim-ipn-fis-cin-01",
        "fis-cai-var1",
        "fis-cin-var1",
        "sim-ipn-fis-cin-04",
    ]


# ---------------------------------------------------------------------------
# 2. Pruebas E2E y RLS contra PostgreSQL 16 (migraciones 0001..0009)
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
def wave6_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para pruebas Ola 6 en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-wave6-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_wave6",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_wave6"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def migrated_wave6_db(wave6_postgres_dsn: str) -> str:
    for path in MIGRATIONS:
        assert path.exists(), f"Falta migración SQL en {path}"

    with psycopg.connect(wave6_postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        for path in MIGRATIONS:
            cur.execute(path.read_text(encoding="utf-8"))
        # Idempotencia de 0009
        cur.execute(MIGRATIONS[-1].read_text(encoding="utf-8"))
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true), (%s, true), (%s, true)
            ON CONFLICT DO NOTHING
            """,
            (EMAIL_A, EMAIL_B, EMAIL_NO_SE),
        )
    return wave6_postgres_dsn


@pytest.fixture(scope="module")
def wave6_client(migrated_wave6_db: str) -> Generator[TestClient, None, None]:
    repo = PostgresAspiranteRepository(migrated_wave6_db)
    app = create_app(
        settings=Settings(database_url=migrated_wave6_db, supabase_jwt_secret=JWT_SECRET),
        repository=repo,
    )
    try:
        yield TestClient(app)
    finally:
        repo.close()


def test_e2e_practica_ficha_idempotencia_cuarentena_y_rls(
    wave6_client: TestClient, migrated_wave6_db: str
) -> None:
    asp_a = str(uuid4())
    asp_b = str(uuid4())
    headers_a = {"Authorization": f"Bearer {_make_token(asp_a, EMAIL_A)}"}
    headers_b = {"Authorization": f"Bearer {_make_token(asp_b, EMAIL_B)}"}

    # Asegurar filas base de aspirantes
    assert wave6_client.get("/api/v1/me", headers=headers_a).status_code == 200
    assert wave6_client.get("/api/v1/me", headers=headers_b).status_code == 200

    # 1. Consultar Ficha de concepto del Tema
    ficha_resp = wave6_client.get(f"/api/v1/temas/{TEMA_ALGEBRA}/ficha", headers=headers_a)
    assert ficha_resp.status_code == 200
    ficha = ficha_resp.json()
    assert ficha["tema_id"] == TEMA_ALGEBRA
    assert ficha["idea_central"]
    assert ficha["error_tipico"]

    # 2. Iniciar sesión de Práctica
    init_resp = wave6_client.post(
        "/api/v1/practica/iniciar",
        headers=headers_a,
        json={"tema_id": TEMA_ALGEBRA, "limite": 5},
    )
    assert init_resp.status_code == 200
    sesion = init_resp.json()
    sesion_id = sesion["practica_sesion_id"]
    assert sesion["ficha_disponible"] is True
    assert len(sesion["reactivos"]) >= 2
    r0 = sesion["reactivos"][0]
    r1 = sesion["reactivos"][1]
    assert "respuesta_correcta" not in r0
    assert r0["estilo_etiqueta"].startswith("Estilo ")

    # Obtener respuesta correcta real de r0 en DB para probar atasco_tiempo exacto
    with psycopg.connect(migrated_wave6_db) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT respuesta_correcta, tiempo_objetivo_seg FROM public.reactivos WHERE id = %s",
            (r0["id"],),
        )
        r0_correcta, r0_objetivo = cur.fetchone()

    # 3. Registrar intento individual con atasco_tiempo (>= 2x tiempo objetivo) + idempotencia
    client_id_0 = str(uuid4())
    attempt_payload = {
        "client_intento_id": client_id_0,
        "reactivo_id": r0["id"],
        "opcion_elegida": r0_correcta,
        "tiempo_activo_seg": int(r0_objetivo) * 2 + 10,
    }
    att1 = wave6_client.post(
        f"/api/v1/practica/{sesion_id}/intentos",
        headers=headers_a,
        json=attempt_payload,
    )
    assert att1.status_code == 200
    body1 = att1.json()
    assert body1["ya_registrado"] is False
    assert body1["es_correcto"] is True
    assert body1["atasco_tiempo"] is True
    assert body1["respuesta_correcta"] == r0_correcta
    assert body1["desarrollo_paso_a_paso_md"]
    assert body1["dominio_tema_actualizado"] > 0

    # Reenvío idempotente del mismo client_intento_id -> ya_registrado=True sin duplicar
    att1_dup = wave6_client.post(
        f"/api/v1/practica/{sesion_id}/intentos",
        headers=headers_a,
        json=attempt_payload,
    )
    assert att1_dup.status_code == 200
    assert att1_dup.json()["ya_registrado"] is True
    assert att1_dup.json()["intento_id"] == body1["intento_id"]

    # 4. Sincronización por lote idempotente (1 duplicado + 1 nuevo)
    client_id_1 = str(uuid4())
    sync_resp = wave6_client.post(
        "/api/v1/practica/sincronizar",
        headers=headers_a,
        json={
            "intentos": [
                {"practica_sesion_id": sesion_id, **attempt_payload},
                {
                    "practica_sesion_id": sesion_id,
                    "client_intento_id": client_id_1,
                    "reactivo_id": r1["id"],
                    "opcion_elegida": "A",
                    "tiempo_activo_seg": 40,
                },
            ]
        },
    )
    assert sync_resp.status_code == 200
    sync_body = sync_resp.json()
    assert sync_body["sincronizados"] == 1
    assert sync_body["duplicados_omitidos"] == 1
    assert len(sync_body["resultados"]) == 2

    # 5. Cierre anticipado sin penalización (cerrada_parcial)
    close_resp = wave6_client.post(
        f"/api/v1/practica/{sesion_id}/cerrar",
        headers=headers_a,
        json={"completada": False},
    )
    assert close_resp.status_code == 200
    assert close_resp.json()["estado"] == "cerrada_parcial"
    assert close_resp.json()["intentos_guardados"] == 2

    # 6. Reportar error envía el Reactivo a cuarentena y lo excluye de futuras sesiones
    rep_resp = wave6_client.post(
        f"/api/v1/reactivos/{r0['id']}/reportar",
        headers=headers_a,
        json={"motivo": "Redacción ambigua en inciso C"},
    )
    assert rep_resp.status_code == 200
    assert rep_resp.json()["estado_reactivo"] == "cuarentena"

    init_after = wave6_client.post(
        "/api/v1/practica/iniciar",
        headers=headers_a,
        json={"tema_id": TEMA_ALGEBRA, "limite": 10},
    )
    assert init_after.status_code == 200
    served_ids = {r["id"] for r in init_after.json()["reactivos"]}
    assert r0["id"] not in served_ids

    # 7. Verificar ENABLE + FORCE RLS y aislamiento Aspirante A vs B en las 3 tablas nuevas
    with psycopg.connect(migrated_wave6_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relname IN ('practica_sesiones', 'intentos', 'reportes_reactivo')
            ORDER BY relname
            """
        )
        assert cur.fetchall() == [
            ("intentos", True, True),
            ("practica_sesiones", True, True),
            ("reportes_reactivo", True, True),
        ]

    with psycopg.connect(migrated_wave6_db) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=asp_b, email=EMAIL_B)
            for table in ("practica_sesiones", "intentos", "reportes_reactivo"):
                cur.execute(f"SELECT DISTINCT aspirante_id::text FROM public.{table}")
                ids = [row[0] for row in cur.fetchall()]
                assert asp_a not in ids, f"Fuga RLS en {table}: {ids}"
        conn.commit()


def test_e2e_practica_no_se_online_idempotencia_sobrescritura_y_sync_offline(
    wave6_client: TestClient, migrated_wave6_db: str
) -> None:
    asp = str(uuid4())
    headers = {"Authorization": f"Bearer {_make_token(asp, EMAIL_NO_SE)}"}
    assert wave6_client.get("/api/v1/me", headers=headers).status_code == 200

    init_resp = wave6_client.post(
        "/api/v1/practica/iniciar",
        headers=headers,
        json={"tema_id": TEMA_ALGEBRA, "limite": 4},
    )
    assert init_resp.status_code == 200
    sesion = init_resp.json()
    sesion_id = sesion["practica_sesion_id"]
    r0, r1 = sesion["reactivos"][0], sesion["reactivos"][1]

    with psycopg.connect(migrated_wave6_db) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT respuesta_correcta, tiempo_objetivo_seg FROM public.reactivos WHERE id = %s",
            (r0["id"],),
        )
        r0_correcta, r0_objetivo = cur.fetchone()
        cur.execute(
            "SELECT respuesta_correcta FROM public.reactivos WHERE id = %s",
            (r1["id"],),
        )
        r1_correcta = cur.fetchone()[0]

    # Precondición: fallo normal en r0 etiquetado con otra razón para verificar actualización a no_sabia_concepto
    wrong_opt = "B" if r0_correcta != "B" else "A"
    pre_resp = wave6_client.post(
        f"/api/v1/practica/{sesion_id}/intentos",
        headers=headers,
        json={
            "client_intento_id": str(uuid4()),
            "reactivo_id": r0["id"],
            "opcion_elegida": wrong_opt,
            "tiempo_activo_seg": 20,
        },
    )
    assert pre_resp.status_code == 200
    pre_error_id = pre_resp.json()["entrada_error_id"]
    assert pre_error_id is not None
    patch_resp = wave6_client.patch(
        f"/api/v1/errores/{pre_error_id}",
        headers=headers,
        json={"razon": "error_lectura"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["razon"] == "error_lectura"

    # Establecer un dominio previo > 0 para comprobar que "No sé" aplica señal 0.0
    with psycopg.connect(migrated_wave6_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE public.dominio_temas
            SET nivel_dominio = 0.600, intentos_totales = 4, aciertos_totales = 3
            WHERE aspirante_id = %s AND tema_id = %s
            """,
            (asp, TEMA_ALGEBRA),
        )

    # 1. "No sé" online con tiempo alto (>= 2x objetivo) -> opcion_elegida=NULL, es_correcto=False, atasco=False
    client_no_se_0 = str(uuid4())
    no_se_payload = {
        "client_intento_id": client_no_se_0,
        "reactivo_id": r0["id"],
        "opcion_elegida": None,
        "tiempo_activo_seg": int(r0_objetivo) * 3,
    }
    resp = wave6_client.post(
        f"/api/v1/practica/{sesion_id}/intentos",
        headers=headers,
        json=no_se_payload,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ya_registrado"] is False
    assert body["es_correcto"] is False
    assert body["atasco_tiempo"] is False
    assert body["respuesta_correcta"] == r0_correcta
    assert body["explicacion_elegida_md"] == ""
    assert body["explicacion_correcta_md"]
    assert body["entrada_error_id"] == pre_error_id
    expected_dominio = actualizar_dominio_con_intento(
        dominio_actual=0.6, intentos_previos=4, es_correcto=False, atasco_tiempo=False
    )
    assert body["dominio_tema_actualizado"] == expected_dominio

    # Verificar persistencia en BD: opcion_elegida IS NULL y entrada_error actualizada a no_sabia_concepto
    with psycopg.connect(migrated_wave6_db) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT opcion_elegida, es_correcto, atasco_tiempo
            FROM public.intentos
            WHERE id = %s
            """,
            (body["intento_id"],),
        )
        assert cur.fetchone() == (None, False, False)
        cur.execute(
            "SELECT estado, razon, veces_fallado FROM public.entradas_error WHERE id = %s",
            (pre_error_id,),
        )
        assert cur.fetchone() == ("pendiente", "no_sabia_concepto", 2)

    # 2. Idempotencia sobre el mismo client_intento_id
    dup = wave6_client.post(
        f"/api/v1/practica/{sesion_id}/intentos",
        headers=headers,
        json=no_se_payload,
    )
    assert dup.status_code == 200
    dup_body = dup.json()
    assert dup_body["ya_registrado"] is True
    assert dup_body["intento_id"] == body["intento_id"]
    assert dup_body["explicacion_elegida_md"] == ""
    assert dup_body["entrada_error_id"] == pre_error_id

    # 3. Cadena vacía o solo espacios debe rechazarse con 422 (no interpretarse como "No sé")
    for invalid_opt in ("", "  "):
        invalid_resp = wave6_client.post(
            f"/api/v1/practica/{sesion_id}/intentos",
            headers=headers,
            json={
                "client_intento_id": str(uuid4()),
                "reactivo_id": r1["id"],
                "opcion_elegida": invalid_opt,
                "tiempo_activo_seg": 15,
            },
        )
        assert invalid_resp.status_code == 422

    # 4. Sincronización offline con opcion_elegida=None (1 duplicado + 1 nuevo)
    client_no_se_1 = str(uuid4())
    sync_resp = wave6_client.post(
        "/api/v1/practica/sincronizar",
        headers=headers,
        json={
            "intentos": [
                {"practica_sesion_id": sesion_id, **no_se_payload},
                {
                    "practica_sesion_id": sesion_id,
                    "client_intento_id": client_no_se_1,
                    "reactivo_id": r1["id"],
                    "opcion_elegida": None,
                    "tiempo_activo_seg": 18,
                },
            ]
        },
    )
    assert sync_resp.status_code == 200
    sync_body = sync_resp.json()
    assert sync_body["sincronizados"] == 1
    assert sync_body["duplicados_omitidos"] == 1
    r1_res = sync_body["resultados"][1]
    assert r1_res["es_correcto"] is False
    assert r1_res["atasco_tiempo"] is False
    assert r1_res["respuesta_correcta"] == r1_correcta
    assert r1_res["explicacion_elegida_md"] == ""
    assert r1_res["explicacion_correcta_md"]
    assert r1_res["entrada_error_id"] is not None

    with psycopg.connect(migrated_wave6_db) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT opcion_elegida, es_correcto, atasco_tiempo FROM public.intentos WHERE id = %s",
            (r1_res["intento_id"],),
        )
        assert cur.fetchone() == (None, False, False)
        cur.execute(
            "SELECT estado, razon FROM public.entradas_error WHERE id = %s",
            (r1_res["entrada_error_id"],),
        )
        assert cur.fetchone() == ("pendiente", "no_sabia_concepto")
