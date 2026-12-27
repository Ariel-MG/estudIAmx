from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

OpcionElegida = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2)]

TemaPreferido = Literal["claro", "oscuro"]
DatabaseHealthStatus = Literal["ok", "error", "unconfigured"]
PrioridadObjetivo = Literal["principal", "secundario"]
EstadoObjetivo = Literal["activo", "pausado", "presentado", "retirado"]
TipoRanura = Literal["corta", "larga"]
NivelAutopercepcion = Literal["fuerte", "regular", "en_cero"]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"] = "ok"
    database: DatabaseHealthStatus = "unconfigured"


class AspiranteProfile(BaseModel):
    aspirante_id: UUID
    email: str
    nombre: str | None = None
    tema_preferido: TemaPreferido = "claro"
    rol: str = "aspirante"
    entrevista_completada: bool = False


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
    descripcion: str | None = None
    materias: list[SeccionMateriaOut]


class GuiaPracticaOut(BaseModel):
    entregable: str
    acciones_bloque: list[str] = Field(default_factory=list)
    criterios_basicos: list[str] = Field(default_factory=list)
    nota_convocatoria: str | None = None


def parse_guia_practica(raw: Any) -> GuiaPracticaOut | None:
    """Convierte un jsonb de guia_practica en GuiaPracticaOut o None si está vacío."""
    if not isinstance(raw, dict) or not raw:
        return None
    entregable = str(raw.get("entregable") or "").strip()
    acciones = [str(item).strip() for item in (raw.get("acciones_bloque") or []) if str(item).strip()]
    criterios = [str(item).strip() for item in (raw.get("criterios_basicos") or []) if str(item).strip()]
    nota_raw = raw.get("nota_convocatoria")
    nota = str(nota_raw).strip() if nota_raw is not None and str(nota_raw).strip() else None
    if not entregable and not acciones and not criterios and not nota:
        return None
    return GuiaPracticaOut(
        entregable=entregable,
        acciones_bloque=acciones,
        criterios_basicos=criterios,
        nota_convocatoria=nota,
    )


class ComponentePracticoOut(BaseModel):
    id: UUID
    nombre: str
    descripcion: str
    obligatorio: bool
    guia_practica: GuiaPracticaOut | None = None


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


class ObjetivoAdmisionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    carrera_id: UUID
    prioridad: PrioridadObjetivo
    estado: EstadoObjetivo = "activo"
    ventana_inicio: date | None = None
    ventana_fin: date | None = None
    fecha_examen_estimada: date | None = None


class DisponibilidadInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dia_semana: int = Field(ge=0, le=6)
    tipo_ranura: TipoRanura
    duracion_minutos: int
    cantidad_ranuras: int = Field(default=1, ge=0, le=12)

    @model_validator(mode="after")
    def validate_duracion_por_tipo(self) -> DisponibilidadInput:
        if self.tipo_ranura == "corta" and not (20 <= self.duracion_minutos <= 30):
            raise ValueError("Las ranuras cortas deben durar entre 20 y 30 minutos.")
        if self.tipo_ranura == "larga" and not (45 <= self.duracion_minutos <= 90):
            raise ValueError("Las ranuras largas deben durar entre 45 y 90 minutos.")
        return self


class AutopercepcionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    materia_id: UUID
    nivel: NivelAutopercepcion


class EntrevistaUpsertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cuota_practica_semanal_min: int = Field(default=0, ge=0, le=2400)
    promedio_bachillerato: float | None = Field(default=None, ge=6.0, le=10.0)
    contexto_abierto: str | None = Field(default=None, max_length=2000)
    objetivos: list[ObjetivoAdmisionInput]
    disponibilidad: list[DisponibilidadInput] = Field(default_factory=list)
    autopercepcion: list[AutopercepcionInput] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_objetivos(self) -> EntrevistaUpsertRequest:
        activos = [obj for obj in self.objetivos if obj.estado == "activo"]
        if not activos:
            raise ValueError("Debes registrar al menos un Objetivo de admisión activo.")
        seen: set[UUID] = set()
        for obj in self.objetivos:
            if obj.carrera_id in seen:
                raise ValueError("No puedes repetir la misma Carrera en tus Objetivos de admisión.")
            seen.add(obj.carrera_id)
        return self


