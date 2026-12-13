from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

HorizonteTipo = Literal["largo", "estandar", "corto"]
PrioridadTipo = Literal["principal", "secundario"]
TipoRanura = Literal["corta", "larga"]
TipoBloque = Literal[
    "componente_practico",
    "practica_tema",
    "repaso_errores",
    "tema_nuevo",
    "simulacro",
]
NivelAutopercepcion = Literal["fuerte", "regular", "en_cero"]

_NIVEL_PESO: dict[str, int] = {
    "en_cero": 0,
    "regular": 1,
    "fuerte": 2,
}


@dataclass(frozen=True)
class TemaPlanInput:
    tema_id: UUID
    nombre: str
    orden: int


@dataclass(frozen=True)
class MateriaPlanInput:
    materia_id: UUID
    nombre: str
    temas: list[TemaPlanInput]


@dataclass(frozen=True)
class ComponentePracticoPlanInput:
    componente_practico_id: UUID
    nombre: str
    descripcion: str


@dataclass(frozen=True)
class ObjetivoPlanInput:
    objetivo_id: UUID
    carrera_id: UUID
    carrera_nombre: str
    institucion_nombre: str
    prioridad: PrioridadTipo
    fecha_examen: date | None
    materias: list[MateriaPlanInput]
    componentes_practicos: list[ComponentePracticoPlanInput]


@dataclass(frozen=True)
class DisponibilidadSlot:
    dia_semana: int  # 0=Lunes .. 6=Domingo
    tipo_ranura: TipoRanura
    duracion_minutos: int
    cantidad_ranuras: int


@dataclass(frozen=True)
class FasePlan:
    nombre: str
    fecha_inicio: date
    fecha_fin: date
    porcentaje: int
    semanas: int
    descripcion: str
    simulacro_pulso_cada_semanas: int | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "nombre": self.nombre,
            "fecha_inicio": self.fecha_inicio.isoformat(),
            "fecha_fin": self.fecha_fin.isoformat(),
            "porcentaje": self.porcentaje,
            "semanas": self.semanas,
            "descripcion": self.descripcion,
            "simulacro_pulso_cada_semanas": self.simulacro_pulso_cada_semanas,
        }


@dataclass(frozen=True)
class RepartoObjetivos:
    porcentaje_principal: int
    porcentaje_secundario: int
    materias_compartidas: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "porcentaje_principal": self.porcentaje_principal,
            "porcentaje_secundario": self.porcentaje_secundario,
            "materias_compartidas": self.materias_compartidas,
        }


@dataclass(frozen=True)
class BloquePlaneado:
    fecha: date
    dia_semana: int
    orden: int
    tipo: TipoBloque
    protegido: bool
    duracion_minutos: int
    objetivo_id: UUID | None
    materia_id: UUID | None
    tema_id: UUID | None
    componente_practico_id: UUID | None
    titulo: str
    subtitulo: str | None


@dataclass(frozen=True)
class PlanGenerado:
    fecha_inicio: date
    fecha_primer_examen: date
    horizonte_tipo: HorizonteTipo
    fases: list[FasePlan]
    reparto_objetivos: RepartoObjetivos
    semana_inicio: date
    resumen_ajuste: str
    bloques: list[BloquePlaneado]


def _build_contiguous_fases(
    fecha_inicio: date,
    specs: list[tuple[str, int, str, int | None]],
) -> list[FasePlan]:
    total_semanas = sum(s for _, s, _, _ in specs)
    fases: list[FasePlan] = []
    cursor = fecha_inicio
    accumulated_pct = 0

    for idx, (nombre, semanas, descripcion, pulso) in enumerate(specs):
        if idx == len(specs) - 1:
            pct = max(1, 100 - accumulated_pct)
        else:
            pct = max(1, round((semanas / total_semanas) * 100))
            accumulated_pct += pct
        fin = cursor + timedelta(days=(semanas * 7) - 1)
        fases.append(
            FasePlan(
                nombre=nombre,
                fecha_inicio=cursor,
                fecha_fin=fin,
                porcentaje=pct,
                semanas=semanas,
                descripcion=descripcion,
                simulacro_pulso_cada_semanas=pulso,
            )
        )
        cursor = fin + timedelta(days=1)

    return fases


