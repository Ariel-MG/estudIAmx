"""RLS estricto de Material personal en PostgreSQL y Storage (migración 0014, ticket 15).

Seams: roles `authenticated`/`anon` de Supabase contra las tablas y `storage.objects` (con un
shim mínimo del esquema `storage`), el repositorio Postgres y la API completa sobre Postgres.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import jwt
import psycopg
import pytest
from fastapi.testclient import TestClient

from estudiamx_api.config import Settings
from estudiamx_api.main import create_app
from estudiamx_api.material.almacen import AlmacenEnMemoria
from estudiamx_api.material.extraccion import fragmentar
from estudiamx_api.material.modelos import Material
from estudiamx_api.material.repositorio_postgres import RepositorioMaterialPostgres
from estudiamx_api.material.servicio import MaterialService
from estudiamx_api.repository import PostgresAspiranteRepository
from pdf_fixtures import pdf_con_paginas
from test_simulacros_patrones import (
    SUPABASE_AUTH_SHIM_SQL,
    _find_free_port,
    _wait_for_postgres,
)

MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "supabase" / "migrations"
MIGRACION_MATERIAL = MIGRATIONS_DIR / "0014_material_personal_privado.sql"

# Shim mínimo del esquema `storage` de Supabase (buckets, objects y storage.foldername).
STORAGE_SHIM_SQL = """
CREATE SCHEMA IF NOT EXISTS storage;
GRANT USAGE ON SCHEMA storage TO anon, authenticated;
CREATE TABLE IF NOT EXISTS storage.buckets (
    id text PRIMARY KEY,
    name text NOT NULL,
    public boolean DEFAULT false,
    file_size_limit bigint,
    allowed_mime_types text[]
);
CREATE TABLE IF NOT EXISTS storage.objects (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    bucket_id text REFERENCES storage.buckets(id),
    name text NOT NULL,
    owner uuid
);
ALTER TABLE storage.objects ENABLE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, UPDATE, DELETE ON storage.objects TO authenticated;
CREATE OR REPLACE FUNCTION storage.foldername(name text)
RETURNS text[] LANGUAGE sql IMMUTABLE AS $$
    SELECT (string_to_array(name, '/'))[1:array_length(string_to_array(name, '/'), 1) - 1];
