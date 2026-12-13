from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class EvaluacionBrecha:
    brecha_critica: bool
    resumen_honesto: str
    punto_control_sugerido_fecha: date | None


def calcular_dominio_tema(aciertos_totales: int, intentos_totales: int) -> float:
    if intentos_totales <= 0:
        return 0.0
    ratio = max(0.0, min(1.0, aciertos_totales / intentos_totales))
    return round(ratio, 3)


def evaluar_brecha_objetivo(
    *,
    carrera_nombre: str,
    institucion_nombre: str,
    dominio_promedio: float,
    semanas_restantes: int,
    es_principal: bool,
    hoy: date,
) -> EvaluacionBrecha:
    """Evalúa con evidencia directa si existe brecha crítica en un Objetivo de admisión.

    Brecha crítica: nivel inicial muy bajo (<0.45) combinado con tiempo ajustado (<=24 semanas)
    o peso alto de objetivo Principal con dominio <0.40.
    """
    porcentaje = round(dominio_promedio * 100)
    brecha_critica = (dominio_promedio < 0.45 and semanas_restantes <= 24) or (
        es_principal and dominio_promedio < 0.40
    )

    if brecha_critica:
        fecha_sugerida = hoy + timedelta(weeks=5)
        resumen = (
            f"Tu dominio inicial en {carrera_nombre} ({institucion_nombre}) es de {porcentaje}% "
            f"con {semanas_restantes} semanas disponibles. Hay una brecha crítica: conviene agendar "
            f"un Punto de control en 5 semanas para reevaluar con evidencia real."
        )
        return EvaluacionBrecha(
            brecha_critica=True,
            resumen_honesto=resumen,
            punto_control_sugerido_fecha=fecha_sugerida,
        )

    if dominio_promedio < 0.70:
        resumen = (
            f"Dominio inicial de {porcentaje}% en {carrera_nombre} ({institucion_nombre}) con "
            f"{semanas_restantes} semanas restantes. La meta es alcanzable reforzando primero los "
            f"Temas con menor dominio en tu Plan de estudio."
        )
    else:
        resumen = (
            f"Partes con base sólida ({porcentaje}%) para {carrera_nombre} ({institucion_nombre}) "
            f"con {semanas_restantes} semanas disponibles. Mantén el ritmo y prioriza velocidad."
        )

    return EvaluacionBrecha(
        brecha_critica=False,
        resumen_honesto=resumen,
        punto_control_sugerido_fecha=None,
    )
