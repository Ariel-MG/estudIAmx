"""Tope mensual de gasto del proveedor de respaldo (de pago), aplicado en servidor."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol
from uuid import uuid4

import psycopg


def inicio_de_mes(ahora: datetime) -> datetime:
    utc = ahora.astimezone(UTC)
    return utc.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


class LibroGasto(Protocol):
    """Registro de gasto mensual. `reservar` es atómico: nunca deja pasar del tope."""

    def gastado_en_mes(self, ahora: datetime) -> Decimal: ...

    def reservar(
        self, *, proveedor: str, monto_usd: Decimal, tope_usd: Decimal, ahora: datetime
    ) -> str | None: ...

    def liquidar(self, reserva_id: str, monto_usd: Decimal) -> None: ...


@dataclass
class _Movimiento:
    proveedor: str
    monto_usd: Decimal
    creado_at: datetime


class LibroGastoEnMemoria:
    def __init__(self) -> None:
        self._movimientos: dict[str, _Movimiento] = {}
        self._lock = threading.Lock()

    def gastado_en_mes(self, ahora: datetime) -> Decimal:
        desde = inicio_de_mes(ahora)
        with self._lock:
            return sum(
                (m.monto_usd for m in self._movimientos.values() if m.creado_at >= desde),
                Decimal(0),
            )

    def reservar(
        self, *, proveedor: str, monto_usd: Decimal, tope_usd: Decimal, ahora: datetime
    ) -> str | None:
        desde = inicio_de_mes(ahora)
        with self._lock:
            gastado = sum(
                (m.monto_usd for m in self._movimientos.values() if m.creado_at >= desde),
                Decimal(0),
            )
            if gastado + monto_usd > tope_usd:
                return None
            reserva_id = str(uuid4())
            self._movimientos[reserva_id] = _Movimiento(proveedor, monto_usd, ahora)
            return reserva_id

    def liquidar(self, reserva_id: str, monto_usd: Decimal) -> None:
        with self._lock:
            movimiento = self._movimientos.get(reserva_id)
            if movimiento is not None:
                movimiento.monto_usd = monto_usd


_LOCK_KEY = 1_402_202_614  # pg_advisory_xact_lock para serializar reservas


class LibroGastoPostgres:
    """Persistencia en `public.maia_uso_llm` (migración 0013)."""

    def __init__(self, database_url: str) -> None:
        self._dsn = database_url

    def gastado_en_mes(self, ahora: datetime) -> Decimal:
        with psycopg.connect(self._dsn, connect_timeout=3) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT COALESCE(SUM(monto_usd), 0) FROM public.maia_uso_llm "
                "WHERE creado_at >= %s",
                (inicio_de_mes(ahora),),
            )
            row = cur.fetchone()
            return Decimal(row[0]) if row else Decimal(0)

    def reservar(
        self, *, proveedor: str, monto_usd: Decimal, tope_usd: Decimal, ahora: datetime
    ) -> str | None:
        with psycopg.connect(self._dsn, connect_timeout=3) as conn, conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(%s)", (_LOCK_KEY,))
            cur.execute(
                """
                INSERT INTO public.maia_uso_llm (proveedor, monto_usd, creado_at)
                SELECT %(proveedor)s, %(monto)s, %(ahora)s
                WHERE (
                    SELECT COALESCE(SUM(monto_usd), 0) FROM public.maia_uso_llm
                    WHERE creado_at >= %(desde)s
                ) + %(monto)s <= %(tope)s
                RETURNING id
                """,
                {
                    "proveedor": proveedor,
                    "monto": monto_usd,
                    "ahora": ahora,
                    "desde": inicio_de_mes(ahora),
                    "tope": tope_usd,
                },
            )
            row = cur.fetchone()
            return str(row[0]) if row else None

    def liquidar(self, reserva_id: str, monto_usd: Decimal) -> None:
        with psycopg.connect(self._dsn, connect_timeout=3) as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE public.maia_uso_llm SET monto_usd = %s, liquidado = true WHERE id = %s",
                (monto_usd, reserva_id),
            )