class ObjetivoAdmisionOut(BaseModel):
    id: UUID
    carrera_id: UUID
    carrera_nombre: str
    institucion_nombre: str
    area_nombre: str
    prioridad: PrioridadObjetivo
    estado: EstadoObjetivo
    ventana_inicio: date | None = None
    ventana_fin: date | None = None
    fecha_examen_estimada: date | None = None
    componentes_practicos: list[ComponentePracticoOut] = Field(default_factory=list)


class DisponibilidadOut(BaseModel):
    dia_semana: int
    tipo_ranura: TipoRanura
    duracion_minutos: int
    cantidad_ranuras: int


class AutopercepcionOut(BaseModel):
    materia_id: UUID
    materia_nombre: str
    nivel: NivelAutopercepcion


class EntrevistaResponse(BaseModel):
    completada: bool = False
    cuota_practica_semanal_min: int = 0
    promedio_bachillerato: float | None = None
    contexto_abierto: str | None = None
    tiene_componentes_practicos: bool = False
    componentes_practicos: list[ComponentePracticoOut] = Field(default_factory=list)
    objetivos: list[ObjetivoAdmisionOut] = Field(default_factory=list)
    disponibilidad: list[DisponibilidadOut] = Field(default_factory=list)
    autopercepcion: list[AutopercepcionOut] = Field(default_factory=list)


EstadoPlan = Literal["preliminar", "calibrado", "archivado"]
HorizonteTipo = Literal["largo", "estandar", "corto"]
TipoBloqueEstudio = Literal[
    "componente_practico",
    "practica_tema",
    "repaso_errores",
    "tema_nuevo",
    "simulacro",
]
EstadoBloqueEstudio = Literal["planeado", "completado", "omitido"]


class FasePlanOut(BaseModel):
    nombre: str
    fecha_inicio: date
    fecha_fin: date
    porcentaje: int
    semanas: int
    descripcion: str
    simulacro_pulso_cada_semanas: int | None = None


class RepartoObjetivosOut(BaseModel):
    porcentaje_principal: int
    porcentaje_secundario: int
    materias_compartidas: list[str]


class PlanEstudioOut(BaseModel):
    id: UUID
    estado: EstadoPlan
    fecha_inicio: date
    fecha_primer_examen: date
    horizonte_tipo: HorizonteTipo
    fases: list[FasePlanOut]
    reparto_objetivos: RepartoObjetivosOut


class BloqueEstudioOut(BaseModel):
    id: UUID
    fecha: date
    dia_semana: int
    orden: int
    tipo: TipoBloqueEstudio
    protegido: bool
    duracion_minutos: int
    estado: EstadoBloqueEstudio
    objetivo_id: UUID | None = None
    materia_id: UUID | None = None
    tema_id: UUID | None = None
    componente_practico_id: UUID | None = None
    titulo: str
    subtitulo: str | None = None
    componente_practico_descripcion: str | None = None
    guia_practica: GuiaPracticaOut | None = None


class CalendarioSemanalOut(BaseModel):
    id: UUID
    semana_inicio: date
    resumen_ajuste: str | None = None
    bloques: list[BloqueEstudioOut]


class PlanConCalendarioResponse(BaseModel):
    plan: PlanEstudioOut
    calendario: CalendarioSemanalOut


# ---------------------------------------------------------------------------
# Ticket 06: Interacción de calendario, sesiones, anti-deuda y cierre objetivo
# ---------------------------------------------------------------------------
TipoSesionEstudio = Literal["practica", "componente_practico", "repaso_errores", "libre"]
DecisionPuntoControl = Literal[
    "mantener_igual",
    "reasignar_horas",
    "bajar_a_secundario",
    "pausar_o_retirar",
]


class MoverBloqueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha_destino: date
    dia_semana_destino: int = Field(ge=0, le=6)
    intercambiar_con_bloque_id: UUID | None = None


class CompletarBloqueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    duracion_real_minutos: int | None = Field(default=None, ge=1, le=480)
    notas: str | None = Field(default=None, max_length=500)


class SesionEstudioOut(BaseModel):
    id: UUID
    bloque_id: UUID | None = None
    tema_id: UUID | None = None
    componente_practico_id: UUID | None = None
    tipo: TipoSesionEstudio
    duracion_real_minutos: int
    notas: str | None = None
    completada_at: datetime


