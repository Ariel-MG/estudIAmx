from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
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
    fallo_at: datetime | None = None


# (alcance, tema_id | None, materia_id, razon) -> resuelto_at del último patrón resuelto
ClavePatron = tuple[str, UUID | None, UUID, str]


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
    *,
    resueltos: Mapping[ClavePatron, datetime] | None = None,
) -> list[PatronDetectado]:
    """Detección determinística en ventana de 14–21 días:
    - >=3 entradas con mismo (tema_id, razon) -> alcance 'tema_razon'
    - >=4 entradas con misma (materia_id, razon) repartidas en >=2 Temas -> 'materia_razon'
      (4 errores de un solo Tema ya los cubre su patrón de Tema: no se duplica intervención)

    `resueltos`: si un patrón con esa clave ya se resolvió, solo cuentan para reactivarlo las
    entradas falladas DESPUÉS de su resolución.
    """
    resueltos = resueltos or {}
    por_tema: dict[tuple[UUID, UUID, str], int] = {}
    por_materia: dict[tuple[UUID, str], list[UUID]] = {}

    def cuenta(clave: ClavePatron, e: EntradaErrorSnapshot) -> bool:
        resuelto_at = resueltos.get(clave)
        return resuelto_at is None or (e.fallo_at is not None and e.fallo_at > resuelto_at)

    for e in entradas:
        if not e.razon:
            continue
        if cuenta(("tema_razon", e.tema_id, e.materia_id, e.razon), e):
            k_tema = (e.tema_id, e.materia_id, e.razon)
            por_tema[k_tema] = por_tema.get(k_tema, 0) + 1
        if cuenta(("materia_razon", None, e.materia_id, e.razon), e):
            por_materia.setdefault((e.materia_id, e.razon), []).append(e.tema_id)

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

    for (materia_id, razon), temas in sorted(
        por_materia.items(), key=lambda x: (-len(x[1]), str(x[0][0]))
    ):
        if len(temas) >= 4 and len(set(temas)) >= 2:
            tipo, texto = intervencion_para_razon(razon)
            detectados.append(
                PatronDetectado(
                    tema_id=None,
                    materia_id=materia_id,
                    razon=razon,
                    alcance="materia_razon",
                    conteo_errores=len(temas),
                    intervencion_tipo=tipo,
                    intervencion_texto=texto,
                )
            )

    return detectados


def _lista(nombres: Sequence[str], maximo: int = 3) -> str:
    unicos = list(dict.fromkeys(nombres))
    texto = ", ".join(unicos[:maximo])
    return texto + (f" y {len(unicos) - maximo} más" if len(unicos) > maximo else "")


def resumir_micro_ajuste(
    *, antes: Sequence[str], despues: Sequence[str], temas_con_patron: Sequence[str]
) -> list[str]:
    """Resumen de 2–3 líneas con los cambios REALES del micro-ajuste semanal."""
    entran = [t for t in despues if t not in set(antes)]
    salen = [t for t in antes if t not in set(despues)]
    lineas: list[str] = []
    if entran or salen:
        partes = []
        if entran:
            partes.append(f"Entran a tu semana: {_lista(entran)}.")
        if salen:
            partes.append(f"Salen: {_lista(salen)}.")
        lineas.append(" ".join(partes))
    else:
        lineas.append("Tu semana se mantiene: no hubo cambios de Temas.")
    if temas_con_patron:
        lineas.append(
            f"Se mantiene prioridad en Temas con Patrón de fallo activo: {_lista(temas_con_patron)}."
        )
    if len(lineas) < 2:
        lineas.append(
            f"{len(despues)} bloques planeados según tu Dominio, prerrequisitos y rotación espaciada."
        )
    return lineas[:3]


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
