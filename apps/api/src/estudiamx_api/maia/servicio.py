"""Orquestación de mini-hilos de MaIA: local primero, respaldo con tope mensual, SSE < 100 s."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from estudiamx_api.maia.gasto import LibroGasto
from estudiamx_api.maia.hilos import (
    HiloAgotado,
    HiloNoEncontrado,
    RegistroHilos,
    RegistroHilosEnMemoria,
    RegistroHilosPostgres,
    TurnoReservado,
)
from estudiamx_api.maia.prompts import LIMITE_TURNOS, construir_mensajes
from estudiamx_api.maia.proveedores import Fragmento, ProveedorChat, ProveedorNoDisponible, Uso
from estudiamx_api.schemas import SolicitudHiloMaia

logger = logging.getLogger(__name__)

TipoEvento = Literal["inicio", "fragmento", "fin", "no_disponible", "interrumpido"]
MotivoNoDisponible = Literal["sin_proveedor", "tope_mensual", "deshabilitada", "falla_proveedores"]


@dataclass(frozen=True)
class Tarifa:
    usd_por_millon_entrada: Decimal = Decimal(0)
    usd_por_millon_salida: Decimal = Decimal(0)

    def costo(self, uso: Uso) -> Decimal:
        return (
            Decimal(uso.tokens_entrada) * self.usd_por_millon_entrada
            + Decimal(uso.tokens_salida) * self.usd_por_millon_salida
        ) / Decimal(1_000_000)


@dataclass(frozen=True)
class ConfigMaia:
    tope_mensual_usd: Decimal = Decimal(5)
    tarifa_respaldo: Tarifa = field(default_factory=Tarifa)
    timeout_primer_fragmento_s: float = 12.0
    # Cloudflare Tunnel corta a los 100 s: dejamos margen para cerrar el stream limpio.
    plazo_total_s: float = 85.0
    max_tokens_salida: int = 400
    habilitada: bool = True
    # Contexto máximo que cabe en el modelo local (16 GB de VRAM en silver-moose). Si los
    # mensajes lo exceden (p. ej. un PDF de Material personal grande), se usa el respaldo.
    max_tokens_entrada_local: int = 6000


@dataclass(frozen=True)
class EventoMaia:
    tipo: TipoEvento
    datos: dict[str, Any] = field(default_factory=dict)


__all__ = ["HiloAgotado", "HiloNoEncontrado", "TurnoReservado"]


class ConsultaNoPermitida(Exception):
    """La consulta no está permitida en esta vista (p. ej. Reactivo en Simulacro en curso)."""


MENSAJE_SIMULACRO = (
    "Durante un Simulacro en curso MaIA no ayuda con Reactivos. "
    "Podrás preguntar en la revisión al finalizar."
)


def _estimar_tokens(texto: str) -> int:
    return max(1, len(texto) // 3)


class _Plazo(Exception):
    pass


class MaiaService:
    def __init__(
        self,
        *,
        local: ProveedorChat | None,
        respaldo: ProveedorChat | None,
        libro: LibroGasto,
        config: ConfigMaia | None = None,
        reloj: Callable[[], datetime] | None = None,
        hilos: RegistroHilos | None = None,
    ) -> None:
        self._hilos: RegistroHilos = hilos or RegistroHilosEnMemoria()
        self._local = local
        self._respaldo = respaldo
        self._libro = libro
        self._config = config or ConfigMaia()
        self._reloj = reloj or (lambda: datetime.now(tz=UTC))

    @property
    def config(self) -> ConfigMaia:
        return self._config

    @property
    def proveedores(self) -> tuple[str, ...]:
        return tuple(
            nombre
            for nombre, proveedor in (("local", self._local), ("respaldo", self._respaldo))
            if proveedor is not None
        )

    # ------------------------------------------------------------------
    def estado(self) -> tuple[bool, str]:
        if not self._config.habilitada:
            return False, "deshabilitada"
        if self._local is not None:
            return True, "ok"
        if self._respaldo is None:
            return False, "sin_proveedor"
        if self._libro.gastado_en_mes(self._reloj()) >= self._config.tope_mensual_usd:
            return False, "tope_mensual"
        return True, "ok"

    @property
    def hilos(self) -> RegistroHilos:
        return self._hilos

    def abrir_turno(self, aspirante_id: UUID, solicitud: SolicitudHiloMaia) -> TurnoReservado:
        """Reserva en servidor el siguiente turno del mini-hilo. Lanza si la consulta no procede
        (Reactivo en Simulacro, hilo agotado o ajeno) sin llamar al modelo."""
        ctx = solicitud.contexto
        if ctx.tipo in ("reactivo", "reactivo_acierto") and ctx.en_simulacro:
            raise ConsultaNoPermitida(MENSAJE_SIMULACRO)
        return self._hilos.reservar_turno(
            aspirante_id=aspirante_id,
            hilo_id=solicitud.hilo_id,
            tipo=ctx.tipo,
            referencia_id=ctx.referencia_id,
            pregunta=solicitud.pregunta,
            limite=LIMITE_TURNOS[ctx.tipo],
        )

    # ------------------------------------------------------------------
    async def responder(
        self,
        aspirante_id: UUID,
        solicitud: SolicitudHiloMaia,
        reservado: TurnoReservado,
        *,
        documento: str | None = None,
    ) -> AsyncIterator[EventoMaia]:
        texto: list[str] = []
        try:
            async for evento in self._responder(solicitud, reservado, documento=documento):
                if evento.tipo == "fragmento":
                    texto.append(evento.datos["texto"])
                yield evento
        finally:
            respuesta = "".join(texto).strip()
            if respuesta:
                await asyncio.to_thread(
                    self._hilos.registrar_respuesta, aspirante_id, reservado.hilo_id, respuesta[:2000]
                )
            else:
                await asyncio.to_thread(
                    self._hilos.liberar_turno, aspirante_id, reservado.hilo_id
                )

    async def _responder(
        self,
        solicitud: SolicitudHiloMaia,
        reservado: TurnoReservado,
        *,
        documento: str | None = None,
    ) -> AsyncIterator[EventoMaia]:
        turno, limite = reservado.turno, reservado.limite
        yield EventoMaia(
            "inicio",
            {"limite_turnos": limite, "turno": turno, "hilo_id": str(reservado.hilo_id)},
        )

        mensajes = construir_mensajes(solicitud, historial=reservado.historial, documento=documento)
        tokens_entrada = sum(_estimar_tokens(m["content"]) for m in mensajes)
        excede_local = tokens_entrada > self._config.max_tokens_entrada_local
        if excede_local:
            logger.info(
                "MaIA: ~%s tokens exceden la VRAM local (%s); se usa respaldo",
                tokens_entrada,
                self._config.max_tokens_entrada_local,
            )

        disponible, motivo = await asyncio.to_thread(self.estado)
        if not disponible:
            yield _no_disponible(motivo)
            return

        inicio = time.monotonic()
        limite_monotonic = inicio + self._config.plazo_total_s

        if self._local is not None and not excede_local:
            emitido = False
            async for evento in self._transmitir(self._local, mensajes, limite_monotonic):
                if evento is None:
                    break  # falló antes del primer fragmento: usar respaldo
                emitido = True
                yield _con_restantes(evento, "local", turno, limite)
            if emitido:
                return

        if self._respaldo is None:
            yield _no_disponible("falla_proveedores")
            return

        ahora = self._reloj()
        estimado = self._config.tarifa_respaldo.costo(
            Uso(
                tokens_entrada=tokens_entrada,
                tokens_salida=self._config.max_tokens_salida,
            )
        )
        reserva = await asyncio.to_thread(
            self._libro.reservar,
            proveedor=self._respaldo.nombre,
            monto_usd=estimado,
            tope_usd=self._config.tope_mensual_usd,
            ahora=ahora,
        )
        if reserva is None:
            yield _no_disponible("tope_mensual")
            return

        uso_real: list[Uso] = []
        texto_total: list[str] = []
        emitido = False
        try:
            async for evento in self._transmitir(
                self._respaldo, mensajes, limite_monotonic, uso_real, texto_total
            ):
                if evento is None:
                    break
                emitido = True
                yield _con_restantes(evento, "respaldo", turno, limite)
        finally:
            if uso_real:
                costo = self._config.tarifa_respaldo.costo(uso_real[-1])
            elif emitido:
                costo = self._config.tarifa_respaldo.costo(
                    Uso(
                        tokens_entrada=sum(_estimar_tokens(m["content"]) for m in mensajes),
                        tokens_salida=_estimar_tokens("".join(texto_total)),
                    )
                )
            else:
                costo = Decimal(0)
            self._libro.liquidar(reserva, costo)

        if not emitido:
            yield _no_disponible("falla_proveedores")

    # ------------------------------------------------------------------
    async def _transmitir(
        self,
        proveedor: ProveedorChat,
        mensajes: list[dict[str, str]],
        limite_monotonic: float,
        uso_real: list[Uso] | None = None,
        texto_total: list[str] | None = None,
    ) -> AsyncIterator[EventoMaia | None]:
        """Emite `None` si el proveedor falla antes del primer fragmento (permite fallback)."""
        iterador = proveedor.transmitir(mensajes, max_tokens=self._config.max_tokens_salida)
        it = iterador.__aiter__()
        hubo_texto = False
        try:
            while True:
                restante = limite_monotonic - time.monotonic()
                if not hubo_texto:
                    restante = min(restante, self._config.timeout_primer_fragmento_s)
                try:
                    fragmento: Fragmento = await _siguiente(it, restante)
                except StopAsyncIteration:
                    break
                except _Plazo:
                    if not hubo_texto:
                        logger.warning("MaIA: %s sin primer fragmento a tiempo", proveedor.nombre)
                        yield None
                        return
                    yield EventoMaia("fin", {"truncado": True})
                    return
                except (ProveedorNoDisponible, OSError) as exc:
                    logger.warning("MaIA: %s falló: %s", proveedor.nombre, exc)
                    if not hubo_texto:
                        yield None
                        return
                    yield EventoMaia(
                        "interrumpido",
                        {"mensaje": "La respuesta de MaIA se interrumpió. Intenta de nuevo."},
                    )
                    return
                if fragmento.uso is not None and uso_real is not None:
                    uso_real.append(fragmento.uso)
                if fragmento.texto:
                    hubo_texto = True
                    if texto_total is not None:
                        texto_total.append(fragmento.texto)
                    yield EventoMaia("fragmento", {"texto": fragmento.texto})
            if not hubo_texto:
                yield None
                return
            yield EventoMaia("fin", {"truncado": False})
        finally:
            cerrar = getattr(it, "aclose", None)
            if cerrar is not None:
                with contextlib.suppress(RuntimeError, ProveedorNoDisponible, OSError):
                    await cerrar()


async def _siguiente(it: AsyncIterator[Fragmento], timeout_s: float) -> Fragmento:
    if timeout_s <= 0:
        raise _Plazo()
    try:
        return await asyncio.wait_for(it.__anext__(), timeout=timeout_s)
    except TimeoutError as exc:
        raise _Plazo() from exc


def _con_restantes(evento: EventoMaia, proveedor: str, turno: int, limite: int) -> EventoMaia:
    if evento.tipo != "fin":
        return evento
    return EventoMaia(
        "fin",
        {**evento.datos, "proveedor": proveedor, "turnos_restantes": max(0, limite - turno)},
    )


_MENSAJES_NO_DISPONIBLE = {
    "sin_proveedor": "MaIA no está disponible por ahora.",
    "deshabilitada": "MaIA no está disponible por ahora.",
    "tope_mensual": "MaIA no está disponible por ahora: se alcanzó el límite de uso del mes.",
    "falla_proveedores": "MaIA no está disponible por ahora. Intenta más tarde.",
}


def _no_disponible(motivo: str) -> EventoMaia:
    return EventoMaia(
        "no_disponible",
        {
            "motivo": motivo,
            "mensaje": _MENSAJES_NO_DISPONIBLE.get(motivo, _MENSAJES_NO_DISPONIBLE["sin_proveedor"])
            + " Puedes seguir estudiando sin interrupciones.",
        },
    )


def crear_servicio_maia(settings: Any) -> MaiaService:
    """Construye MaiaService desde `Settings` (variables MAIA_* documentadas en .env.example)."""
    from estudiamx_api.maia.gasto import LibroGastoEnMemoria, LibroGastoPostgres
    from estudiamx_api.maia.proveedores import ProveedorOpenAICompatible

    local = None
    if settings.maia_local_base_url:
        local = ProveedorOpenAICompatible(
            nombre="local",
            base_url=settings.maia_local_base_url,
            modelo=settings.maia_local_model,
            api_key=settings.maia_local_api_key,
            reasoning_effort=settings.maia_local_reasoning_effort,
        )
    respaldo = None
    if settings.maia_fallback_base_url and settings.maia_fallback_api_key:
        respaldo = ProveedorOpenAICompatible(
            nombre="respaldo",
            base_url=settings.maia_fallback_base_url,
            modelo=settings.maia_fallback_model,
            api_key=settings.maia_fallback_api_key,
        )
    libro: LibroGasto = (
        LibroGastoPostgres(settings.database_url)
        if settings.database_url
        else LibroGastoEnMemoria()
    )
    hilos: RegistroHilos = (
        RegistroHilosPostgres(settings.database_url)
        if settings.database_url
        else RegistroHilosEnMemoria()
    )
    return MaiaService(
        local=local,
        respaldo=respaldo,
        libro=libro,
        hilos=hilos,
        config=ConfigMaia(
            tope_mensual_usd=Decimal(settings.maia_tope_mensual_usd),
            tarifa_respaldo=Tarifa(
                usd_por_millon_entrada=Decimal(settings.maia_fallback_usd_por_millon_entrada),
                usd_por_millon_salida=Decimal(settings.maia_fallback_usd_por_millon_salida),
            ),
            timeout_primer_fragmento_s=settings.maia_timeout_primer_fragmento_s,
            plazo_total_s=settings.maia_plazo_total_s,
            max_tokens_salida=settings.maia_max_tokens_salida,
            habilitada=settings.maia_habilitada,
            max_tokens_entrada_local=settings.maia_local_max_tokens_entrada,
        ),
    )