class CompletarBloqueResponse(BaseModel):
    bloque: BloqueEstudioOut
    sesion: SesionEstudioOut


class SesionLibreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tema_id: UUID
    duracion_real_minutos: int = Field(ge=1, le=480)
    marcar_bloque_id: UUID | None = None


class SesionLibreResponse(BaseModel):
    sesion: SesionEstudioOut
    bloque_coincidente_sugerido: BloqueEstudioOut | None = None
    bloque_marcado: BloqueEstudioOut | None = None


class FechaReferenciaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha_referencia: date | None = None


class AntiDeudaResponse(BaseModel):
    bloques_omitidos: int
    pausa_larga_detectada: bool
    dias_sin_actividad: int
    calendario: CalendarioSemanalOut


class RecalcularPausaResponse(BaseModel):
    plan: PlanEstudioOut
    calendario: CalendarioSemanalOut
    arranque_ligero: bool = True


class PresentarObjetivoResponse(BaseModel):
    plan: PlanEstudioOut | None = None
    calendario: CalendarioSemanalOut | None = None
    objetivos: list[ObjetivoAdmisionOut]


# ---------------------------------------------------------------------------
# Ticket 08: Diagnóstico fraccionado y Puntos de control
# ---------------------------------------------------------------------------
class PuntoControlOut(BaseModel):
    id: UUID
    objetivo_id: UUID
    carrera_nombre: str
    institucion_nombre: str
    fecha_programada: date
    estado: Literal["pendiente", "resuelto"]
    decision: DecisionPuntoControl | None = None
    resumen_evidencia: dict[str, Any] = Field(default_factory=dict)
    resuelto_at: datetime | None = None


class MateriaDiagnosticoOut(BaseModel):
    materia_id: UUID
    materia_nombre: str
    examenes_que_la_comparten: list[str]
    estado: Literal["pendiente", "en_curso", "completado"]
    reactivos_disponibles: int
    dominio_promedio: float | None = None
    ultimo_bloque_id: UUID | None = None


class ReporteObjetivoOut(BaseModel):
    objetivo_id: UUID
    carrera_nombre: str
    institucion_nombre: str
    completo: bool
    brecha_critica: bool
    dominio_promedio: float
    semanas_restantes: int
    resumen_honesto: str
    punto_control_sugerido_fecha: date | None = None
    punto_control: PuntoControlOut | None = None


class DiagnosticoResumenResponse(BaseModel):
    materias: list[MateriaDiagnosticoOut]
    reportes_objetivos: list[ReporteObjetivoOut]
    puntos_control: list[PuntoControlOut]


class OpcionDiagnosticoOut(BaseModel):
    clave: str
    texto_md: str


class ReactivoDiagnosticoOut(BaseModel):
    id: UUID
    tema_id: UUID
    tema_nombre: str
    examen_referencia_nombre: str
    num_incisos: int
    enunciado_md: str
    estimulo_tipo: str
    estimulo_contenido: str | None = None
    opciones: list[OpcionDiagnosticoOut]


class IniciarDiagnosticoResponse(BaseModel):
    diagnostico_bloque_id: UUID
    materia_id: UUID
    materia_nombre: str
    reactivos: list[ReactivoDiagnosticoOut]


class RespuestaDiagnosticoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reactivo_id: UUID
    opcion_elegida: str | None = None
    saltado: bool = False
    tiempo_seg: int = Field(default=0, ge=0, le=3600)


class CompletarDiagnosticoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    respuestas: list[RespuestaDiagnosticoInput] = Field(min_length=1)


class TemaDiagnosticoResultadoOut(BaseModel):
    tema_id: UUID
    tema_nombre: str
    dominio_nuevo: float
    aciertos: int
    total: int


class CompletarDiagnosticoResponse(BaseModel):
    diagnostico_bloque_id: UUID
    total: int
    aciertos: int
    saltados: int
    tiempo_total_seg: int
    resumen_temas: list[TemaDiagnosticoResultadoOut]
    reporte_objetivo: ReporteObjetivoOut | None = None


class CrearPuntoControlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objetivo_id: UUID
    fecha_programada: date


class ResolverPuntoControlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: DecisionPuntoControl