$$;
GRANT EXECUTE ON FUNCTION storage.foldername(text) TO anon, authenticated;
"""

SECRET = "material-rls-jwt-secret-with-32-bytes-min"
EMAIL_A = "mafer.material@ejemplo.mx"
EMAIL_B = "otro.material@ejemplo.mx"
EMAIL_API = "api.material@ejemplo.mx"
CENTINELA = "Zarzaparrilla cuantica de Mafer"


def _migraciones() -> list[Path]:
    return sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9][0-9]_*.sql"))


@pytest.fixture(scope="module")
def dsn() -> Generator[str, None, None]:
    externo = os.environ.get("TEST_DATABASE_URL")
    if externo:
        pytest.skip("Esta prueba necesita una base efímera propia (aplica todas las migraciones)")
    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para la prueba RLS de Material personal")
    port = _find_free_port()
    nombre = f"estudiamx-material-test-{uuid4().hex[:10]}"
    result = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-d",
            "--name",
            nombre,
            "-e",
            "POSTGRES_PASSWORD=postgres",
            "-e",
            "POSTGRES_DB=material",
            "-p",
            f"127.0.0.1:{port}:5432",
            "postgres:16-alpine",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar postgres:16-alpine: {result.stderr.strip()}")
    url = f"postgresql://postgres:postgres@127.0.0.1:{port}/material"
    try:
        _wait_for_postgres(url)
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute(SUPABASE_AUTH_SHIM_SQL)
            conn.execute(STORAGE_SHIM_SQL)
            for migracion in _migraciones():
                conn.execute(migracion.read_text(encoding="utf-8"))
            # Aditiva e idempotente (se reaplica junto con las migraciones posteriores).
            for migracion in _migraciones():
                if migracion.name >= MIGRACION_MATERIAL.name:
                    conn.execute(migracion.read_text(encoding="utf-8"))
            conn.execute(
                "INSERT INTO public.pilot_whitelist (email, active) VALUES (%s, true), (%s, true), "
                "(%s, true) ON CONFLICT DO NOTHING",
                (EMAIL_A, EMAIL_B, EMAIL_API),
            )
        yield url
    finally:
        subprocess.run(["docker", "rm", "-f", nombre], check=False, capture_output=True)


def _sesion(cur: psycopg.Cursor, *, rol: str, sub: UUID | None = None, email: str | None = None):
    cur.execute(f"SET LOCAL ROLE {rol}")
    claims = {}
    if sub is not None:
        claims = {"sub": str(sub), "email": email}
    cur.execute("SELECT set_config('request.jwt.claims', %s, true)", (json.dumps(claims),))


def _aspirante(dsn: str, email: str) -> UUID:
    aspirante_id = uuid4()
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(
            "INSERT INTO public.aspirantes (id, email) VALUES (%s, %s)", (aspirante_id, email)
        )
    return aspirante_id


def _material_listo(dsn: str, aspirante_id: UUID, texto: str) -> Material:
    repo = RepositorioMaterialPostgres(dsn)
    material_id = uuid4()
    material = Material(
        id=material_id,
        aspirante_id=aspirante_id,
        nombre_archivo="guia.pdf",
        ruta_storage=f"{aspirante_id}/{material_id}.pdf",
        tamano_bytes=100,
    )
    repo.crear(material)
    assert repo.marcar_listo(aspirante_id, material_id, paginas=1, fragmentos=fragmentar([texto]))
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(
            "INSERT INTO storage.objects (bucket_id, name, owner) VALUES ('material-personal', %s, %s)",
            (material.ruta_storage, aspirante_id),
        )
    repo.close()
    return material


@pytest.fixture(scope="module")
def dos_aspirantes(dsn: str) -> tuple[UUID, UUID, Material, Material]:
    a = _aspirante(dsn, EMAIL_A)
    b = _aspirante(dsn, EMAIL_B)
    mat_a = _material_listo(dsn, a, f"{CENTINELA}: la fotosintesis ocurre en cloroplastos.")
    mat_b = _material_listo(dsn, b, "Apuntes de B sobre la Revolucion Mexicana de 1910.")
    return a, b, mat_a, mat_b


def test_rls_forzado_en_tablas_de_material(dsn: str) -> None:
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relname IN ('material_personal', 'material_personal_fragmentos')
            ORDER BY relname
            """
        )
        assert cur.fetchall() == [
            ("material_personal", True, True),
            ("material_personal_fragmentos", True, True),
        ]
        cur.execute("SELECT public FROM storage.buckets WHERE id = 'material-personal'")
        assert cur.fetchone() == (False,)


def test_otro_aspirante_no_puede_leer_ni_borrar_metadatos_ni_fragmentos(
    dsn: str, dos_aspirantes
) -> None:
    a, b, mat_a, _ = dos_aspirantes
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            _sesion(cur, rol="authenticated", sub=b, email=EMAIL_B)
            cur.execute("SELECT id FROM public.material_personal")
            assert {r[0] for r in cur.fetchall()} == {dos_aspirantes[3].id}
            cur.execute("SELECT texto FROM public.material_personal_fragmentos")
            assert all(CENTINELA not in r[0] for r in cur.fetchall())
            cur.execute("SELECT * FROM public.material_personal WHERE id = %s", (mat_a.id,))
            assert cur.fetchall() == []
        conn.commit()

        # Sin privilegios de escritura ni borrado directo: la ingesta y el borrado (que
        # también limpia Storage) solo los hace el backend.
        for sql, params in (
            ("DELETE FROM public.material_personal WHERE id = %s", (mat_a.id,)),
            ("DELETE FROM public.material_personal_fragmentos WHERE material_id = %s", (mat_a.id,)),
            ("UPDATE public.material_personal SET nombre_archivo = 'x' WHERE id = %s", (mat_a.id,)),
            (
                (
                    "INSERT INTO public.material_personal_fragmentos "
                    "(material_id, aspirante_id, orden, pagina, texto, tokens_estimados) "
                    "VALUES (%s, %s, 99, 1, 'inyectado', 1)"
                ),
                (mat_a.id, b),
            ),
        ):
            with conn.cursor() as cur:
                _sesion(cur, rol="authenticated", sub=b, email=EMAIL_B)
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    cur.execute(sql, params)
            conn.rollback()

        for tabla in ("material_personal", "material_personal_fragmentos"):
            with conn.cursor() as cur:
                _sesion(cur, rol="anon")
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    cur.execute(f"SELECT * FROM public.{tabla}")
            conn.rollback()

    # El dueño sí ve lo suyo.
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        _sesion(cur, rol="authenticated", sub=a, email=EMAIL_A)
        cur.execute("SELECT texto FROM public.material_personal_fragmentos")
        assert any(CENTINELA in r[0] for r in cur.fetchall())