def calcular_fases(
    fecha_inicio: date,
    fecha_primer_examen: date,
) -> tuple[HorizonteTipo, list[FasePlan]]:
    dias = max(7, (fecha_primer_examen - fecha_inicio).days)
    total_semanas = max(3, math.ceil(dias / 7))

    if total_semanas > 26:
        # Horizonte largo (>6 meses): acotar últimas dos fases a 11 semanas (dentro de 10–12)
        simulacros_sem = 7
        afinacion_sem = 4
        restantes = total_semanas - (simulacros_sem + afinacion_sem)
        cimientos_sem = max(1, round(restantes * (4 / 7)))
        refuerzo_sem = max(1, restantes - cimientos_sem)
        return "largo", _build_contiguous_fases(
            fecha_inicio,
            [
                (
                    "Cimientos",
                    cimientos_sem,
                    "Construcción ordenada de bases por Materia y Tema canónico.",
                    None,
                ),
                (
                    "Refuerzo dirigido",
                    refuerzo_sem,
                    "Cierre de brechas y consolidación con simulacros de pulso periódicos.",
                    7,
                ),
                (
                    "Simulacros por Institución",
                    simulacros_sem,
                    "Simulacros completos cronometrados por Institución en las últimas 11 semanas.",
                    None,
                ),
                (
                    "Afinación final",
                    afinacion_sem,
                    "Repaso selectivo del Cuaderno de errores y ritmo de examen.",
                    None,
                ),
            ],
        )

    if total_semanas < 8:
        # Horizonte corto (<8 semanas): fusionar Cimientos + Refuerzo dirigido
        afinacion_sem = 1
        simulacros_sem = max(1, round(total_semanas * 0.20))
        intensivo_sem = max(1, total_semanas - simulacros_sem - afinacion_sem)
        return "corto", _build_contiguous_fases(
            fecha_inicio,
            [
                (
                    "Refuerzo intensivo",
                    intensivo_sem,
                    "Fusión de Cimientos y Refuerzo enfocada en los Temas de mayor rentabilidad.",
                    None,
                ),
                (
                    "Simulacros por Institución",
                    simulacros_sem,
                    "Simulacros cronometrados por Institución para calibrar velocidad.",
                    None,
                ),
                (
                    "Afinación final",
                    afinacion_sem,
                    "Ajuste fino sobre errores recurrentes antes del examen.",
                    None,
                ),
            ],
        )

    # Horizonte estándar (8–26 semanas): 4 Fases canónicas ~40/30/20/10
    cimientos_sem = max(1, round(total_semanas * 0.40))
    refuerzo_sem = max(1, round(total_semanas * 0.30))
    simulacros_sem = max(1, round(total_semanas * 0.20))
    afinacion_sem = max(1, total_semanas - cimientos_sem - refuerzo_sem - simulacros_sem)
    return "estandar", _build_contiguous_fases(
        fecha_inicio,
        [
            (
                "Cimientos",
                cimientos_sem,
                "Dominio progresivo de Temas troncales y prerrequisitos.",
                None,
            ),
            (
                "Refuerzo dirigido",
                refuerzo_sem,
                "Práctica focalizada en Materias débiles y cierre de Patrones de fallo.",
                None,
            ),
            (
                "Simulacros por Institución",
                simulacros_sem,
                "Simulacros completos en formato oficial por Institución.",
                None,
            ),
            (
                "Afinación final",
                afinacion_sem,
                "Repaso de alta precisión y cierre de Entradas de error pendientes.",
                None,
            ),
        ],
    )


def calcular_reparto_objetivos(objetivos: list[ObjetivoPlanInput]) -> RepartoObjetivos:
    principales = [o for o in objetivos if o.prioridad == "principal"]
    secundarios = [o for o in objetivos if o.prioridad == "secundario"]

    # Detectar Materias canónicas compartidas entre >=2 objetivos
    materia_counts: dict[UUID, tuple[str, int]] = {}
    for obj in objetivos:
        seen_in_obj: set[UUID] = set()
        for mat in obj.materias:
            if mat.materia_id in seen_in_obj:
                continue
            seen_in_obj.add(mat.materia_id)
            prev_name, prev_cnt = materia_counts.get(mat.materia_id, (mat.nombre, 0))
            materia_counts[mat.materia_id] = (prev_name, prev_cnt + 1)

    compartidas = sorted(
        nombre for _, (nombre, cnt) in materia_counts.items() if cnt >= 2
    )

    if not principales or not secundarios:
        return RepartoObjetivos(
            porcentaje_principal=100,
            porcentaje_secundario=0,
            materias_compartidas=compartidas,
        )

    mat_ids_principales = {m.materia_id for o in principales for m in o.materias}
    mat_ids_sec_exclusivas = {
        m.materia_id
        for o in secundarios
        for m in o.materias
        if m.materia_id not in mat_ids_principales
    }
    if not mat_ids_sec_exclusivas and not any(o.componentes_practicos for o in secundarios):
        return RepartoObjetivos(
            porcentaje_principal=100,
            porcentaje_secundario=0,
            materias_compartidas=compartidas,
        )

    return RepartoObjetivos(
        porcentaje_principal=75,
        porcentaje_secundario=25,
        materias_compartidas=compartidas,
    )