class ResolverPuntoControlResponse(BaseModel):
    punto_control: PuntoControlOut
    plan: PlanEstudioOut | None = None
    calendario: CalendarioSemanalOut | None = None


# ---------------------------------------------------------------------------
# Ticket 09: Modo foco de Práctica, Ficha de concepto y cuarentena
# ---------------------------------------------------------------------------
class FichaConceptoOut(BaseModel):
    id: UUID
    tema_id: UUID
    tema_nombre: str
    titulo: str
    idea_central: str
    desarrollo_md: str
    formula_latex: str | None = None
    ejemplo_resuelto_md: str
    error_tipico: str
    palabras_aprox: int


class IniciarPracticaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tema_id: UUID
    bloque_id: UUID | None = None
    limite: int = Field(default=6, ge=1, le=20)


class ReactivoPracticaOut(BaseModel):
    id: UUID
    tema_id: UUID
    examen_referencia_nombre: str
    estilo_etiqueta: str
    num_incisos: int
    tiempo_objetivo_seg: int
    enunciado_md: str
    estimulo_tipo: str
    estimulo_contenido: str | None = None
    opciones: list[OpcionDiagnosticoOut]


class IniciarPracticaResponse(BaseModel):
    practica_sesion_id: UUID
    tema_id: UUID
    tema_nombre: str
    bloque_id: UUID | None = None
    ficha_disponible: bool
    reactivos: list[ReactivoPracticaOut]


class IntentoPracticaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_intento_id: UUID
    reactivo_id: UUID
    opcion_elegida: OpcionElegida | None = None
    tiempo_activo_seg: int = Field(default=0, ge=0, le=3600)


class IntentoPracticaResponse(BaseModel):
    intento_id: UUID
    client_intento_id: UUID
    ya_registrado: bool
    es_correcto: bool
    atasco_tiempo: bool
    respuesta_correcta: str
    explicacion_elegida_md: str
    explicacion_correcta_md: str
    desarrollo_paso_a_paso_md: str
    dominio_tema_actualizado: float
    entrada_error_id: UUID | None = None


class IntentoSincronizacionItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    practica_sesion_id: UUID | None = None
    client_intento_id: UUID
    reactivo_id: UUID
    opcion_elegida: OpcionElegida | None = None
    tiempo_activo_seg: int = Field(default=0, ge=0, le=3600)


class SincronizarIntentosRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intentos: list[IntentoSincronizacionItem] = Field(min_length=1, max_length=100)


class SincronizarIntentosResponse(BaseModel):
    sincronizados: int
    duplicados_omitidos: int
    resultados: list[IntentoPracticaResponse]


class CerrarPracticaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    completada: bool = True


class CerrarPracticaResponse(BaseModel):
    practica_sesion_id: UUID
    estado: Literal["completada", "cerrada_parcial"]
    intentos_guardados: int
    bloque_completado: bool = False


class ReportarReactivoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    motivo: str = Field(min_length=3, max_length=500)


class ReportarReactivoResponse(BaseModel):
    reporte_id: UUID
    reactivo_id: UUID
    estado_reactivo: Literal["cuarentena"] = "cuarentena"


# ---------------------------------------------------------------------------
# Ticket 10: Cuaderno de errores y repaso diferido (>=24h)
# ---------------------------------------------------------------------------
EstadoEntradaError = Literal["pendiente", "superada"]
RazonEntradaError = Literal[
    "no_sabia_concepto",
    "error_procedimiento",
    "error_lectura",
    "confusion_opciones",
    "falta_tiempo_atasco",
]


class EntradaErrorOut(BaseModel):
    id: UUID
    reactivo_id: UUID
    reactivo_enunciado_resumen: str
    tema_id: UUID
    tema_nombre: str
    materia_id: UUID
    materia_nombre: str
    institucion_id: UUID | None = None
    institucion_nombre: str | None = None
    estado: EstadoEntradaError
    razon: RazonEntradaError | None = None
    nota_breve: str | None = None
    veces_fallado: int
    ultimo_fallo_at: datetime
    elegible_repaso_at: datetime
    es_elegible_ahora: bool


class CuadernoErroresResponse(BaseModel):
    total_pendientes: int
    total_elegibles_repaso: int
    total_superadas: int
    entradas: list[EntradaErrorOut]


class ActualizarEntradaErrorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    razon: RazonEntradaError | None = None
    nota_breve: str | None = Field(default=None, max_length=240)


class IniciarRepasoErroresRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limite: int = Field(default=10, ge=1, le=12)


class RepasoErrorItemOut(BaseModel):
    entrada_error_id: UUID
    reactivo_original_id: UUID
    es_variacion_equivalente: bool
    reactivo: ReactivoPracticaOut


class IniciarRepasoErroresResponse(BaseModel):
    total: int
    items: list[RepasoErrorItemOut]


class ResponderRepasoErrorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entrada_error_id: UUID
    reactivo_id: UUID
    client_intento_id: UUID
    opcion_elegida: OpcionElegida | None = None
    tiempo_activo_seg: int = Field(default=0, ge=0, le=3600)


class ResponderRepasoErrorResponse(BaseModel):
    entrada_error_id: UUID
    estado_nuevo: EstadoEntradaError
    superada: bool
    es_correcto: bool
    atasco_tiempo: bool
    respuesta_correcta: str
    explicacion_elegida_md: str
    explicacion_correcta_md: str
    desarrollo_paso_a_paso_md: str


# ---------------------------------------------------------------------------
# Ticket 12: Simulacros completos por Institución y revisión desacoplada
# ---------------------------------------------------------------------------
EstadoSimulacro = Literal["en_curso", "finalizado", "corte_automatico"]


class IniciarSimulacroRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objetivo_id: UUID | None = None
    examen_id: UUID | None = None


class ReactivoSimulacroOut(BaseModel):
    id: UUID
    orden: int
    tema_id: UUID
    materia_id: UUID
    materia_nombre: str
    enunciado_md: str
    estimulo_tipo: str
    estimulo_contenido: str | None = None
    opciones: list[OpcionDiagnosticoOut]


class FrescuraResumenOut(BaseModel):
    nunca_vistos: int
    variaciones: int
    reutilizados: int


class IniciarSimulacroResponse(BaseModel):
    simulacro_id: UUID
    examen_id: UUID
    examen_nombre: str
    institucion_nombre: str
    num_incisos: int
    duracion_oficial_min: int
    total_reactivos: int
    iniciado_at: datetime
    expira_at: datetime
    reactivos: list[ReactivoSimulacroOut]
    frescura_resumen: FrescuraResumenOut
    # Avisos cuando el banco no alcanza la distribución oficial de alguna Materia.
    advertencias: list[str] = Field(default_factory=list)


class PausaEmergenciaInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    motivo: str | None = Field(default=None, max_length=240)
    timestamp: str | None = None


class ProgresoSimulacroRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    respuestas: dict[str, str] | None = None
    banderas_revision: list[str] | None = None
    pausa_emergencia: PausaEmergenciaInput | None = None


class ProgresoSimulacroResponse(BaseModel):
    simulacro_id: UUID
    respuestas_guardadas: dict[str, str]
    banderas_revision: list[str]
    pausas_emergencia: list[dict[str, Any]]


class FinalizarSimulacroRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    respuestas: dict[str, str] = Field(default_factory=dict)
    tiempos_por_reactivo: dict[str, int] | None = None
    corte_por_tiempo: bool = False


class DesgloseMateriaSimulacroOut(BaseModel):
    materia_id: UUID
    materia_nombre: str
    aciertos: int
    total: int
    porcentaje: float


class FinalizarSimulacroResponse(BaseModel):
    simulacro_id: UUID
    estado: EstadoSimulacro
    aciertos: int
    total_reactivos: int
    porcentaje_aciertos: float
    puntaje_ponderado: float | None = None
    detalle_ponderacion: dict[str, Any] = Field(default_factory=dict)
    pausas_emergencia: list[dict[str, Any]] = Field(default_factory=list)
    desglose_materias: list[DesgloseMateriaSimulacroOut] = Field(default_factory=list)
    errores_enviados_cuaderno: int = 0


class SimulacroResumenOut(BaseModel):
    simulacro_id: UUID
    examen_id: UUID
    examen_nombre: str
    institucion_nombre: str
    estado: EstadoSimulacro
    total_reactivos: int
    aciertos: int | None = None
    porcentaje_aciertos: float | None = None
    puntaje_ponderado: float | None = None
    iniciado_at: datetime
    finalizado_at: datetime | None = None