def test_storage_solo_expone_la_carpeta_propia(dsn: str, dos_aspirantes) -> None:
    a, b, mat_a, mat_b = dos_aspirantes
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            _sesion(cur, rol="authenticated", sub=b, email=EMAIL_B)
            cur.execute("SELECT name FROM storage.objects WHERE bucket_id = 'material-personal'")
            assert [r[0] for r in cur.fetchall()] == [mat_b.ruta_storage]
            cur.execute("DELETE FROM storage.objects WHERE name = %s", (mat_a.ruta_storage,))
            assert cur.rowcount == 0
        conn.commit()
        with conn.cursor() as cur:
            _sesion(cur, rol="authenticated", sub=a, email=EMAIL_A)
            cur.execute("SELECT name FROM storage.objects WHERE bucket_id = 'material-personal'")
            assert [r[0] for r in cur.fetchall()] == [mat_a.ruta_storage]
        conn.rollback()


def test_la_ruta_de_storage_debe_estar_bajo_la_carpeta_del_aspirante(
    dsn: str, dos_aspirantes
) -> None:
    a, b, _, _ = dos_aspirantes
    with (
        psycopg.connect(dsn, autocommit=True) as conn,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        conn.execute(
            "INSERT INTO public.material_personal (aspirante_id, nombre_archivo, ruta_storage, "
            "tamano_bytes) VALUES (%s, 'x.pdf', %s, 10)",
            (a, f"{b}/robado.pdf"),
        )


def test_material_nunca_se_vincula_ni_se_mezcla_con_banco_global_ni_simulacros(
    dsn: str, dos_aspirantes
) -> None:
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        # Ninguna tabla fuera de Material personal referencia sus tablas.
        cur.execute(
            """
            SELECT conrelid::regclass::text FROM pg_constraint
            WHERE contype = 'f'
              AND confrelid IN ('public.material_personal'::regclass,
                                'public.material_personal_fragmentos'::regclass)
            """
        )
        assert {r[0] for r in cur.fetchall()} <= {"material_personal_fragmentos"}

        # El texto privado no aparece en ninguna otra tabla (banco, fichas, simulacros, etc.).
        cur.execute(
            """
            SELECT table_schema, table_name, column_name FROM information_schema.columns
            WHERE table_schema = 'public'
              AND data_type IN ('text', 'character varying', 'jsonb', 'json')
              AND table_name NOT IN ('material_personal', 'material_personal_fragmentos')
            """
        )
        columnas = cur.fetchall()
        assert any(t == "reactivos" for _, t, _ in columnas)
        assert any(t.startswith("simulacro") for _, t, _ in columnas)
        for esquema, tabla, columna in columnas:
            cur.execute(
                f'SELECT count(*) FROM "{esquema}"."{tabla}" WHERE "{columna}"::text ILIKE %s',
                (f"%{CENTINELA}%",),
            )
            assert cur.fetchone() == (0,), f"{tabla}.{columna} contiene Material personal"


def test_repositorio_postgres_busca_solo_en_el_material_propio(dsn: str, dos_aspirantes) -> None:
    a, b, mat_a, _ = dos_aspirantes
    repo = RepositorioMaterialPostgres(dsn)
    try:
        propios = repo.buscar_fragmentos(
            a, mat_a.id, "¿Dónde ocurre la fotosíntesis?", limite_tokens=500
        )
        assert propios and "cloroplastos" in propios[0].texto
        assert repo.buscar_fragmentos(b, mat_a.id, "fotosíntesis", limite_tokens=500) == []
        assert repo.obtener(b, mat_a.id) is None
        assert repo.eliminar(b, mat_a.id) is False
    finally:
        repo.close()


def test_api_sobre_postgres_sube_ingiere_y_borra_todo(dsn: str) -> None:
    almacen = AlmacenEnMemoria()
    material_repo = RepositorioMaterialPostgres(dsn)
    servicio = MaterialService(
        repositorio=material_repo, almacen=almacen, ejecutor=lambda tarea: tarea()
    )
    app = create_app(
        settings=Settings(supabase_jwt_secret=SECRET),
        repository=PostgresAspiranteRepository(dsn),
        material_service=servicio,
    )
    client = TestClient(app)
    sub = uuid4()
    now = datetime.now(tz=UTC)
    token = jwt.encode(
        {
            "sub": str(sub),
            "email": EMAIL_API,
            "aud": "authenticated",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
        },
        SECRET,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}
    pdf = pdf_con_paginas(["Mitocondrias: producen ATP.", "Ribosomas: sintetizan proteinas."])

    res = client.post(
        "/api/v1/material-personal",
        params={"nombre": "celula.pdf"},
        content=pdf,
        headers={**headers, "Content-Type": "application/pdf"},
    )
    assert res.status_code == 202, res.text
    material_id = res.json()["id"]
    listado = client.get("/api/v1/material-personal", headers=headers).json()["materiales"]
    assert [(m["id"], m["estado"], m["paginas"]) for m in listado] == [(material_id, "listo", 2)]

    assert (
        client.delete(f"/api/v1/material-personal/{material_id}", headers=headers).status_code
        == 204
    )

    assert almacen.objetos == {}
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM public.material_personal WHERE id = %s", (material_id,))
        assert cur.fetchone() == (0,)
        cur.execute(
            "SELECT count(*) FROM public.material_personal_fragmentos WHERE material_id = %s",
            (material_id,),
        )
        assert cur.fetchone() == (0,)
    material_repo.close()


def test_el_aspirante_no_puede_borrar_su_material_por_postgrest_ni_dejar_huerfano_storage(
    dsn: str, dos_aspirantes
) -> None:
    a, _, mat_a, _ = dos_aspirantes
    with psycopg.connect(dsn) as conn:
        for sql, params in (
            ("DELETE FROM public.material_personal WHERE id = %s", (mat_a.id,)),
            ("DELETE FROM public.material_personal_fragmentos WHERE material_id = %s", (mat_a.id,)),
        ):
            with conn.cursor() as cur:
                _sesion(cur, rol="authenticated", sub=a, email=EMAIL_A)
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    cur.execute(sql, params)
            conn.rollback()
        # Tampoco puede borrar el objeto de Storage por su cuenta (quedaría un registro roto).
        with conn.cursor() as cur:
            _sesion(cur, rol="authenticated", sub=a, email=EMAIL_A)
            cur.execute("DELETE FROM storage.objects WHERE name = %s", (mat_a.ruta_storage,))
            assert cur.rowcount == 0
        conn.rollback()


def test_un_fragmento_siempre_pertenece_al_dueno_de_su_material(dsn: str, dos_aspirantes) -> None:
    _, b, mat_a, _ = dos_aspirantes
    with (
        psycopg.connect(dsn, autocommit=True) as conn,
        pytest.raises(psycopg.errors.ForeignKeyViolation),
    ):
        conn.execute(
            "INSERT INTO public.material_personal_fragmentos "
            "(material_id, aspirante_id, orden, pagina, texto, tokens_estimados) "
            "VALUES (%s, %s, 999, 1, 'cruzado', 1)",
            (mat_a.id, b),
        )


@pytest.mark.parametrize("tabla", ["simulacros", "patrones_fallo", "reajustes_plan"])
def test_tablas_del_motor_son_de_solo_lectura_para_el_aspirante(
    dsn: str, dos_aspirantes, tabla: str
) -> None:
    """ADR 0002: Simulacros, Patrones y Reajustes los escribe solo el backend determinístico."""
    a, _, _, _ = dos_aspirantes
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            _sesion(cur, rol="authenticated", sub=a, email=EMAIL_A)
            cur.execute(f"SELECT count(*) FROM public.{tabla}")
        conn.rollback()
        for sql in (
            f"INSERT INTO public.{tabla} (aspirante_id) VALUES (%s)",
            f"UPDATE public.{tabla} SET aspirante_id = %s",
            f"DELETE FROM public.{tabla} WHERE aspirante_id = %s",
        ):
            with conn.cursor() as cur:
                _sesion(cur, rol="authenticated", sub=a, email=EMAIL_A)
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    cur.execute(sql, (a,))
            conn.rollback()
