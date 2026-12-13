from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

TemaPreferido = Literal["claro", "oscuro"]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class AspiranteProfile(BaseModel):
    aspirante_id: UUID
    email: str
    nombre: str | None = None
    tema_preferido: TemaPreferido = "claro"
    rol: str = "aspirante"


class AspiranteUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, max_length=120)
    tema_preferido: TemaPreferido | None = None