# ---------------------------------------------------------------------------
# Ticket 13: Patrones de fallo, intervenciones y reajuste en dos velocidades
# ---------------------------------------------------------------------------
class PatronFalloOut(BaseModel):
    id: UUID
    tema_id: UUID | None = None
    tema_nombre: str | None = None
    materia_id: UUID
    materia_nombre: str
    razon: RazonEntradaError
    alcance: Literal["tema_razon", "materia_razon"]
    estado: Literal["activo", "resuelto"]
    conteo_errores: int
    intervencion_tipo: str
    intervencion_texto: str
    practicas_exitosas_consecutivas: int
    detectado_at: datetime
    resuelto_at: datetime | None = None


class ReajustePlanOut(BaseModel):
    id: UUID
    plan_id: UUID | None = None
    tipo: Literal["micro_semanal", "revision_estructural"]
    estado: Literal["aplicado", "pendiente_confirmacion", "confirmado", "descartado"]
    resumen_lineas: str
    cambios_propuestos: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    resuelto_at: datetime | None = None


class PatronesYReajustesResponse(BaseModel):
    patrones_activos: list[PatronFalloOut]
    patrones_resueltos: list[PatronFalloOut]
    ultimo_micro_ajuste: ReajustePlanOut | None = None
    revision_estructural_pendiente: ReajustePlanOut | None = None


class MicroAjusteResponse(BaseModel):
    reajuste: ReajustePlanOut
    calendario: CalendarioSemanalOut | None = None


class ConfirmarRevisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirmar: bool


class ConfirmarRevisionResponse(BaseModel):
    reajuste: ReajustePlanOut
    plan: PlanEstudioOut | None = None
    calendario: CalendarioSemanalOut | None = None


# ---------------------------------------------------------------------------
# MaIA: mini-hilos contextuales acotados (3–5 turnos), sin chat libre global
# ---------------------------------------------------------------------------
TipoContextoMaia = Literal[
    "entrevista_cierre",
    "patron_fallo",
    "punto_control",
    "reactivo",
    "reactivo_acierto",
    "tema",
    "ensenar_tema",
    "ayuda_pantalla",
    "material_personal",
]


class ContextoMaia(BaseModel):
    """Vista a la que se ancla el mini-hilo. El detalle son datos ya calculados por el motor."""

    model_config = ConfigDict(extra="forbid")

    tipo: TipoContextoMaia
    titulo: str = Field(min_length=1, max_length=160)
    detalle: str = Field(default="", max_length=4000)
    referencia_id: str | None = Field(default=None, max_length=80)
    en_simulacro: bool = False


class TurnoMaia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rol: Literal["aspirante", "maia"]
    texto: str = Field(min_length=1, max_length=2000)


class SolicitudHiloMaia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contexto: ContextoMaia
    # Hilo abierto en servidor (lo devuelve el evento `inicio`). El historial y el conteo de
    # turnos viven en servidor: el cliente ya no envía turnos previos.
    hilo_id: UUID | None = None
    pregunta: str = Field(min_length=1, max_length=600)


class EstadoMaiaResponse(BaseModel):
    disponible: bool
    motivo: Literal["ok", "sin_proveedor", "tope_mensual", "deshabilitada"] = "ok"
    limites_turnos: dict[str, int] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Material personal: PDFs privados por Aspirante (ADR 0001)
# ---------------------------------------------------------------------------
class MaterialPersonalOut(BaseModel):
    id: UUID
    nombre_archivo: str
    tamano_bytes: int
    estado: Literal["procesando", "listo", "error"]
    paginas: int | None = None
    fragmentos: int = 0
    error: str | None = None
    creado_at: datetime
    procesado_at: datetime | None = None


class MaterialPersonalListaResponse(BaseModel):
    materiales: list[MaterialPersonalOut]
    max_materiales: int
    max_mb: int


class SolicitudHiloMaterial(BaseModel):
    """Mini-hilo de MaIA sobre un Material personal: el backend arma el contexto con los
    fragmentos del propio Aspirante; el cliente no puede inyectar contenido de otros PDFs."""

    model_config = ConfigDict(extra="forbid")

    hilo_id: UUID | None = None
    pregunta: str = Field(min_length=1, max_length=600)
