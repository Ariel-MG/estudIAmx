from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

TemaPreferido = Literal["claro", "oscuro"]
DatabaseHealthStatus = Literal["ok", "error", "unconfigured"]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"] = "ok"
    database: DatabaseHealthStatus = "unconfigured"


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


class InstitucionOut(BaseModel):
    id: UUID
    slug: str
    nombre: str
    nombre_corto: str
    descripcion: str


class AreaDivisionOut(BaseModel):
    id: UUID
    institucion_id: UUID
    slug: str
    nombre: str
    descripcion: str


class CarreraOut(BaseModel):
    id: UUID
    area_id: UUID
    slug: str
    nombre: str
    examen_id: UUID
    nota_admision: str | None = None


class SeccionMateriaOut(BaseModel):
    materia_id: UUID
    materia_nombre: str
    num_reactivos: int
    peso_porcentaje: float


class SeccionTeoricaOut(BaseModel):
    id: UUID
    nombre: str
    orden: int
    materias: list[SeccionMateriaOut]


class ComponentePracticoOut(BaseModel):
    id: UUID
    nombre: str
    descripcion: str
    obligatorio: bool


class ExamenDetalleOut(BaseModel):
    id: UUID
    nombre: str
    institucion_nombre: str
    area_nombre: str
    carrera_nombre: str
    num_incisos: int
    duracion_minutos: int
    total_reactivos: int
    reglas_ponderacion: dict[str, Any]
    secciones_teoricas: list[SeccionTeoricaOut]
    componentes_practicos: list[ComponentePracticoOut]


class TemaTaxonomiaOut(BaseModel):
    id: UUID
    slug: str
    nombre: str
    prerrequisito_ids: list[str]


class MateriaTaxonomiaOut(BaseModel):
    id: UUID
    slug: str
    nombre: str
    examenes_que_la_comparten: list[str]
    temas: list[TemaTaxonomiaOut]
