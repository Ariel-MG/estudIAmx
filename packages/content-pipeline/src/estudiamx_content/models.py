"""Modelos de dominio del pipeline offline de contenido verificado."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

ClaveOpcion = Literal["A", "B", "C", "D", "E"]
EstimuloTipo = Literal["ninguno", "latex", "svg", "imagen_curada"]
EstadoReactivo = Literal["borrador", "publicado", "cuarentena"]
EstadoFicha = Literal["borrador", "publicada", "cuarentena"]
TipoVerificacionSympy = Literal[
    "algebraico",
    "numerico",
    "ecuacion",
    "derivada",
    "integral",
    "fisica",
    "quimica",
]


class OpcionReactivo(BaseModel):
    clave: ClaveOpcion
    texto_md: str = Field(min_length=1)
    explicacion_md: str = Field(min_length=1)


class SympyCheckSpec(BaseModel):
    tipo: TipoVerificacionSympy
    expresion_correcta: str = Field(min_length=1)
    opciones_expresiones: dict[ClaveOpcion, str] = Field(min_length=4)
    variable: str = "x"
    expresion_fuente: str | None = None
    limites_integracion: tuple[str, str] | None = None
    tolerancia: float = 1e-9


class ReactivoDraft(BaseModel):
    slug: str = Field(min_length=3)
    tema_slug: str = Field(min_length=3)
    examen_slug: str = Field(min_length=3)
    concepto_clave: str = Field(min_length=3)
    es_variacion: bool = False
    enunciado_md: str = Field(min_length=10)
    estimulo_tipo: EstimuloTipo = "ninguno"
    estimulo_contenido: str | None = None
    opciones: list[OpcionReactivo] = Field(min_length=4, max_length=5)
    respuesta_correcta: ClaveOpcion
    desarrollo_paso_a_paso_md: str = Field(min_length=10)
    tiempo_objetivo_seg: int = Field(gt=0)
    origen: Literal["propio_verificado"] = "propio_verificado"
    estado: EstadoReactivo = "borrador"
    modelo_generador: str = "gemini-2.5-pro"
    sympy_spec: SympyCheckSpec | None = None
    verificacion_metadata: dict[str, Any] = Field(default_factory=dict)


class FichaConcepto(BaseModel):
    tema_slug: str = Field(min_length=3)
    titulo: str = Field(min_length=5)
    idea_central: str = Field(min_length=20)
    desarrollo_md: str = Field(min_length=100)
    formula_latex: str | None = None
    ejemplo_resuelto_md: str = Field(min_length=40)
    error_tipico: str = Field(min_length=20)
    palabras_aprox: int = Field(gt=0)
    estado: EstadoFicha = "publicada"

    def contar_palabras(self) -> int:
        bloques = [
            self.titulo,
            self.idea_central,
            self.desarrollo_md,
            self.ejemplo_resuelto_md,
            self.error_tipico,
        ]
        return sum(len(b.split()) for b in bloques)


class Layer1Result(BaseModel):
    aplica: bool
    aprobado: bool
    valor_calculado: str | None = None
    errores: list[str] = Field(default_factory=list)
    motivo: str = "ok"


class Layer2Result(BaseModel):
    aprobado: bool
    modelo_generador: str
    familia_generador: str
    modelo_auditor: str
    familia_auditor: str
    errores: list[str] = Field(default_factory=list)


class Layer3Result(BaseModel):
    aprobado: bool
    revisor: str
    en_cuarentena: bool = False
    notas: str = ""
