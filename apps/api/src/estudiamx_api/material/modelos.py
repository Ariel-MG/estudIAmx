"""Entidades de Material personal. Todo registro lleva su `aspirante_id` (aislamiento estricto)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

EstadoMaterial = Literal["procesando", "listo", "error"]


def ahora_utc() -> datetime:
    return datetime.now(tz=UTC)


@dataclass
class Material:
    id: UUID
    aspirante_id: UUID
    nombre_archivo: str
    ruta_storage: str
    tamano_bytes: int
    estado: EstadoMaterial = "procesando"
    paginas: int | None = None
    fragmentos: int = 0
    tokens_estimados: int = 0
    error: str | None = None
    creado_at: datetime = field(default_factory=ahora_utc)
    procesado_at: datetime | None = None


@dataclass(frozen=True)
class FragmentoMaterial:
    orden: int
    pagina: int
    texto: str
    tokens_estimados: int
