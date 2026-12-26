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
from estudiamx_api.practica import actualizar_dominio_con_intento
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
    MIGRATIONS_DIR / "0009_practica_intentos_cuarentena.sql",
    MIGRATIONS_DIR / "0010_cuaderno_errores.sql",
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

JWT_SECRET = "wave7-errores-jwt-secret-minimum-32-chars"
EMAIL_A = "mafer.errores@ejemplo.mx"
EMAIL_B = "otro.errores@ejemplo.mx"
EMAIL_NO_SE = "nose.errores@ejemplo.mx"
MATERIA_MATEMATICAS = "70000000-0000-4000-8000-000000000001"
TEMA_ALGEBRA = "80000000-0000-4000-8000-000000000001"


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
def wave7_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para pruebas Ola 7 en PostgreSQL")

    port = _find_free_port()
    container_name = f"estudiamx-wave7-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_wave7",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar postgres:16-alpine: {result.stderr.strip()}")

    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_wave7"
    try:
        _wait_for_postgres(dsn)
        yield dsn
    finally:
        subprocess.run(["docker", "rm", "-f", container_name], check=False, capture_output=True)


@pytest.fixture(scope="module")
def migrated_wave7_db(wave7_postgres_dsn: str) -> str:
    for path in MIGRATIONS:
        assert path.exists(), f"Falta migración SQL en {path}"

    with psycopg.connect(wave7_postgres_dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(SUPABASE_AUTH_SHIM_SQL)
        for path in MIGRATIONS:
            cur.execute(path.read_text(encoding="utf-8"))
        # Verificar idempotencia de 0010
        cur.execute(MIGRATIONS[-1].read_text(encoding="utf-8"))
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true), (%s, true), (%s, true)
            ON CONFLICT DO NOTHING
            """,
            (EMAIL_A, EMAIL_B, EMAIL_NO_SE),
        )
    return wave7_postgres_dsn


@pytest.fixture(scope="module")
def wave7_client(migrated_wave7_db: str) -> Generator[TestClient, None, None]:
    repo = PostgresAspiranteRepository(migrated_wave7_db)
    app = create_app(
        settings=Settings(database_url=migrated_wave7_db, supabase_jwt_secret=JWT_SECRET),
        repository=repo,
    )
    try:
        yield TestClient(app)
    finally:
        repo.close()


def test_e2e_cuaderno_errores_captura_repaso_diferido_y_rls(
    wave7_client: TestClient, migrated_wave7_db: str
) -> None:
    asp_a = str(uuid4())
    asp_b = str(uuid4())
    headers_a = {"Authorization": f"Bearer {_make_token(asp_a, EMAIL_A)}"}
    headers_b = {"Authorization": f"Bearer {_make_token(asp_b, EMAIL_B)}"}

    assert wave7_client.get("/api/v1/me", headers=headers_a).status_code == 200
    assert wave7_client.get("/api/v1/me", headers=headers_b).status_code == 200

    # 1. Diagnóstico fallido NO genera Entradas de error
    diag_init = wave7_client.post(
        f"/api/v1/diagnostico/materias/{MATERIA_MATEMATICAS}/iniciar",
        headers=headers_a,
    ).json()
    wave7_client.post(
        f"/api/v1/diagnostico/bloques/{diag_init['diagnostico_bloque_id']}/completar",
        headers=headers_a,
        json={
            "respuestas": [
                {
                    "reactivo_id": r["id"],
                    "opcion_elegida": None,
                    "saltado": True,
                    "tiempo_seg": 20,
                }
                for r in diag_init["reactivos"]
            ]
        },
    )
    assert wave7_client.get("/api/v1/errores", headers=headers_a).json()["total_pendientes"] == 0

    # 2. Práctica: fallo normal + acierto con atasco_tiempo -> capturan 2 Entradas de error
    prac = wave7_client.post(
        "/api/v1/practica/iniciar",
        headers=headers_a,
        json={"tema_id": TEMA_ALGEBRA, "limite": 5},
    ).json()
    sesion_id = prac["practica_sesion_id"]
    r0 = prac["reactivos"][0]
    r1 = prac["reactivos"][1]

    with psycopg.connect(migrated_wave7_db) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT respuesta_correcta, tiempo_objetivo_seg FROM public.reactivos WHERE id = %s",
            (r0["id"],),
        )
        r0_ok, _ = cur.fetchone()
        cur.execute(
            "SELECT respuesta_correcta, tiempo_objetivo_seg FROM public.reactivos WHERE id = %s",
            (r1["id"],),
        )
        r1_ok, r1_obj = cur.fetchone()

    wrong_opt = "B" if r0_ok != "B" else "A"
    fail_resp = wave7_client.post(
        f"/api/v1/practica/{sesion_id}/intentos",
        headers=headers_a,
        json={
            "client_intento_id": str(uuid4()),
            "reactivo_id": r0["id"],
            "opcion_elegida": wrong_opt,
            "tiempo_activo_seg": 30,
        },
    ).json()
    assert fail_resp["es_correcto"] is False
    assert fail_resp["entrada_error_id"] is not None
    entrada_fallo_id = fail_resp["entrada_error_id"]

    atasco_resp = wave7_client.post(
        f"/api/v1/practica/{sesion_id}/intentos",
        headers=headers_a,
        json={
            "client_intento_id": str(uuid4()),
            "reactivo_id": r1["id"],
            "opcion_elegida": r1_ok,
            "tiempo_activo_seg": int(r1_obj) * 2 + 15,
        },
    ).json()
    assert atasco_resp["es_correcto"] is True
    assert atasco_resp["atasco_tiempo"] is True
    assert atasco_resp["entrada_error_id"] is not None
    entrada_atasco_id = atasco_resp["entrada_error_id"]

    # 3. Verificar auto-asignación de falta_tiempo_atasco y etiquetado 1-toque + nota
    list_all = wave7_client.get("/api/v1/errores", headers=headers_a).json()
    assert list_all["total_pendientes"] == 2
    assert list_all["total_elegibles_repaso"] == 0  # aún no pasan 24h
    by_id = {e["id"]: e for e in list_all["entradas"]}
    assert by_id[entrada_atasco_id]["razon"] == "falta_tiempo_atasco"
    assert by_id[entrada_fallo_id]["razon"] is None

    patch_resp = wave7_client.patch(
        f"/api/v1/errores/{entrada_fallo_id}",
        headers=headers_a,
        json={
            "razon": "error_procedimiento",
            "nota_breve": "Cambié el signo al despejar la x",
        },
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["razon"] == "error_procedimiento"
    assert patch_resp.json()["nota_breve"] == "Cambié el signo al despejar la x"

    # Filtros por razón y estado
    filtered = wave7_client.get(
        "/api/v1/errores",
        headers=headers_a,
        params={"razon": "error_procedimiento", "estado": "pendiente"},
    ).json()
    assert len(filtered["entradas"]) == 1
    assert filtered["entradas"][0]["id"] == entrada_fallo_id

    # 4. Restricción diferida >=24h: intentar superar ANTES de 24h mantiene 'pendiente'
    early_resp = wave7_client.post(
        "/api/v1/errores/repaso/responder",
        headers=headers_a,
        json={
            "entrada_error_id": entrada_fallo_id,
            "reactivo_id": r0["id"],
            "client_intento_id": str(uuid4()),
            "opcion_elegida": r0_ok,
            "tiempo_activo_seg": 25,
        },
    )
    assert early_resp.status_code == 200
    assert early_resp.json()["superada"] is False
    assert early_resp.json()["estado_nuevo"] == "pendiente"

    # 5. Simular que pasaron >=24h y lanzar cola inteligente de repaso (sirve variación equivalente)
    with psycopg.connect(migrated_wave7_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE public.entradas_error
            SET elegible_repaso_at = now() - interval '2 hours',
                ultimo_fallo_at = now() - interval '26 hours'
            WHERE id = %s
            """,
            (entrada_fallo_id,),
        )

    repaso_init = wave7_client.post(
        "/api/v1/errores/repaso/iniciar",
        headers=headers_a,
        json={"limite": 10},
    )
    assert repaso_init.status_code == 200
    repaso_data = repaso_init.json()
    assert repaso_data["total"] == 1
    item = repaso_data["items"][0]
    assert item["entrada_error_id"] == entrada_fallo_id
    # En el seed Ola 1 cada grupo tiene variaciones equivalentes -> debe priorizar variación
    assert item["es_variacion_equivalente"] is True
    assert item["reactivo"]["id"] != r0["id"]
    assert "respuesta_correcta" not in item["reactivo"]

    # Obtener respuesta correcta de la variación servida y responder ágilmente -> Superada
    with psycopg.connect(migrated_wave7_db) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT respuesta_correcta FROM public.reactivos WHERE id = %s",
            (item["reactivo"]["id"],),
        )
        var_ok = cur.fetchone()[0]

    superar_resp = wave7_client.post(
        "/api/v1/errores/repaso/responder",
        headers=headers_a,
        json={
            "entrada_error_id": entrada_fallo_id,
            "reactivo_id": item["reactivo"]["id"],
            "client_intento_id": str(uuid4()),
            "opcion_elegida": var_ok,
            "tiempo_activo_seg": 25,
        },
    )
    assert superar_resp.status_code == 200
    assert superar_resp.json()["superada"] is True
    assert superar_resp.json()["estado_nuevo"] == "superada"

    after_counts = wave7_client.get("/api/v1/errores", headers=headers_a).json()
    assert after_counts["total_superadas"] == 1
    assert after_counts["total_pendientes"] == 1

    # 6. Verificar ENABLE + FORCE RLS y aislamiento Aspirante A vs B en entradas_error
    with psycopg.connect(migrated_wave7_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT relname, relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relname = 'entradas_error'
            """
        )
        assert cur.fetchall() == [("entradas_error", True, True)]

    with psycopg.connect(migrated_wave7_db) as conn:
        with conn.cursor() as cur:
            _set_supabase_session(cur, role="authenticated", sub=asp_b, email=EMAIL_B)
            cur.execute("SELECT DISTINCT aspirante_id::text FROM public.entradas_error")
            ids = [row[0] for row in cur.fetchall()]
            assert asp_a not in ids
        conn.commit()


def test_e2e_repaso_diferido_no_se_mantiene_pendiente_y_fija_razon(
    wave7_client: TestClient, migrated_wave7_db: str
) -> None:
    asp = str(uuid4())
    headers = {"Authorization": f"Bearer {_make_token(asp, EMAIL_NO_SE)}"}
    assert wave7_client.get("/api/v1/me", headers=headers).status_code == 200

    # Crear Entrada de error en Práctica etiquetada inicialmente como error_procedimiento
    prac = wave7_client.post(
        "/api/v1/practica/iniciar",
        headers=headers,
        json={"tema_id": TEMA_ALGEBRA, "limite": 3},
    ).json()
    sesion_id = prac["practica_sesion_id"]
    r0 = prac["reactivos"][0]

    with psycopg.connect(migrated_wave7_db) as conn, conn.cursor() as cur:
        cur.execute("SELECT respuesta_correcta FROM public.reactivos WHERE id = %s", (r0["id"],))
        r0_ok = cur.fetchone()[0]

    wrong_opt = "B" if r0_ok != "B" else "A"
    fail_resp = wave7_client.post(
        f"/api/v1/practica/{sesion_id}/intentos",
        headers=headers,
        json={
            "client_intento_id": str(uuid4()),
            "reactivo_id": r0["id"],
            "opcion_elegida": wrong_opt,
            "tiempo_activo_seg": 25,
        },
    ).json()
    entrada_id = fail_resp["entrada_error_id"]
    assert entrada_id is not None

    patch_resp = wave7_client.patch(
        f"/api/v1/errores/{entrada_id}",
        headers=headers,
        json={"razon": "error_procedimiento"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["razon"] == "error_procedimiento"

    # Hacer la entrada elegible (>=24h) y fijar dominio previo > 0 para comprobar señal 0.0
    with psycopg.connect(migrated_wave7_db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE public.entradas_error
            SET elegible_repaso_at = now() - interval '2 hours',
                ultimo_fallo_at = now() - interval '26 hours'
            WHERE id = %s
            """,
            (entrada_id,),
        )
        cur.execute(
            """
            UPDATE public.dominio_temas
            SET nivel_dominio = 0.600, intentos_totales = 4, aciertos_totales = 3
            WHERE aspirante_id = %s AND tema_id = %s
            """,
            (asp, TEMA_ALGEBRA),
        )

    repaso_init = wave7_client.post(
        "/api/v1/errores/repaso/iniciar",
        headers=headers,
        json={"limite": 10},
    ).json()
    assert repaso_init["total"] == 1
    item = repaso_init["items"][0]

    with psycopg.connect(migrated_wave7_db) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT respuesta_correcta, tiempo_objetivo_seg FROM public.reactivos WHERE id = %s",
            (item["reactivo"]["id"],),
        )
        var_ok, var_obj = cur.fetchone()

    # Responder "No sé" (opcion_elegida=None) en Repaso diferido
    client_intento_id = str(uuid4())
    no_se_resp = wave7_client.post(
        "/api/v1/errores/repaso/responder",
        headers=headers,
        json={
            "entrada_error_id": entrada_id,
            "reactivo_id": item["reactivo"]["id"],
            "client_intento_id": client_intento_id,
            "opcion_elegida": None,
            "tiempo_activo_seg": int(var_obj) * 3,
        },
    )
    assert no_se_resp.status_code == 200
    body = no_se_resp.json()
    assert body["estado_nuevo"] == "pendiente"
    assert body["superada"] is False
    assert body["es_correcto"] is False
    assert body["atasco_tiempo"] is False
    assert body["respuesta_correcta"] == var_ok
    assert body["explicacion_elegida_md"] == ""
    assert body["explicacion_correcta_md"]

    # Verificar entrada actualizada en Cuaderno de errores
    after = wave7_client.get("/api/v1/errores", headers=headers).json()
    assert after["total_pendientes"] == 1
    assert after["total_elegibles_repaso"] == 0
    entrada = after["entradas"][0]
    assert entrada["id"] == entrada_id
    assert entrada["estado"] == "pendiente"
    assert entrada["veces_fallado"] == 2
    assert entrada["razon"] == "no_sabia_concepto"
    assert entrada["es_elegible_ahora"] is False

    # Verificar persistencia en public.intentos y actualización de dominio_temas con señal 0.0
    expected_dominio = actualizar_dominio_con_intento(
        dominio_actual=0.6, intentos_previos=4, es_correcto=False, atasco_tiempo=False
    )
    with psycopg.connect(migrated_wave7_db) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT origen_sesion, opcion_elegida, es_correcto, atasco_tiempo
            FROM public.intentos
            WHERE aspirante_id = %s AND client_intento_id = %s
            """,
            (asp, client_intento_id),
        )
        assert cur.fetchone() == ("repaso_errores", None, False, False)
        cur.execute(
            "SELECT nivel_dominio FROM public.dominio_temas WHERE aspirante_id = %s AND tema_id = %s",
            (asp, TEMA_ALGEBRA),
        )
        assert float(cur.fetchone()[0]) == expected_dominio

    # Cadena vacía o solo espacios se rechaza con 422
    for invalid_opt in ("", " "):
        invalid_resp = wave7_client.post(
            "/api/v1/errores/repaso/responder",
            headers=headers,
            json={
                "entrada_error_id": entrada_id,
                "reactivo_id": item["reactivo"]["id"],
                "client_intento_id": str(uuid4()),
                "opcion_elegida": invalid_opt,
                "tiempo_activo_seg": 10,
            },
        )
        assert invalid_resp.status_code == 422
