from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

from estudiamx_api.maia.gasto import LibroGastoPostgres
from test_simulacros_patrones import _find_free_port, _wait_for_postgres

MIGRACION = (
    Path(__file__).resolve().parents[3] / "supabase" / "migrations" / "0013_maia_uso_llm.sql"
)
AHORA = datetime(2026, 12, 13, 18, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def dsn() -> Generator[str, None, None]:
    external = os.environ.get("TEST_DATABASE_URL")
    if external:
        with psycopg.connect(external, autocommit=True) as conn:
            conn.execute(MIGRACION.read_text(encoding="utf-8"))
            conn.execute("TRUNCATE public.maia_uso_llm")
        yield external
        return
    if not shutil.which("docker"):
        pytest.skip("Docker no disponible para la prueba del tope de gasto de MaIA")
    port = _find_free_port()
    nombre = f"estudiamx-maia-test-{uuid4().hex[:10]}"
    result = subprocess.run(
        [
            "docker", "run", "--rm", "-d", "--name", nombre,
            "-e", "POSTGRES_PASSWORD=postgres", "-e", "POSTGRES_DB=maia",
            "-p", f"127.0.0.1:{port}:5432", "postgres:16-alpine",
        ],
        check=False, capture_output=True, text=True,
    )
    if result.returncode != 0:
        pytest.skip(f"No se pudo iniciar postgres:16-alpine: {result.stderr.strip()}")
    url = f"postgresql://postgres:postgres@127.0.0.1:{port}/maia"
    try:
        _wait_for_postgres(url)
        with psycopg.connect(url, autocommit=True) as conn:
            sql = MIGRACION.read_text(encoding="utf-8")
            conn.execute(sql)
            conn.execute(sql)  # idempotente
        yield url
    finally:
        subprocess.run(["docker", "rm", "-f", nombre], check=False, capture_output=True)


def test_reservas_concurrentes_nunca_rebasan_el_tope_mensual(dsn: str) -> None:
    libro = LibroGastoPostgres(dsn)

    def reservar(_: int) -> str | None:
        return libro.reservar(
            proveedor="respaldo",
            monto_usd=Decimal("0.40"),
            tope_usd=Decimal("2.00"),
            ahora=AHORA,
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        reservas = list(pool.map(reservar, range(12)))

    aceptadas = [r for r in reservas if r is not None]
    assert len(aceptadas) == 5
    assert libro.gastado_en_mes(AHORA) == Decimal("2.00")

    libro.liquidar(aceptadas[0], Decimal("0.05"))
    assert libro.gastado_en_mes(AHORA) == Decimal("1.65")
    assert libro.gastado_en_mes(datetime(2027, 1, 1, tzinfo=UTC)) == Decimal(0)