@dataclass(frozen=True)
class _CandidatoTema:
    objetivo_id: UUID
    institucion_nombre: str
    materia_id: UUID
    materia_nombre: str
    tema_id: UUID | None
    tema_nombre: str
    es_proximo: bool
    prioridad_nivel: float
    tema_orden: int


def _build_topic_queue(
    objetivos: list[ObjetivoPlanInput],
    autopercepcion: dict[UUID, NivelAutopercepcion],
    *,
    hoy: date,
    dominio_temas: dict[UUID, float] | None = None,
    prerrequisitos_por_tema: dict[UUID, list[UUID]] | None = None,
) -> list[_CandidatoTema]:
    principales = [o for o in objetivos if o.prioridad == "principal"] or objetivos
    secundarios = [o for o in objetivos if o.prioridad == "secundario"] if any(
        o.prioridad == "principal" for o in objetivos
    ) else []

    mat_ids_principales = {m.materia_id for o in principales for m in o.materias}
    dom_map = dominio_temas or {}
    prereq_map = prerrequisitos_por_tema or {}

    def is_locked_by_prereq(tema_id: UUID) -> bool:
        """Candado de prerrequisitos: retiene Temas dependientes cuyo prerrequisito tiene dominio < 0.50."""
        prereqs = prereq_map.get(tema_id, [])
        if not prereqs:
            return False
        return any(dom_map.get(pid, 0.0) < 0.50 for pid in prereqs)

    def is_imminent(obj: ObjetivoPlanInput) -> bool:
        if obj.fecha_examen is None:
            return False
        delta = (obj.fecha_examen - hoy).days
        return 0 < delta <= 28

    def collect(objs: list[ObjetivoPlanInput], exclude_mats: set[UUID]) -> list[_CandidatoTema]:
        items: list[_CandidatoTema] = []
        seen_keys: set[tuple[UUID, UUID | None]] = set()
        for obj in objs:
            proximo = is_imminent(obj)
            for mat in obj.materias:
                if mat.materia_id in exclude_mats:
                    continue
                base_peso = float(_NIVEL_PESO.get(autopercepcion.get(mat.materia_id, "regular"), 1))
                if mat.temas:
                    for tema in sorted(mat.temas, key=lambda t: (t.orden, t.nombre)):
                        if is_locked_by_prereq(tema.tema_id):
                            continue
                        key = (mat.materia_id, tema.tema_id)
                        if key in seen_keys:
                            continue
                        seen_keys.add(key)
                        nivel_val = (
                            dom_map[tema.tema_id] * 2.0
                            if tema.tema_id in dom_map
                            else base_peso
                        )
                        items.append(
                            _CandidatoTema(
                                objetivo_id=obj.objetivo_id,
                                institucion_nombre=obj.institucion_nombre,
                                materia_id=mat.materia_id,
                                materia_nombre=mat.nombre,
                                tema_id=tema.tema_id,
                                tema_nombre=tema.nombre,
                                es_proximo=proximo,
                                prioridad_nivel=nivel_val,
                                tema_orden=tema.orden,
                            )
                        )
                else:
                    key = (mat.materia_id, None)
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                    items.append(
                        _CandidatoTema(
                            objetivo_id=obj.objetivo_id,
                            institucion_nombre=obj.institucion_nombre,
                            materia_id=mat.materia_id,
                            materia_nombre=mat.nombre,
                            tema_id=None,
                            tema_nombre=mat.nombre,
                            es_proximo=proximo,
                            prioridad_nivel=base_peso,
                            tema_orden=1,
                        )
                    )
        items.sort(
            key=lambda c: (
                0 if c.es_proximo else 1,
                c.prioridad_nivel,
                c.tema_orden,
                c.materia_nombre,
                c.tema_nombre,
            )
        )
        return items

    pool_principal = collect(principales, set())
    pool_secundario = collect(secundarios, mat_ids_principales)

    # Sesgo de cercanía: cualquier objetivo con examen en <=28 días sube al frente
    proximos_sec = [c for c in pool_secundario if c.es_proximo]
    resto_sec = [c for c in pool_secundario if not c.es_proximo]
    proximos_pri = [c for c in pool_principal if c.es_proximo]
    resto_pri = [c for c in pool_principal if not c.es_proximo]

    urgentes = sorted(
        proximos_pri + proximos_sec,
        key=lambda c: (c.prioridad_nivel, c.tema_orden, c.materia_nombre, c.tema_nombre),
    )

    if not resto_sec:
        return urgentes + resto_pri
    if not resto_pri:
        return urgentes + resto_sec

    # Intercalado determinístico 3:1 (75% Principal / 25% Secundario exclusivo)
    merged: list[_CandidatoTema] = list(urgentes)
    i, j = 0, 0
    while i < len(resto_pri) or j < len(resto_sec):
        for _ in range(3):
            if i < len(resto_pri):
                merged.append(resto_pri[i])
                i += 1
        if j < len(resto_sec):
            merged.append(resto_sec[j])
            j += 1
    return merged


