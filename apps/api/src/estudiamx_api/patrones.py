from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

AlcancePatron = Literal["tema_razon", "materia_razon"]

INTERVENCIONES_POR_RAZON: dict[str, tuple[str, str]] = {
    "no_sabia_concepto": (
        "ficha_y_prerrequisito",
        "Consulta la Ficha de concepto y repasa el tema prerrequisito antes de volver a practicar.",
    ),
    "error_procedimiento": (
        "paso_a_paso",
        "Resuelve ejercicios paso a paso revisando signos, despejes y unidades en cada paso.",
    ),
    "error_lectura": (
        "micro_recordatorio_lectura",
        "Antes de elegir, subraya qué pide exactamente el enunciado y detecta palabras de negación.",
    ),
    "confusion_opciones": (
        "micro_recordatorio_lectura",
        "Descarta distractores uno por uno contrastando cada inciso contra la condición clave.",
    ),
    "falta_tiempo_atasco": (
        "practica_ritmo",
        "Ejecuta bloques cortos de práctica de ritmo con cronómetro para reducir atascos.",
    ),
}


@dataclass(frozen=True)
class EntradaErrorSnapshot:
    tema_id: UUID
    materia_id: UUID
    razon: str


@dataclass(frozen=True)
class PatronDetectado:
    tema_id: UUID | None
    materia_id: UUID
    razon: str
    alcance: AlcancePatron
    conteo_errores: int
    intervencion_tipo: str
    intervencion_texto: str


def intervencion_para_razon(razon: str) -> tuple[str, str]:
    return INTERVENCIONES_POR_RAZON.get(
        razon,
        ("paso_a_paso", "Refuerza este foco con práctica guiada paso a paso."),
    )


def detectar_patrones_desde_entradas(
    entradas: list[EntradaErrorSnapshot],
) -> list[PatronDetectado]:
    """Detección determinística en ventana de 14–21 días:
    - >=3 entradas con mismo (tema_id, razon) -> alcance 'tema_razon'
    - >=4 entradas con misma (materia_id, razon) -> alcance 'materia_razon'
    """
    por_tema: dict[tuple[UUID, UUID, str], int] = {}
    por_materia: dict[tuple[UUID, str], int] = {}

    for e in entradas:
        if not e.razon:
            continue
        k_tema = (e.tema_id, e.materia_id, e.razon)
        por_tema[k_tema] = por_tema.get(k_tema, 0) + 1
        k_mat = (e.materia_id, e.razon)
        por_materia[k_mat] = por_materia.get(k_mat, 0) + 1

    detectados: list[PatronDetectado] = []
    for (tema_id, materia_id, razon), conteo in sorted(
        por_tema.items(), key=lambda x: (-x[1], str(x[0][0]))
    ):
        if conteo >= 3:
            tipo, texto = intervencion_para_razon(razon)
            detectados.append(
                PatronDetectado(
                    tema_id=tema_id,
                    materia_id=materia_id,
                    razon=razon,
                    alcance="tema_razon",
                    conteo_errores=conteo,
                    intervencion_tipo=tipo,
                    intervencion_texto=texto,
                )
            )

    for (materia_id, razon), conteo in sorted(
        por_materia.items(), key=lambda x: (-x[1], str(x[0][0]))
    ):
        if conteo >= 4:
            tipo, texto = intervencion_para_razon(razon)
            detectados.append(
                PatronDetectado(
                    tema_id=None,
                    materia_id=materia_id,
                    razon=razon,
                    alcance="materia_razon",
                    conteo_errores=conteo,
                    intervencion_tipo=tipo,
                    intervencion_texto=texto,
                )
            )

    return detectados


def evaluar_resolucion_patron(
    *,
    practicas_previas: int,
    precision_practica: float,
    tuvo_atasco: bool,
) -> tuple[int, bool]:
    """Cierre automático a 'resuelto' tras 1–2 prácticas recientes con >=75–80% sin atascos."""
    if precision_practica >= 0.75 and not tuvo_atasco:
        nuevo_conteo = practicas_previas + 1
        resuelto = (precision_practica >= 0.80 and nuevo_conteo >= 1) or nuevo_conteo >= 2
        return nuevo_conteo, resuelto
    return 0, False
