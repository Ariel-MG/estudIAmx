from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ResultadoPonderacion:
    puntaje_examen: float
    puntaje_final: float
    cumple_promedio_minimo: bool
    # False cuando la regla pide promedio de bachillerato y el Aspirante no lo dio:
    # entonces se muestra solo el puntaje del examen, sin ponderar.
    ponderacion_aplicada: bool = True


def calcular_puntaje_ponderado(
    *,
    aciertos: int,
    total_reactivos: int,
    reglas_ponderacion: dict[str, Any],
    promedio_bachillerato: float | None = None,
) -> ResultadoPonderacion:
    """Calcula el puntaje final a partir de la configuración JSONB del Examen de admisión.

    Soporta reglas configurables sin lógica hardcodeada por institución:
    - `aciertos_directos`: escala 0–100 proporcional a `aciertos / total_reactivos`.
    - `ponderado_bachillerato`: combina `peso_examen` y `peso_promedio` (ej. 0.70 / 0.30)
      y valida `promedio_minimo` (ej. 7.0 en escala 0–10).
    """
    if total_reactivos <= 0:
        raise ValueError("total_reactivos debe ser mayor que cero.")
    if aciertos < 0 or aciertos > total_reactivos:
        raise ValueError("aciertos debe estar entre 0 y total_reactivos.")

    puntaje_examen = (aciertos / total_reactivos) * 100.0
    tipo = str(reglas_ponderacion.get("tipo", "aciertos_directos"))

    if tipo == "ponderado_bachillerato":
        peso_examen = float(reglas_ponderacion.get("peso_examen", 0.70))
        peso_promedio = float(reglas_ponderacion.get("peso_promedio", 0.30))
        promedio_minimo = float(reglas_ponderacion.get("promedio_minimo", 0.0))

        if promedio_bachillerato is None:
            return ResultadoPonderacion(
                puntaje_examen=round(puntaje_examen, 2),
                puntaje_final=round(puntaje_examen, 2),
                cumple_promedio_minimo=False,
                ponderacion_aplicada=False,
            )

        cumple = promedio_bachillerato >= promedio_minimo
        puntaje_promedio = (promedio_bachillerato / 10.0) * 100.0
        puntaje_final = (puntaje_examen * peso_examen) + (puntaje_promedio * peso_promedio)
        return ResultadoPonderacion(
            puntaje_examen=round(puntaje_examen, 2),
            puntaje_final=round(puntaje_final, 2),
            cumple_promedio_minimo=cumple,
        )

    return ResultadoPonderacion(
        puntaje_examen=round(puntaje_examen, 2),
        puntaje_final=round(puntaje_examen, 2),
        cumple_promedio_minimo=True,
    )
