from __future__ import annotations


def es_atasco_tiempo(
    *,
    es_correcto: bool,
    tiempo_activo_seg: int,
    tiempo_objetivo_seg: int,
) -> bool:
    """Marca atasco de tiempo si acierta pero excede >=2x el tiempo objetivo del Reactivo."""
    if not es_correcto or tiempo_objetivo_seg <= 0:
        return False
    return tiempo_activo_seg >= (2 * tiempo_objetivo_seg)


def actualizar_dominio_con_intento(
    *,
    dominio_actual: float,
    intentos_previos: int,
    es_correcto: bool,
    atasco_tiempo: bool,
) -> float:
    """Actualiza el Dominio de tema por precisión, velocidad y recencia (0.000..1.000).

    - Acierto ágil aporta señal 1.0.
    - Acierto con atasco de tiempo atenúa la señal a 0.65.
    - Fallo aporta señal 0.0.
    """
    if es_correcto:
        senal = 0.65 if atasco_tiempo else 1.0
    else:
        senal = 0.0

    alpha = 1.0 / (intentos_previos + 1) if intentos_previos < 3 else 0.35
    nuevo = ((1.0 - alpha) * dominio_actual) + (alpha * senal)
    return round(max(0.0, min(1.0, nuevo)), 3)


def estilo_etiqueta_examen(institucion_nombre_corto: str) -> str:
    return f"Estilo {institucion_nombre_corto}"