def generar_plan_y_calendario(
    *,
    hoy: date,
    objetivos: list[ObjetivoPlanInput],
    disponibilidad: list[DisponibilidadSlot],
    cuota_practica_semanal_min: int,
    autopercepcion: dict[UUID, NivelAutopercepcion],
    dominio_temas: dict[UUID, float] | None = None,
    prerrequisitos_por_tema: dict[UUID, list[UUID]] | None = None,
    temas_estancados: set[UUID] | None = None,
    arranque_ligero: bool = False,
) -> PlanGenerado:
    if not objetivos:
        raise ValueError("Se requiere al menos un Objetivo de admisión activo para generar un Plan.")

    fechas_validas = [o.fecha_examen for o in objetivos if o.fecha_examen is not None]
    fecha_primer_examen = min(fechas_validas) if fechas_validas else hoy + timedelta(weeks=20)
    if fecha_primer_examen <= hoy:
        fecha_primer_examen = hoy + timedelta(weeks=4)

    horizonte_tipo, fases = calcular_fases(hoy, fecha_primer_examen)
    reparto = calcular_reparto_objetivos(objetivos)

    semana_inicio = hoy - timedelta(days=hoy.weekday())

    # Expandir ranuras concretas de la semana (o agenda ligera por defecto si no configuró ranuras)
    effective_slots = [s for s in disponibilidad if s.cantidad_ranuras > 0]
    if not effective_slots:
        effective_slots = [
            DisponibilidadSlot(dia_semana=d, tipo_ranura="corta", duracion_minutos=25, cantidad_ranuras=1)
            for d in range(5)
        ] + [
            DisponibilidadSlot(dia_semana=5, tipo_ranura="larga", duracion_minutos=60, cantidad_ranuras=1)
        ]

    # Lista mutable de ranuras disponibles: (dia_semana, tipo_ranura, duracion_minutos)
    expanded_slots: list[tuple[int, TipoRanura, int]] = []
    for slot in sorted(effective_slots, key=lambda s: (s.dia_semana, 0 if s.tipo_ranura == "larga" else 1)):
        for _ in range(slot.cantidad_ranuras):
            expanded_slots.append((slot.dia_semana, slot.tipo_ranura, slot.duracion_minutos))

    raw_bloques: list[tuple[int, int, BloquePlaneado]] = []

    # 1. PRIORIDAD ESTRICTA 1: Componentes prácticos protegidos (nunca desplazados por teoría)
    practicos_pool: list[tuple[ObjetivoPlanInput, ComponentePracticoPlanInput]] = [
        (obj, cp) for obj in objetivos for cp in obj.componentes_practicos
    ]
    used_slot_indices: set[int] = set()

    if cuota_practica_semanal_min > 0 and practicos_pool:
        minutos_asignados = 0
        cp_idx = 0
        # Preferir ranuras largas primero, luego cortas
        candidate_indices = [
            idx for idx, (_, tipo, _) in enumerate(expanded_slots) if tipo == "larga"
        ] + [
            idx for idx, (_, tipo, _) in enumerate(expanded_slots) if tipo == "corta"
        ]

        for slot_idx in candidate_indices:
            if minutos_asignados >= cuota_practica_semanal_min:
                break
            dia, _, duracion = expanded_slots[slot_idx]
            obj, cp = practicos_pool[cp_idx % len(practicos_pool)]
            cp_idx += 1
            used_slot_indices.add(slot_idx)
            minutos_asignados += duracion
            raw_bloques.append(
                (
                    dia,
                    0,
                    BloquePlaneado(
                        fecha=semana_inicio + timedelta(days=dia),
                        dia_semana=dia,
                        orden=0,
                        tipo="componente_practico",
                        protegido=True,
                        duracion_minutos=duracion,
                        objetivo_id=obj.objetivo_id,
                        materia_id=None,
                        tema_id=None,
                        componente_practico_id=cp.componente_practico_id,
                        titulo=cp.nombre,
                        subtitulo=f"{obj.institucion_nombre} · Componente práctico protegido",
                    ),
                )
            )

        # Si la cuota práctica supera las ranuras disponibles, crear bloque(s) protegido(s)
        fallback_dia = 5  # Sábado
        while minutos_asignados < cuota_practica_semanal_min:
            restante = min(90, cuota_practica_semanal_min - minutos_asignados)
            obj, cp = practicos_pool[cp_idx % len(practicos_pool)]
            cp_idx += 1
            minutos_asignados += restante
            raw_bloques.append(
                (
                    fallback_dia,
                    0,
                    BloquePlaneado(
                        fecha=semana_inicio + timedelta(days=fallback_dia),
                        dia_semana=fallback_dia,
                        orden=0,
                        tipo="componente_practico",
                        protegido=True,
                        duracion_minutos=restante,
                        objetivo_id=obj.objetivo_id,
                        materia_id=None,
                        tema_id=None,
                        componente_practico_id=cp.componente_practico_id,
                        titulo=cp.nombre,
                        subtitulo=f"{obj.institucion_nombre} · Componente práctico protegido",
                    ),
                )
            )
            fallback_dia = (fallback_dia + 1) % 7

    topic_queue = _build_topic_queue(
        objetivos,
        autopercepcion,
        hoy=hoy,
        dominio_temas=dominio_temas,
        prerrequisitos_por_tema=prerrequisitos_por_tema,
    )
    estancados_set = temas_estancados or set()
    ultimo_dia_tema: dict[UUID, int] = {}

    def pick_candidate(start_cursor: int, dia: int, *, prefer_short_only: bool) -> tuple[_CandidatoTema | None, int]:
        if not topic_queue:
            return None, start_cursor
        n = len(topic_queue)
        for offset in range(n):
            cand = topic_queue[(start_cursor + offset) % n]
            tid = cand.tema_id
            if tid is not None and tid in estancados_set:
                # Rotación espaciada anti-agotamiento: dosis cortas y mínimo 2 días entre apariciones
                if not prefer_short_only:
                    continue
                prev_day = ultimo_dia_tema.get(tid)
                if prev_day is not None and abs(dia - prev_day) < 2:
                    continue
            if tid is not None:
                ultimo_dia_tema[tid] = dia
            return cand, start_cursor + offset + 1
        # Fallback si todos están estancados: devolver el siguiente disponible
        cand = topic_queue[start_cursor % n]
        if cand.tema_id is not None:
            ultimo_dia_tema[cand.tema_id] = dia
        return cand, start_cursor + 1

    dias_arranque_ligero: set[date] = (
        {hoy, hoy + timedelta(days=1), hoy + timedelta(days=2)} if arranque_ligero else set()
    )
    teoricos_por_fecha: dict[date, int] = {}

    # 2. PRIORIDAD 2: Ranuras cortas (20–30 min) exclusivamente para practica_tema o repaso_errores
    short_indices = [
        idx
        for idx, (_, tipo, _) in enumerate(expanded_slots)
        if idx not in used_slot_indices and tipo == "corta"
    ]
    short_cursor = 0
    for idx in short_indices:
        dia, _, duracion = expanded_slots[idx]
        fecha_bloque = semana_inicio + timedelta(days=dia)
        if fecha_bloque in dias_arranque_ligero and teoricos_por_fecha.get(fecha_bloque, 0) >= 1:
            continue
        used_slot_indices.add(idx)
        teoricos_por_fecha[fecha_bloque] = teoricos_por_fecha.get(fecha_bloque, 0) + 1
        cand, short_cursor = pick_candidate(short_cursor, dia, prefer_short_only=True)
        if cand is not None:
            raw_bloques.append(
                (
                    dia,
                    1,
                    BloquePlaneado(
                        fecha=fecha_bloque,
                        dia_semana=dia,
                        orden=0,
                        tipo="practica_tema",
                        protegido=False,
                        duracion_minutos=duracion,
                        objetivo_id=cand.objetivo_id,
                        materia_id=cand.materia_id,
                        tema_id=cand.tema_id,
                        componente_practico_id=None,
                        titulo=f"Práctica: {cand.tema_nombre}",
                        subtitulo=f"{cand.materia_nombre} · {cand.institucion_nombre}",
                    ),
                )
            )
        else:
            raw_bloques.append(
                (
                    dia,
                    1,
                    BloquePlaneado(
                        fecha=fecha_bloque,
                        dia_semana=dia,
                        orden=0,
                        tipo="repaso_errores",
                        protegido=False,
                        duracion_minutos=duracion,
                        objetivo_id=objetivos[0].objetivo_id,
                        materia_id=None,
                        tema_id=None,
                        componente_practico_id=None,
                        titulo="Repaso rápido del Cuaderno de errores",
                        subtitulo="Hueco corto de repaso",
                    ),
                )
            )

    # 3. PRIORIDAD 3: Ranuras largas (45–90 min) para tema_nuevo (en_cero > regular > fuerte) y simulacro
    long_indices = [
        idx
        for idx, (_, tipo, _) in enumerate(expanded_slots)
        if idx not in used_slot_indices and tipo == "larga"
    ]
    long_cursor = 0
    for idx in long_indices:
        dia, _, duracion = expanded_slots[idx]
        fecha_bloque = semana_inicio + timedelta(days=dia)
        if fecha_bloque in dias_arranque_ligero and teoricos_por_fecha.get(fecha_bloque, 0) >= 1:
            continue
        used_slot_indices.add(idx)
        teoricos_por_fecha[fecha_bloque] = teoricos_por_fecha.get(fecha_bloque, 0) + 1
        cand, long_cursor = pick_candidate(long_cursor, dia, prefer_short_only=False)
        if cand is not None:
            raw_bloques.append(
                (
                    dia,
                    2,
                    BloquePlaneado(
                        fecha=fecha_bloque,
                        dia_semana=dia,
                        orden=0,
                        tipo="tema_nuevo",
                        protegido=False,
                        duracion_minutos=duracion,
                        objetivo_id=cand.objetivo_id,
                        materia_id=cand.materia_id,
                        tema_id=cand.tema_id,
                        componente_practico_id=None,
                        titulo=cand.tema_nombre,
                        subtitulo=f"{cand.materia_nombre} · Tema nuevo / refuerzo",
                    ),
                )
            )

    # Ordenar por día y prioridad (protegidos primero) y asignar orden correlativo por día
    raw_bloques.sort(key=lambda item: (item[0], item[1]))
    orden_por_dia: dict[int, int] = {}
    bloques_finales: list[BloquePlaneado] = []
    for dia, _, bloque in raw_bloques:
        orden = orden_por_dia.get(dia, 0)
        orden_por_dia[dia] = orden + 1
        bloques_finales.append(
            BloquePlaneado(
                fecha=bloque.fecha,
                dia_semana=bloque.dia_semana,
                orden=orden,
                tipo=bloque.tipo,
                protegido=bloque.protegido,
                duracion_minutos=bloque.duracion_minutos,
                objetivo_id=bloque.objetivo_id,
                materia_id=bloque.materia_id,
                tema_id=bloque.tema_id,
                componente_practico_id=bloque.componente_practico_id,
                titulo=bloque.titulo,
                subtitulo=bloque.subtitulo,
            )
        )

    fase_actual = fases[0].nombre
    if arranque_ligero:
        resumen = (
            "Calendario recalculado desde hoy con arranque ligero de 3 días. "
            "Sin deudas acumuladas."
        )
    else:
        resumen = (
            f"Plan preliminar en fase {fase_actual} ({horizonte_tipo}): "
            f"{len(bloques_finales)} bloques asignados para esta semana."
        )

    return PlanGenerado(
        fecha_inicio=hoy,
        fecha_primer_examen=fecha_primer_examen,
        horizonte_tipo=horizonte_tipo,
        fases=fases,
        reparto_objetivos=reparto,
        semana_inicio=semana_inicio,
        resumen_ajuste=resumen,
        bloques=bloques_finales,
    )
