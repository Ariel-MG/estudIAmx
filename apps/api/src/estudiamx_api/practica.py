from __future__ import annotations

from collections.abc import Callable, Sequence
from uuid import UUID


def normalizar_enunciado(enunciado_md: str) -> str:
    """Normaliza espacios y mayúsculas para detectar enunciados idénticos."""
    return " ".join(enunciado_md.strip().lower().split())


def seleccionar_reactivos_sin_repeticion[T](
    candidatos: Sequence[T],
    *,
    limite: int,
    enunciado_of: Callable[[T], str],
    grupo_of: Callable[[T], UUID | str | None],
    slug_of: Callable[[T], str],
    es_variacion_of: Callable[[T], bool],
    orden_secundario_of: Callable[[T], int] | None = None,
) -> list[T]:
    """Selecciona hasta `limite` reactivos determinísticamente sin repetir enunciados.

    1. Prioriza reactivos base sobre variaciones, banco propio no `sim-*` sobre copias
       `sim-*`, orden secundario (p. ej. orden de Tema en Diagnóstico) y slug.
    2. Nunca incluye dos reactivos con el mismo enunciado normalizado (aunque tengan
       distinto `id` o `grupo_variacion_id` por institución).
    3. Selecciona por rondas (máximo uno por `grupo_variacion_id` por ronda) para
       evitar variaciones consecutivas del mismo concepto cuando hay variedad.
    """
    if limite <= 0 or not candidatos:
        return []

    def sort_key(item: T) -> tuple[bool, bool, int, str]:
        slug = slug_of(item)
        return (
            es_variacion_of(item),
            slug.startswith("sim-"),
            orden_secundario_of(item) if orden_secundario_of is not None else 0,
            slug,
        )

    ordenados = sorted(candidatos, key=sort_key)

    # Deduplicación estricta por enunciado normalizado conservando el mejor candidato.
    unicos: list[T] = []
    enunciados_vistos: set[str] = set()
    for item in ordenados:
        clave = normalizar_enunciado(enunciado_of(item))
        if clave in enunciados_vistos:
            continue
        enunciados_vistos.add(clave)
        unicos.append(item)

    seleccionados: list[T] = []
    pendientes = unicos
    while pendientes and len(seleccionados) < limite:
        grupos_en_ronda: set[UUID | str] = set()
        siguiente_ronda: list[T] = []
        for item in pendientes:
            if len(seleccionados) >= limite:
                break
            grupo = grupo_of(item)
            if grupo is None or grupo not in grupos_en_ronda:
                seleccionados.append(item)
                if grupo is not None:
                    grupos_en_ronda.add(grupo)
            else:
                siguiente_ronda.append(item)
        pendientes = siguiente_ronda

    return seleccionados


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


def normalizar_opcion_elegida(opcion: str | None) -> str | None:
    """Normaliza el inciso elegido a mayúsculas o devuelve None cuando es 'No sé'."""
    if opcion is None:
        return None
    limpia = opcion.strip().upper()
    return limpia or None


def razon_automatica_error(*, opcion_elegida: str | None, atasco_tiempo: bool) -> str | None:
    """Devuelve la razón pre-etiquetada para una Entrada de error en Práctica o Repaso diferido."""
    if opcion_elegida is None:
        return "no_sabia_concepto"
    if atasco_tiempo:
        return "falta_tiempo_atasco"
    return None
