"""Registro en servidor de los mini-hilos de MaIA (turnos e historial).

El cliente solo envía `hilo_id` y la pregunta nueva: el límite de turnos y el historial que
llega al modelo salen de aquí, nunca de lo que el cliente diga.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID, uuid4

import psycopg
from psycopg.types.json import Jsonb

from estudiamx_api.schemas import TurnoMaia


class HiloAgotado(Exception):
    """El mini-hilo ya usó todos sus turnos (3–5 según el contexto)."""


class HiloNoEncontrado(Exception):
    """El `hilo_id` no existe, es de otro Aspirante o pertenece a otra vista."""


@dataclass(frozen=True)
class TurnoReservado:
    hilo_id: UUID
    historial: tuple[TurnoMaia, ...]
    turno: int
    limite: int


_MENSAJE_AGOTADO = (
    "Este mini-hilo llegó a su límite de {limite} preguntas. "
    "Abre uno nuevo desde la vista si necesitas otra duda."
)


def _reservar(
    turnos: list[dict[str, str]], pregunta: str, limite: int
) -> tuple[tuple[TurnoMaia, ...], int]:
    usados = sum(1 for t in turnos if t.get("rol") == "aspirante")
    if usados >= limite:
        raise HiloAgotado(_MENSAJE_AGOTADO.format(limite=limite))
    historial = tuple(TurnoMaia(rol=t["rol"], texto=t["texto"]) for t in turnos)  # type: ignore[arg-type]
    turnos.append({"rol": "aspirante", "texto": pregunta})
    return historial, usados + 1


def _liberar(turnos: list[dict[str, str]]) -> None:
    if turnos and turnos[-1].get("rol") == "aspirante":
        turnos.pop()


class RegistroHilos(Protocol):
    def reservar_turno(
        self,
        *,
        aspirante_id: UUID,
        hilo_id: UUID | None,
        tipo: str,
        referencia_id: str | None,
        pregunta: str,
        limite: int,
    ) -> TurnoReservado:
        """Anota la pregunta como turno del Aspirante (atómico) y devuelve el historial previo."""
        ...

    def registrar_respuesta(self, aspirante_id: UUID, hilo_id: UUID, texto: str) -> None: ...

    def liberar_turno(self, aspirante_id: UUID, hilo_id: UUID) -> None:
        """Devuelve el turno si MaIA no alcanzó a responder (no se cobra al Aspirante)."""
        ...

    def olvidar_referencia(self, aspirante_id: UUID, tipo: str, referencia_id: str) -> None:
        """Borra los hilos anclados a algo que ya no existe (p. ej. un PDF borrado)."""
        ...


@dataclass
class _HiloMemoria:
    aspirante_id: UUID
    tipo: str
    referencia_id: str | None
    turnos: list[dict[str, str]] = field(default_factory=list)


class RegistroHilosEnMemoria:
    def __init__(self) -> None:
        self._hilos: dict[UUID, _HiloMemoria] = {}
        self._lock = threading.Lock()

    def reservar_turno(
        self,
        *,
        aspirante_id: UUID,
        hilo_id: UUID | None,
        tipo: str,
        referencia_id: str | None,
        pregunta: str,
        limite: int,
    ) -> TurnoReservado:
        with self._lock:
            if hilo_id is None:
                hilo_id = uuid4()
                hilo = _HiloMemoria(aspirante_id, tipo, referencia_id)
                self._hilos[hilo_id] = hilo
            else:
                hilo = self._hilos.get(hilo_id)  # type: ignore[assignment]
                if (
                    hilo is None
                    or hilo.aspirante_id != aspirante_id
                    or hilo.tipo != tipo
                    or hilo.referencia_id != referencia_id
                ):
                    raise HiloNoEncontrado("Este mini-hilo no existe en esta vista.")
            historial, turno = _reservar(hilo.turnos, pregunta, limite)
            return TurnoReservado(hilo_id, historial, turno, limite)

    def _hilo(self, aspirante_id: UUID, hilo_id: UUID) -> _HiloMemoria | None:
        hilo = self._hilos.get(hilo_id)
        return hilo if hilo is not None and hilo.aspirante_id == aspirante_id else None

    def registrar_respuesta(self, aspirante_id: UUID, hilo_id: UUID, texto: str) -> None:
        with self._lock:
            hilo = self._hilo(aspirante_id, hilo_id)
            if hilo is not None:
                hilo.turnos.append({"rol": "maia", "texto": texto})

    def liberar_turno(self, aspirante_id: UUID, hilo_id: UUID) -> None:
        with self._lock:
            hilo = self._hilo(aspirante_id, hilo_id)
            if hilo is not None:
                _liberar(hilo.turnos)

    def olvidar_referencia(self, aspirante_id: UUID, tipo: str, referencia_id: str) -> None:
        with self._lock:
            for hilo_id, hilo in list(self._hilos.items()):
                if (hilo.aspirante_id, hilo.tipo, hilo.referencia_id) == (
                    aspirante_id,
                    tipo,
                    referencia_id,
                ):
                    del self._hilos[hilo_id]


class RegistroHilosPostgres:
    """Persistencia en `public.maia_hilos` (migración 0015)."""

    def __init__(self, database_url: str) -> None:
        self._dsn = database_url

    def _conectar(self) -> psycopg.Connection:
        return psycopg.connect(self._dsn, connect_timeout=3)

    def reservar_turno(
        self,
        *,
        aspirante_id: UUID,
        hilo_id: UUID | None,
        tipo: str,
        referencia_id: str | None,
        pregunta: str,
        limite: int,
    ) -> TurnoReservado:
        with self._conectar() as conn, conn.cursor() as cur:
            if hilo_id is None:
                turnos: list[dict[str, str]] = []
                historial, turno = _reservar(turnos, pregunta, limite)
                cur.execute(
                    """
                    INSERT INTO public.maia_hilos (aspirante_id, tipo, referencia_id, turnos)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id
                    """,
                    (aspirante_id, tipo, referencia_id, Jsonb(turnos)),
                )
                return TurnoReservado(cur.fetchone()[0], historial, turno, limite)

            cur.execute(
                """
                SELECT turnos FROM public.maia_hilos
                WHERE id = %s AND aspirante_id = %s AND tipo = %s
                  AND referencia_id IS NOT DISTINCT FROM %s
                FOR UPDATE
                """,
                (hilo_id, aspirante_id, tipo, referencia_id),
            )
            row = cur.fetchone()
            if row is None:
                raise HiloNoEncontrado("Este mini-hilo no existe en esta vista.")
            turnos = list(row[0] or [])
            historial, turno = _reservar(turnos, pregunta, limite)
            cur.execute(
                "UPDATE public.maia_hilos SET turnos = %s, actualizado_at = now() WHERE id = %s",
                (Jsonb(turnos), hilo_id),
            )
            return TurnoReservado(hilo_id, historial, turno, limite)

    def registrar_respuesta(self, aspirante_id: UUID, hilo_id: UUID, texto: str) -> None:
        with self._conectar() as conn:
            conn.execute(
                """
                UPDATE public.maia_hilos
                SET turnos = turnos || %s, actualizado_at = now()
                WHERE id = %s AND aspirante_id = %s
                """,
                (Jsonb([{"rol": "maia", "texto": texto}]), hilo_id, aspirante_id),
            )

    def liberar_turno(self, aspirante_id: UUID, hilo_id: UUID) -> None:
        with self._conectar() as conn:
            conn.execute(
                """
                UPDATE public.maia_hilos
                SET turnos = turnos - (jsonb_array_length(turnos) - 1), actualizado_at = now()
                WHERE id = %s AND aspirante_id = %s
                  AND turnos -> -1 ->> 'rol' = 'aspirante'
                """,
                (hilo_id, aspirante_id),
            )

    def olvidar_referencia(self, aspirante_id: UUID, tipo: str, referencia_id: str) -> None:
        with self._conectar() as conn:
            conn.execute(
                "DELETE FROM public.maia_hilos WHERE aspirante_id = %s AND tipo = %s "
                "AND referencia_id = %s",
                (aspirante_id, tipo, referencia_id),
            )
