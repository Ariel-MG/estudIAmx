from __future__ import annotations

import json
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

from estudiamx_content.catalog import EXAMENES_OLA_1, TEMAS_CANONICOS
from estudiamx_content.generator import generar_sql_seed_ola_1, verificar_corpus_ola_1
from estudiamx_content.wave1_fichas import obtener_fichas_ola_1

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
SEED_0006_PATH = MIGRATIONS_DIR / "0006_seed_contenido_ola_1.sql"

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
def content_postgres_dsn() -> Generator[str, None, None]:
    external_dsn = os.environ.get("TEST_DATABASE_URL")
    if external_dsn:
        yield external_dsn
        return

    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para pruebas de migración en postgres:16-alpine")

    port = _find_free_port()
    container_name = f"estudiamx-content-test-{uuid4().hex[:10]}"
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
        "POSTGRES_DB=estudiamx_test",
        "-p",
        f"127.0.0.1:{port}:5432",
        "postgres:16-alpine",
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    dsn = f"postgresql://postgres:postgres@127.0.0.1:{port}/estudiamx_test"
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


def test_fichas_ola_1_cubren_todos_los_temas_y_longitud_objetivo() -> None:
    fichas = obtener_fichas_ola_1()
    assert len(fichas) == len(TEMAS_CANONICOS)
    assert {f.tema_slug for f in fichas} == set(TEMAS_CANONICOS.keys())

    for ficha in fichas:
        palabras = ficha.contar_palabras()
        assert ficha.palabras_aprox == palabras
        assert 180 <= palabras <= 360, f"Ficha {ficha.tema_slug} tiene {palabras} palabras (fuera de ~200-350)"


def test_corpus_ola_1_pasa_tres_capas_y_cobertura_completa() -> None:
    verificados = verificar_corpus_ola_1()
    assert len(verificados) >= 100
    assert {r.tema_slug for r in verificados} == set(TEMAS_CANONICOS.keys())
    assert {r.examen_slug for r in verificados} == set(EXAMENES_OLA_1.keys())

    # Verificar que todos están publicados, son propios y tienen 4 o 5 incisos según examen
    grupos: dict[tuple[str, str], list[bool]] = {}
    for r in verificados:
        assert r.estado == "publicado"
        assert r.origen == "propio_verificado"
        assert r.verificacion_metadata["capa_1_sympy"]["aprobado"] is True
        assert r.verificacion_metadata["capa_2_auditor_ia"]["aprobado"] is True
        assert r.verificacion_metadata["capa_3_muestreo_humano"]["aprobado"] is True
        assert (
            r.verificacion_metadata["capa_2_auditor_ia"]["familia_generador"]
            != r.verificacion_metadata["capa_2_auditor_ia"]["familia_auditor"]
        )
        expected_len = 5 if r.examen_slug == "uam-cad" else 4
        assert len(r.opciones) == expected_len
        grupos.setdefault((r.tema_slug, r.concepto_clave), []).append(r.es_variacion)

    # Cada grupo de variación debe tener 1 base y al menos 2 variaciones equivalentes
    for llave, flags in grupos.items():
        assert flags.count(False) == 1, f"Grupo {llave} debe tener exactamente 1 reactivo base"
        assert flags.count(True) >= 2, f"Grupo {llave} debe tener >=2 variaciones equivalentes"

    # Verificar estímulos ricos: LaTeX, SVG determinístico e imagen_curada
    tipos_estimulo = {r.estimulo_tipo for r in verificados}
    assert {"latex", "svg", "imagen_curada"}.issubset(tipos_estimulo)


def test_archivo_0006_coincide_deterministamente_con_generador() -> None:
    assert SEED_0006_PATH.exists(), "Debe existir supabase/migrations/0006_seed_contenido_ola_1.sql"
    generado = generar_sql_seed_ola_1()
    actual = SEED_0006_PATH.read_text(encoding="utf-8")
    assert actual == generado


def test_migraciones_0001_a_0006_idempotentes_aislamiento_y_rls(
    content_postgres_dsn: str,
) -> None:
    migration_files = sorted(
        p for p in MIGRATIONS_DIR.glob("*.sql") if p.name[:4] in {"0001", "0002", "0003", "0004", "0005", "0006"}
    )
    assert any(p.name == "0005_banco_contenido_reactivos_fichas.sql" for p in migration_files)
    assert any(p.name == "0006_seed_contenido_ola_1.sql" for p in migration_files)

    # Ejecutar 0001..0006 DOS veces sobre la misma base para demostrar idempotencia
    with psycopg.connect(content_postgres_dsn, autocommit=True) as conn:
        conn.execute(SUPABASE_AUTH_SHIM_SQL)
        for _pass in range(2):
            for mig in migration_files:
                conn.execute(mig.read_text(encoding="utf-8"))

        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM public.fichas_concepto")
            num_fichas = cur.fetchone()[0]
            cur.execute("SELECT count(*) FROM public.grupos_variacion")
            num_grupos = cur.fetchone()[0]
            cur.execute("SELECT count(*) FROM public.reactivos")
            num_reactivos = cur.fetchone()[0]
            cur.execute("SELECT count(DISTINCT tema_id) FROM public.reactivos")
            temas_con_reactivos = cur.fetchone()[0]
            cur.execute(
                """
                SELECT e.slug, count(*)
                FROM public.reactivos r
                JOIN public.examenes_admision e ON e.id = r.examen_referencia_id
                GROUP BY e.slug
                """
            )
            por_examen = dict(cur.fetchall())

        assert num_fichas == len(TEMAS_CANONICOS)
        assert num_grupos == 36
        assert num_reactivos == len(verificar_corpus_ola_1())
        assert temas_con_reactivos == len(TEMAS_CANONICOS)
        assert set(por_examen.keys()) == set(EXAMENES_OLA_1.keys())

        # Constraint de aislamiento: rechazar cualquier origen != 'propio_verificado'
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(
                """
                INSERT INTO public.reactivos
                    (slug, tema_id, examen_referencia_id, enunciado_md, opciones, respuesta_correcta, desarrollo_paso_a_paso_md, tiempo_objetivo_seg, origen)
                VALUES (
                    'bad-origen-test',
                    '80000000-0000-4000-8000-000000000001',
                    '30000000-0000-4000-8000-000000000004',
                    'Reactivo inválido de prueba para validar aislamiento.',
                    '[{"clave":"A","texto_md":"1","explicacion_md":"Exp A completa."},{"clave":"B","texto_md":"2","explicacion_md":"Exp B completa."},{"clave":"C","texto_md":"3","explicacion_md":"Exp C completa."},{"clave":"D","texto_md":"4","explicacion_md":"Exp D completa."}]'::jsonb,
                    'A',
                    'Desarrollo de prueba completo.',
                    40,
                    'material_personal'
                )
                """
            )

        # Trigger de integridad: UAM CAD exige 5 incisos, rechazar 4
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(
                """
                INSERT INTO public.reactivos
                    (slug, tema_id, examen_referencia_id, enunciado_md, opciones, respuesta_correcta, desarrollo_paso_a_paso_md, tiempo_objetivo_seg)
                VALUES (
                    'bad-uam-4-incisos',
                    '80000000-0000-4000-8000-000000000001',
                    '30000000-0000-4000-8000-000000000008',
                    'Reactivo UAM inválido con solo 4 incisos.',
                    '[{"clave":"A","texto_md":"1","explicacion_md":"Exp A completa."},{"clave":"B","texto_md":"2","explicacion_md":"Exp B completa."},{"clave":"C","texto_md":"3","explicacion_md":"Exp C completa."},{"clave":"D","texto_md":"4","explicacion_md":"Exp D completa."}]'::jsonb,
                    'A',
                    'Desarrollo de prueba completo.',
                    40
                )
                """
            )

        # Insertar un reactivo en cuarentena y verificar que RLS lo oculta a authenticated
        conn.execute(
            """
            INSERT INTO public.reactivos
                (slug, tema_id, examen_referencia_id, enunciado_md, opciones, respuesta_correcta, desarrollo_paso_a_paso_md, tiempo_objetivo_seg, estado)
            VALUES (
                'cuarentena-hidden-test',
                '80000000-0000-4000-8000-000000000001',
                '30000000-0000-4000-8000-000000000004',
                'Reactivo en cuarentena no visible para aspirantes.',
                '[{"clave":"A","texto_md":"1","explicacion_md":"Exp A completa."},{"clave":"B","texto_md":"2","explicacion_md":"Exp B completa."},{"clave":"C","texto_md":"3","explicacion_md":"Exp C completa."},{"clave":"D","texto_md":"4","explicacion_md":"Exp D completa."}]'::jsonb,
                'A',
                'Desarrollo de prueba completo.',
                40,
                'cuarentena'
            )
            ON CONFLICT (slug) DO NOTHING
            """
        )

        # Preparar usuario en lista blanca
        conn.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES ('mafer.contenido@ejemplo.mx', true)
            ON CONFLICT (email) DO UPDATE SET active = true
            """
        )

    # Validar RLS con sesiones transaccionales
    with psycopg.connect(content_postgres_dsn) as conn:
        # 1) anon no tiene permiso SELECT
        with conn.transaction():
            conn.execute("SET LOCAL ROLE anon")
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute("SELECT count(*) FROM public.reactivos")

        # 2) authenticated NO en lista blanca ve 0 filas
        with conn.transaction():
            conn.execute("SET LOCAL ROLE authenticated")
            claims = json.dumps({"sub": str(uuid4()), "email": "intruso@ejemplo.mx"})
            conn.execute("SELECT set_config('request.jwt.claims', %s, true)", (claims,))
            assert conn.execute("SELECT count(*) FROM public.fichas_concepto").fetchone()[0] == 0
            assert conn.execute("SELECT count(*) FROM public.reactivos").fetchone()[0] == 0

        # 3) authenticated EN lista blanca ve solo publicados y no puede escribir
        with conn.transaction():
            conn.execute("SET LOCAL ROLE authenticated")
            claims = json.dumps({"sub": str(uuid4()), "email": "mafer.contenido@ejemplo.mx"})
            conn.execute("SELECT set_config('request.jwt.claims', %s, true)", (claims,))
            assert (
                conn.execute("SELECT count(*) FROM public.fichas_concepto").fetchone()[0]
                == len(TEMAS_CANONICOS)
            )
            visibles = conn.execute("SELECT count(*) FROM public.reactivos").fetchone()[0]
            assert visibles == num_reactivos
            assert (
                conn.execute(
                    "SELECT count(*) FROM public.reactivos WHERE slug = 'cuarentena-hidden-test'"
                ).fetchone()[0]
                == 0
            )
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute("DELETE FROM public.reactivos WHERE slug = 'alg-exp-base'")
