from __future__ import annotations

from datetime import date
from typing import Protocol
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from estudiamx_api.errores_ops import PostgresErroresOpsMixin
from estudiamx_api.patrones_ops import PostgresPatronesOpsMixin
from estudiamx_api.planner import (
    ComponentePracticoPlanInput,
    DisponibilidadSlot,
    MateriaPlanInput,
    ObjetivoPlanInput,
    PlanGenerado,
    TemaPlanInput,
    generar_plan_y_calendario,
)
from estudiamx_api.practica_ops import PostgresPracticaOpsMixin
from estudiamx_api.schemas import (
    ActualizarEntradaErrorRequest,
    AntiDeudaResponse,
    AreaDivisionOut,
    AspiranteProfile,
    AspiranteUpdate,
    AutopercepcionOut,
    CalendarioSemanalOut,
    CarreraOut,
    CerrarPracticaRequest,
    CerrarPracticaResponse,
    CompletarBloqueRequest,
    CompletarBloqueResponse,
    CompletarDiagnosticoRequest,
    CompletarDiagnosticoResponse,
    ComponentePracticoOut,
    ConfirmarRevisionResponse,
    CrearPuntoControlRequest,
    CuadernoErroresResponse,
    DatabaseHealthStatus,
    DiagnosticoResumenResponse,
    DisponibilidadOut,
    EntradaErrorOut,
    EntrevistaResponse,
    EntrevistaUpsertRequest,
    ExamenDetalleOut,
    FasePlanOut,
    FichaConceptoOut,
    FinalizarSimulacroRequest,
    FinalizarSimulacroResponse,
    IniciarDiagnosticoResponse,
    IniciarPracticaRequest,
    IniciarPracticaResponse,
    IniciarRepasoErroresResponse,
    IniciarSimulacroRequest,
    IniciarSimulacroResponse,
    InstitucionOut,
    IntentoPracticaRequest,
    IntentoPracticaResponse,
    MateriaTaxonomiaOut,
    MicroAjusteResponse,
    MoverBloqueRequest,
    ObjetivoAdmisionOut,
    PatronesYReajustesResponse,
    PlanConCalendarioResponse,
    PlanEstudioOut,
    PresentarObjetivoResponse,
    ProgresoSimulacroRequest,
    ProgresoSimulacroResponse,
    PuntoControlOut,
    ReajustePlanOut,
    RecalcularPausaResponse,
    RepartoObjetivosOut,
    ReportarReactivoRequest,
    ReportarReactivoResponse,
    ResolverPuntoControlRequest,
    ResolverPuntoControlResponse,
    ResponderRepasoErrorRequest,
    ResponderRepasoErrorResponse,
    SeccionMateriaOut,
    SeccionTeoricaOut,
    SesionLibreRequest,
    SesionLibreResponse,
    SimulacroResumenOut,
    SincronizarIntentosRequest,
    SincronizarIntentosResponse,
    TemaTaxonomiaOut,
    parse_guia_practica,
)
from estudiamx_api.simulacros_ops import PostgresSimulacrosOpsMixin
from estudiamx_api.study_ops import PostgresStudyOpsMixin


class AspiranteRepository(Protocol):
    def check_database_health(self) -> DatabaseHealthStatus: ...

    def is_email_whitelisted(self, email: str) -> bool: ...

    def get_or_create_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        default_nombre: str | None = None,
    ) -> AspiranteProfile: ...

    def update_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        update: AspiranteUpdate,
        default_nombre: str | None = None,
    ) -> AspiranteProfile: ...

    def list_instituciones(self) -> list[InstitucionOut]: ...

    def list_areas_by_institucion(self, institucion_id: UUID) -> list[AreaDivisionOut] | None: ...

    def list_carreras_by_area(self, area_id: UUID) -> list[CarreraOut] | None: ...

    def get_examen_by_carrera(self, carrera_id: UUID) -> ExamenDetalleOut | None: ...

    def list_materias_taxonomia(self) -> list[MateriaTaxonomiaOut]: ...

    def get_entrevista(self, aspirante_id: UUID) -> EntrevistaResponse: ...

    def upsert_entrevista(
        self,
        aspirante_id: UUID,
        email: str,
        payload: EntrevistaUpsertRequest,
        default_nombre: str | None = None,
    ) -> EntrevistaResponse: ...

    def get_plan_y_calendario(self, aspirante_id: UUID) -> PlanConCalendarioResponse | None: ...

    def regenerar_plan_y_calendario(
        self, aspirante_id: UUID, *, hoy: date | None = None
    ) -> PlanConCalendarioResponse | None: ...

    def mover_bloque(
        self, aspirante_id: UUID, bloque_id: UUID, req: MoverBloqueRequest
    ) -> CalendarioSemanalOut | None: ...

    def completar_bloque(
        self, aspirante_id: UUID, bloque_id: UUID, req: CompletarBloqueRequest
    ) -> CompletarBloqueResponse | None: ...

    def registrar_sesion_libre(
        self, aspirante_id: UUID, req: SesionLibreRequest
    ) -> SesionLibreResponse: ...

    def aplicar_anti_deuda(
        self, aspirante_id: UUID, *, fecha_referencia: date | None = None
    ) -> AntiDeudaResponse | None: ...

    def recalcular_tras_pausa(
        self, aspirante_id: UUID, *, fecha_referencia: date | None = None
    ) -> RecalcularPausaResponse | None: ...

    def presentar_objetivo(
        self, aspirante_id: UUID, objetivo_id: UUID
    ) -> PresentarObjetivoResponse | None: ...

    def get_diagnostico_resumen(self, aspirante_id: UUID) -> DiagnosticoResumenResponse: ...

    def iniciar_diagnostico_materia(
        self, aspirante_id: UUID, materia_id: UUID
    ) -> IniciarDiagnosticoResponse | None: ...

    def completar_diagnostico_bloque(
        self,
        aspirante_id: UUID,
        diagnostico_bloque_id: UUID,
        req: CompletarDiagnosticoRequest,
    ) -> CompletarDiagnosticoResponse | None: ...

    def crear_punto_control(
        self, aspirante_id: UUID, req: CrearPuntoControlRequest
    ) -> PuntoControlOut | None: ...

    def resolver_punto_control(
        self,
        aspirante_id: UUID,
        punto_control_id: UUID,
        req: ResolverPuntoControlRequest,
    ) -> ResolverPuntoControlResponse | None: ...

    def get_ficha_tema(self, tema_id: UUID) -> FichaConceptoOut | None: ...

    def iniciar_practica(
        self, aspirante_id: UUID, req: IniciarPracticaRequest
    ) -> IniciarPracticaResponse | None: ...

    def registrar_intento_practica(
        self,
        aspirante_id: UUID,
        practica_sesion_id: UUID,
        req: IntentoPracticaRequest,
    ) -> IntentoPracticaResponse | None: ...

    def sincronizar_intentos_practica(
        self,
        aspirante_id: UUID,
        req: SincronizarIntentosRequest,
    ) -> SincronizarIntentosResponse: ...

    def cerrar_practica(
        self,
        aspirante_id: UUID,
        practica_sesion_id: UUID,
        req: CerrarPracticaRequest,
    ) -> CerrarPracticaResponse | None: ...

    def reportar_reactivo(
        self,
        aspirante_id: UUID,
        reactivo_id: UUID,
        req: ReportarReactivoRequest,
    ) -> ReportarReactivoResponse | None: ...

    def list_entradas_error(
        self,
        aspirante_id: UUID,
        *,
        materia_id: UUID | None = None,
        tema_id: UUID | None = None,
        institucion_id: UUID | None = None,
        razon: str | None = None,
        estado: str | None = None,
    ) -> CuadernoErroresResponse: ...

    def actualizar_entrada_error(
        self,
        aspirante_id: UUID,
        entrada_id: UUID,
        req: ActualizarEntradaErrorRequest,
    ) -> EntradaErrorOut | None: ...

    def iniciar_repaso_errores(
        self, aspirante_id: UUID, *, limite: int = 10
    ) -> IniciarRepasoErroresResponse: ...

    def responder_repaso_error(
        self, aspirante_id: UUID, req: ResponderRepasoErrorRequest
    ) -> ResponderRepasoErrorResponse | None: ...

    def iniciar_simulacro(
        self, aspirante_id: UUID, req: IniciarSimulacroRequest
    ) -> IniciarSimulacroResponse | None: ...

    def guardar_progreso_simulacro(
        self,
        aspirante_id: UUID,
        simulacro_id: UUID,
        req: ProgresoSimulacroRequest,
    ) -> ProgresoSimulacroResponse | None: ...

    def finalizar_simulacro(
        self,
        aspirante_id: UUID,
        simulacro_id: UUID,
        req: FinalizarSimulacroRequest,
    ) -> FinalizarSimulacroResponse | None: ...

    def listar_simulacros(self, aspirante_id: UUID) -> list[SimulacroResumenOut]: ...

    def reactivos_en_simulacro_en_curso(self, aspirante_id: UUID) -> set[str] | None: ...

    def get_patrones_y_reajustes(self, aspirante_id: UUID) -> PatronesYReajustesResponse: ...

    def ejecutar_micro_ajuste_semanal(self, aspirante_id: UUID) -> MicroAjusteResponse | None: ...

    def proponer_revision_estructural(self, aspirante_id: UUID) -> ReajustePlanOut | None: ...

    def confirmar_revision_estructural(
        self, aspirante_id: UUID, reajuste_id: UUID, *, confirmar: bool
    ) -> ConfirmarRevisionResponse | None: ...

    def close(self) -> None: ...


class InMemoryAspiranteRepository:
    """Repositorio en memoria para pruebas determinísticas y desarrollo sin DB."""

    def __init__(self, whitelisted_emails: set[str] | None = None) -> None:
        self._whitelist = {
            email.strip().lower() for email in (whitelisted_emails or set()) if email.strip()
        }
        self._aspirantes: dict[UUID, AspiranteProfile] = {}

    def check_database_health(self) -> DatabaseHealthStatus:
        return "unconfigured"

    def is_email_whitelisted(self, email: str) -> bool:
        return email.strip().lower() in self._whitelist

    def get_or_create_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        default_nombre: str | None = None,
    ) -> AspiranteProfile:
        normalized_email = email.strip().lower()
        existing = self._aspirantes.get(aspirante_id)
        if existing is not None:
            if existing.email != normalized_email:
                existing = existing.model_copy(update={"email": normalized_email})
                self._aspirantes[aspirante_id] = existing
            return existing

        profile = AspiranteProfile(
            aspirante_id=aspirante_id,
            email=normalized_email,
            nombre=default_nombre,
            tema_preferido="claro",
            rol="aspirante",
        )
        self._aspirantes[aspirante_id] = profile
        return profile

    def update_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        update: AspiranteUpdate,
        default_nombre: str | None = None,
    ) -> AspiranteProfile:
        current = self.get_or_create_aspirante(
            aspirante_id=aspirante_id,
            email=email,
            default_nombre=default_nombre,
        )
        changes: dict[str, object] = {}
        if "nombre" in update.model_fields_set:
            changes["nombre"] = update.nombre
        if "tema_preferido" in update.model_fields_set and update.tema_preferido is not None:
            changes["tema_preferido"] = update.tema_preferido
        updated = current.model_copy(update=changes)
        self._aspirantes[aspirante_id] = updated
        return updated

    def list_instituciones(self) -> list[InstitucionOut]:
        return []

    def list_areas_by_institucion(self, _institucion_id: UUID) -> list[AreaDivisionOut] | None:
        return None

    def list_carreras_by_area(self, _area_id: UUID) -> list[CarreraOut] | None:
        return None

    def get_examen_by_carrera(self, _carrera_id: UUID) -> ExamenDetalleOut | None:
        return None

    def list_materias_taxonomia(self) -> list[MateriaTaxonomiaOut]:
        return []

    def get_entrevista(self, _aspirante_id: UUID) -> EntrevistaResponse:
        return EntrevistaResponse()

    def upsert_entrevista(
        self,
        aspirante_id: UUID,
        email: str,
        payload: EntrevistaUpsertRequest,
        default_nombre: str | None = None,
    ) -> EntrevistaResponse:
        profile = self.get_or_create_aspirante(aspirante_id, email, default_nombre)
        self._aspirantes[aspirante_id] = profile.model_copy(update={"entrevista_completada": True})
        return EntrevistaResponse(
            completada=True,
            cuota_practica_semanal_min=payload.cuota_practica_semanal_min,
            promedio_bachillerato=payload.promedio_bachillerato,
            contexto_abierto=payload.contexto_abierto,
        )

    def get_plan_y_calendario(self, _aspirante_id: UUID) -> PlanConCalendarioResponse | None:
        return None

    def regenerar_plan_y_calendario(
        self, _aspirante_id: UUID, *, hoy: date | None = None
    ) -> PlanConCalendarioResponse | None:
        return None

    def mover_bloque(
        self, _aspirante_id: UUID, _bloque_id: UUID, _req: MoverBloqueRequest
    ) -> CalendarioSemanalOut | None:
        return None

    def completar_bloque(
        self, _aspirante_id: UUID, _bloque_id: UUID, _req: CompletarBloqueRequest
    ) -> CompletarBloqueResponse | None:
        return None

    def registrar_sesion_libre(
        self, _aspirante_id: UUID, _req: SesionLibreRequest
    ) -> SesionLibreResponse:
        raise NotImplementedError("Requiere PostgreSQL")

    def aplicar_anti_deuda(
        self, _aspirante_id: UUID, *, fecha_referencia: date | None = None
    ) -> AntiDeudaResponse | None:
        return None

    def recalcular_tras_pausa(
        self, _aspirante_id: UUID, *, fecha_referencia: date | None = None
    ) -> RecalcularPausaResponse | None:
        return None

    def presentar_objetivo(
        self, _aspirante_id: UUID, _objetivo_id: UUID
    ) -> PresentarObjetivoResponse | None:
        return None

    def get_diagnostico_resumen(self, _aspirante_id: UUID) -> DiagnosticoResumenResponse:
        return DiagnosticoResumenResponse(materias=[], reportes_objetivos=[], puntos_control=[])

    def iniciar_diagnostico_materia(
        self, _aspirante_id: UUID, _materia_id: UUID
    ) -> IniciarDiagnosticoResponse | None:
        return None

    def completar_diagnostico_bloque(
        self,
        _aspirante_id: UUID,
        _diagnostico_bloque_id: UUID,
        _req: CompletarDiagnosticoRequest,
    ) -> CompletarDiagnosticoResponse | None:
        return None

    def crear_punto_control(
        self, _aspirante_id: UUID, _req: CrearPuntoControlRequest
    ) -> PuntoControlOut | None:
        return None

    def resolver_punto_control(
        self,
        _aspirante_id: UUID,
        _punto_control_id: UUID,
        _req: ResolverPuntoControlRequest,
    ) -> ResolverPuntoControlResponse | None:
        return None

    def get_ficha_tema(self, _tema_id: UUID) -> FichaConceptoOut | None:
        return None

    def iniciar_practica(
        self, _aspirante_id: UUID, _req: IniciarPracticaRequest
    ) -> IniciarPracticaResponse | None:
        return None

    def registrar_intento_practica(
        self,
        _aspirante_id: UUID,
        _practica_sesion_id: UUID,
        _req: IntentoPracticaRequest,
    ) -> IntentoPracticaResponse | None:
        return None

    def sincronizar_intentos_practica(
        self,
        _aspirante_id: UUID,
        _req: SincronizarIntentosRequest,
    ) -> SincronizarIntentosResponse:
        return SincronizarIntentosResponse(sincronizados=0, duplicados_omitidos=0, resultados=[])

    def cerrar_practica(
        self,
        _aspirante_id: UUID,
        _practica_sesion_id: UUID,
        _req: CerrarPracticaRequest,
    ) -> CerrarPracticaResponse | None:
        return None

    def reportar_reactivo(
        self,
        _aspirante_id: UUID,
        _reactivo_id: UUID,
        _req: ReportarReactivoRequest,
    ) -> ReportarReactivoResponse | None:
        return None

    def list_entradas_error(
        self,
        _aspirante_id: UUID,
        *,
        materia_id: UUID | None = None,
        tema_id: UUID | None = None,
        institucion_id: UUID | None = None,
        razon: str | None = None,
        estado: str | None = None,
    ) -> CuadernoErroresResponse:
        return CuadernoErroresResponse(
            total_pendientes=0,
            total_elegibles_repaso=0,
            total_superadas=0,
            entradas=[],
        )

    def actualizar_entrada_error(
        self,
        _aspirante_id: UUID,
        _entrada_id: UUID,
        _req: ActualizarEntradaErrorRequest,
    ) -> EntradaErrorOut | None:
        return None

    def iniciar_repaso_errores(
        self, _aspirante_id: UUID, *, limite: int = 10
    ) -> IniciarRepasoErroresResponse:
        return IniciarRepasoErroresResponse(total=0, items=[])

    def responder_repaso_error(
        self, _aspirante_id: UUID, _req: ResponderRepasoErrorRequest
    ) -> ResponderRepasoErrorResponse | None:
        return None

    def iniciar_simulacro(
        self, _aspirante_id: UUID, _req: IniciarSimulacroRequest
    ) -> IniciarSimulacroResponse | None:
        return None

    def guardar_progreso_simulacro(
        self,
        _aspirante_id: UUID,
        _simulacro_id: UUID,
        _req: ProgresoSimulacroRequest,
    ) -> ProgresoSimulacroResponse | None:
        return None

    def finalizar_simulacro(
        self,
        _aspirante_id: UUID,
        _simulacro_id: UUID,
        _req: FinalizarSimulacroRequest,
    ) -> FinalizarSimulacroResponse | None:
        return None

    def listar_simulacros(self, _aspirante_id: UUID) -> list[SimulacroResumenOut]:
        return []

    def reactivos_en_simulacro_en_curso(self, _aspirante_id: UUID) -> set[str] | None:
        return None

    def get_patrones_y_reajustes(self, _aspirante_id: UUID) -> PatronesYReajustesResponse:
        return PatronesYReajustesResponse(patrones_activos=[], patrones_resueltos=[])

    def ejecutar_micro_ajuste_semanal(self, _aspirante_id: UUID) -> MicroAjusteResponse | None:
        return None

    def proponer_revision_estructural(self, _aspirante_id: UUID) -> ReajustePlanOut | None:
        return None

    def confirmar_revision_estructural(
        self, _aspirante_id: UUID, _reajuste_id: UUID, *, confirmar: bool
    ) -> ConfirmarRevisionResponse | None:
        return None

    def close(self) -> None:
        return None


class PostgresAspiranteRepository(
    PostgresStudyOpsMixin,
    PostgresPracticaOpsMixin,
    PostgresErroresOpsMixin,
    PostgresSimulacrosOpsMixin,
    PostgresPatronesOpsMixin,
):
    """Repositorio PostgreSQL/Supabase para pilot_whitelist, aspirantes y catálogo académico."""

    def __init__(
        self,
        database_url: str,
        *,
        fallback_whitelist: set[str] | None = None,
    ) -> None:
        self._pool = ConnectionPool(conninfo=database_url, min_size=1, max_size=5, open=True)
        self._fallback_whitelist = {
            email.strip().lower() for email in (fallback_whitelist or set()) if email.strip()
        }

    def check_database_health(self) -> DatabaseHealthStatus:
        try:
            with self._pool.connection(timeout=3.0) as conn, conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
            return "ok"
        except (psycopg.Error, TimeoutError, OSError):
            return "error"

    def is_email_whitelisted(self, email: str) -> bool:
        normalized = email.strip().lower()
        if normalized in self._fallback_whitelist:
            return True
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT public.is_email_whitelisted(%s)", (normalized,))
            row = cur.fetchone()
            return bool(row and row[0])

    def _is_entrevista_completada(self, cur: psycopg.Cursor, aspirante_id: UUID) -> bool:
        cur.execute("SELECT to_regclass('public.entrevista_inicial')")
        exists_row = cur.fetchone()
        if not exists_row or exists_row[0] is None:
            return False
        cur.execute(
            "SELECT completada FROM public.entrevista_inicial WHERE aspirante_id = %s",
            (aspirante_id,),
        )
        row = cur.fetchone()
        return bool(row and row[0])

    def get_or_create_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        default_nombre: str | None = None,
    ) -> AspiranteProfile:
        normalized = email.strip().lower()
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO public.aspirantes (id, email, nombre)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO UPDATE
                        SET email = EXCLUDED.email
                    RETURNING id, email::text, nombre, tema_preferido
                    """,
                    (aspirante_id, normalized, default_nombre),
                )
                row = cur.fetchone()
                entrevista_completada = self._is_entrevista_completada(cur, aspirante_id)
            conn.commit()

        assert row is not None
        return AspiranteProfile(
            aspirante_id=row[0],
            email=row[1].lower(),
            nombre=row[2],
            tema_preferido=row[3],
            rol="aspirante",
            entrevista_completada=entrevista_completada,
        )

    def update_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        update: AspiranteUpdate,
        default_nombre: str | None = None,
    ) -> AspiranteProfile:
        current = self.get_or_create_aspirante(
            aspirante_id=aspirante_id,
            email=email,
            default_nombre=default_nombre,
        )
        new_nombre = update.nombre if "nombre" in update.model_fields_set else current.nombre
        new_tema = (
            update.tema_preferido
            if "tema_preferido" in update.model_fields_set and update.tema_preferido is not None
            else current.tema_preferido
        )
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.aspirantes
                    SET nombre = %s,
                        tema_preferido = %s,
                        updated_at = now()
                    WHERE id = %s
                    RETURNING id, email::text, nombre, tema_preferido
                    """,
                    (new_nombre, new_tema, aspirante_id),
                )
                row = cur.fetchone()
                entrevista_completada = self._is_entrevista_completada(cur, aspirante_id)
            conn.commit()

        assert row is not None
        return AspiranteProfile(
            aspirante_id=row[0],
            email=row[1].lower(),
            nombre=row[2],
            tema_preferido=row[3],
            rol="aspirante",
            entrevista_completada=entrevista_completada,
        )

    def list_instituciones(self) -> list[InstitucionOut]:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, slug, nombre, nombre_corto, descripcion
                FROM public.instituciones
                ORDER BY nombre_corto ASC
                """
            )
            rows = cur.fetchall()
        return [
            InstitucionOut(
                id=row[0],
                slug=row[1],
                nombre=row[2],
                nombre_corto=row[3],
                descripcion=row[4],
            )
            for row in rows
        ]

    def list_areas_by_institucion(self, institucion_id: UUID) -> list[AreaDivisionOut] | None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM public.instituciones WHERE id = %s", (institucion_id,))
            if cur.fetchone() is None:
                return None

            cur.execute(
                """
                SELECT id, institucion_id, slug, nombre, descripcion
                FROM public.areas_divisiones
                WHERE institucion_id = %s
                ORDER BY nombre ASC
                """,
                (institucion_id,),
            )
            rows = cur.fetchall()
        return [
            AreaDivisionOut(
                id=row[0],
                institucion_id=row[1],
                slug=row[2],
                nombre=row[3],
                descripcion=row[4],
            )
            for row in rows
        ]

    def list_carreras_by_area(self, area_id: UUID) -> list[CarreraOut] | None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM public.areas_divisiones WHERE id = %s", (area_id,))
            if cur.fetchone() is None:
                return None

            cur.execute(
                """
                SELECT id, area_id, slug, nombre, examen_id, nota_admision
                FROM public.carreras
                WHERE area_id = %s
                ORDER BY nombre ASC
                """,
                (area_id,),
            )
            rows = cur.fetchall()
        return [
            CarreraOut(
                id=row[0],
                area_id=row[1],
                slug=row[2],
                nombre=row[3],
                examen_id=row[4],
                nota_admision=row[5],
            )
            for row in rows
        ]

    def get_examen_by_carrera(self, carrera_id: UUID) -> ExamenDetalleOut | None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    e.id,
                    e.nombre,
                    i.nombre AS institucion_nombre,
                    a.nombre AS area_nombre,
                    c.nombre AS carrera_nombre,
                    e.num_incisos,
                    e.duracion_minutos,
                    e.total_reactivos,
                    e.reglas_ponderacion
                FROM public.carreras c
                INNER JOIN public.areas_divisiones a ON a.id = c.area_id
                INNER JOIN public.instituciones i ON i.id = a.institucion_id
                INNER JOIN public.examenes_admision e ON e.id = c.examen_id
                WHERE c.id = %s
                """,
                (carrera_id,),
            )
            exam_row = cur.fetchone()
            if exam_row is None:
                return None

            examen_id = exam_row[0]

            cur.execute(
                """
                SELECT id, nombre, orden, descripcion
                FROM public.secciones_teoricas
                WHERE examen_id = %s
                ORDER BY orden ASC
                """,
                (examen_id,),
            )
            secciones_rows = cur.fetchall()

            cur.execute(
                """
                SELECT
                    sm.seccion_id,
                    m.id AS materia_id,
                    m.nombre AS materia_nombre,
                    sm.num_reactivos,
                    sm.peso_porcentaje
                FROM public.seccion_materias sm
                INNER JOIN public.secciones_teoricas st ON st.id = sm.seccion_id
                INNER JOIN public.materias m ON m.id = sm.materia_id
                WHERE st.examen_id = %s
                ORDER BY st.orden ASC, sm.num_reactivos DESC, m.nombre ASC
                """,
                (examen_id,),
            )
            materias_por_seccion: dict[UUID, list[SeccionMateriaOut]] = {}
            for mrow in cur.fetchall():
                materias_por_seccion.setdefault(mrow[0], []).append(
                    SeccionMateriaOut(
                        materia_id=mrow[1],
                        materia_nombre=mrow[2],
                        num_reactivos=int(mrow[3]),
                        peso_porcentaje=float(mrow[4]),
                    )
                )

            cur.execute(
                """
                SELECT id, nombre, descripcion, obligatorio, guia_practica
                FROM public.componentes_practicos
                WHERE examen_id = %s
                ORDER BY orden ASC, nombre ASC
                """,
                (examen_id,),
            )
            practicos = [
                ComponentePracticoOut(
                    id=prow[0],
                    nombre=prow[1],
                    descripcion=prow[2],
                    obligatorio=bool(prow[3]),
                    guia_practica=parse_guia_practica(prow[4]),
                )
                for prow in cur.fetchall()
            ]

        secciones = [
            SeccionTeoricaOut(
                id=srow[0],
                nombre=srow[1],
                orden=int(srow[2]),
                descripcion=srow[3] if srow[3] and str(srow[3]).strip() else None,
                materias=materias_por_seccion.get(srow[0], []),
            )
            for srow in secciones_rows
        ]

        return ExamenDetalleOut(
            id=exam_row[0],
            nombre=exam_row[1],
            institucion_nombre=exam_row[2],
            area_nombre=exam_row[3],
            carrera_nombre=exam_row[4],
            num_incisos=int(exam_row[5]),
            duracion_minutos=int(exam_row[6]),
            total_reactivos=int(exam_row[7]),
            reglas_ponderacion=dict(exam_row[8] or {}),
            secciones_teoricas=secciones,
            componentes_practicos=practicos,
        )

    def list_materias_taxonomia(self) -> list[MateriaTaxonomiaOut]:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, slug, nombre
                FROM public.materias
                ORDER BY nombre ASC
                """
            )
            materias_rows = cur.fetchall()

            cur.execute(
                """
                SELECT DISTINCT sm.materia_id, e.nombre
                FROM public.seccion_materias sm
                INNER JOIN public.secciones_teoricas st ON st.id = sm.seccion_id
                INNER JOIN public.examenes_admision e ON e.id = st.examen_id
                ORDER BY e.nombre ASC
                """
            )
            examenes_por_materia: dict[UUID, list[str]] = {}
            for erow in cur.fetchall():
                examenes_por_materia.setdefault(erow[0], []).append(erow[1])

            cur.execute(
                """
                SELECT id, materia_id, slug, nombre
                FROM public.temas
                ORDER BY orden ASC, nombre ASC
                """
            )
            temas_rows = cur.fetchall()

            cur.execute(
                """
                SELECT tema_id, prerrequisito_id
                FROM public.tema_prerrequisitos
                """
            )
            prereqs_por_tema: dict[UUID, list[str]] = {}
            for prow in cur.fetchall():
                prereqs_por_tema.setdefault(prow[0], []).append(str(prow[1]))

        temas_por_materia: dict[UUID, list[TemaTaxonomiaOut]] = {}
        for trow in temas_rows:
            temas_por_materia.setdefault(trow[1], []).append(
                TemaTaxonomiaOut(
                    id=trow[0],
                    slug=trow[2],
                    nombre=trow[3],
                    prerrequisito_ids=prereqs_por_tema.get(trow[0], []),
                )
            )

        return [
            MateriaTaxonomiaOut(
                id=mrow[0],
                slug=mrow[1],
                nombre=mrow[2],
                examenes_que_la_comparten=examenes_por_materia.get(mrow[0], []),
                temas=temas_por_materia.get(mrow[0], []),
            )
            for mrow in materias_rows
        ]

    def _load_entrevista(self, cur: psycopg.Cursor, aspirante_id: UUID) -> EntrevistaResponse:
        cur.execute(
            """
            SELECT completada, cuota_practica_semanal_min, promedio_bachillerato, contexto_abierto
            FROM public.entrevista_inicial
            WHERE aspirante_id = %s
            """,
            (aspirante_id,),
        )
        ent_row = cur.fetchone()

        cur.execute(
            """
            SELECT
                o.id,
                o.carrera_id,
                c.nombre AS carrera_nombre,
                i.nombre AS institucion_nombre,
                a.nombre AS area_nombre,
                o.prioridad,
                o.estado,
                o.ventana_inicio,
                o.ventana_fin,
                o.fecha_examen_estimada,
                c.examen_id
            FROM public.objetivos_admision o
            INNER JOIN public.carreras c ON c.id = o.carrera_id
            INNER JOIN public.areas_divisiones a ON a.id = c.area_id
            INNER JOIN public.instituciones i ON i.id = a.institucion_id
            WHERE o.aspirante_id = %s
            ORDER BY
                CASE o.prioridad WHEN 'principal' THEN 0 ELSE 1 END,
                o.created_at ASC
            """,
            (aspirante_id,),
        )
        obj_rows = cur.fetchall()
        examen_ids = list({row[10] for row in obj_rows})
        practicos_by_examen: dict[UUID, list[ComponentePracticoOut]] = {}
        if examen_ids:
            cur.execute(
                """
                SELECT examen_id, id, nombre, descripcion, obligatorio, guia_practica
                FROM public.componentes_practicos
                WHERE examen_id = ANY(%s::uuid[])
                ORDER BY orden ASC, nombre ASC
                """,
                (examen_ids,),
            )
            for prow in cur.fetchall():
                practicos_by_examen.setdefault(prow[0], []).append(
                    ComponentePracticoOut(
                        id=prow[1],
                        nombre=prow[2],
                        descripcion=prow[3],
                        obligatorio=bool(prow[4]),
                        guia_practica=parse_guia_practica(prow[5]),
                    )
                )

        objetivos = [
            ObjetivoAdmisionOut(
                id=row[0],
                carrera_id=row[1],
                carrera_nombre=row[2],
                institucion_nombre=row[3],
                area_nombre=row[4],
                prioridad=row[5],
                estado=row[6],
                ventana_inicio=row[7],
                ventana_fin=row[8],
                fecha_examen_estimada=row[9],
                componentes_practicos=practicos_by_examen.get(row[10], []),
            )
            for row in obj_rows
        ]
        componentes_practicos_activos: list[ComponentePracticoOut] = []
        seen_cp_ids: set[UUID] = set()
        for obj in objetivos:
            if obj.estado != "activo":
                continue
            for cp in obj.componentes_practicos:
                if cp.id not in seen_cp_ids:
                    seen_cp_ids.add(cp.id)
                    componentes_practicos_activos.append(cp)
        tiene_practicos = len(componentes_practicos_activos) > 0

        cur.execute(
            """
            SELECT dia_semana, tipo_ranura, duracion_minutos, cantidad_ranuras
            FROM public.disponibilidad_semanal
            WHERE aspirante_id = %s
            ORDER BY dia_semana ASC, tipo_ranura ASC
            """,
            (aspirante_id,),
        )
        disponibilidad = [
            DisponibilidadOut(
                dia_semana=int(row[0]),
                tipo_ranura=row[1],
                duracion_minutos=int(row[2]),
                cantidad_ranuras=int(row[3]),
            )
            for row in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT ap.materia_id, m.nombre, ap.nivel
            FROM public.autopercepcion_materias ap
            INNER JOIN public.materias m ON m.id = ap.materia_id
            WHERE ap.aspirante_id = %s
            ORDER BY m.nombre ASC
            """,
            (aspirante_id,),
        )
        autopercepcion = [
            AutopercepcionOut(
                materia_id=row[0],
                materia_nombre=row[1],
                nivel=row[2],
            )
            for row in cur.fetchall()
        ]

        return EntrevistaResponse(
            completada=bool(ent_row[0]) if ent_row else False,
            cuota_practica_semanal_min=int(ent_row[1]) if ent_row else 0,
            promedio_bachillerato=(
                float(ent_row[2]) if ent_row and ent_row[2] is not None else None
            ),
            contexto_abierto=ent_row[3] if ent_row else None,
            tiene_componentes_practicos=tiene_practicos,
            componentes_practicos=componentes_practicos_activos,
            objetivos=objetivos,
            disponibilidad=disponibilidad,
            autopercepcion=autopercepcion,
        )

    def get_entrevista(self, aspirante_id: UUID) -> EntrevistaResponse:
        with self._pool.connection() as conn, conn.cursor() as cur:
            return self._load_entrevista(cur, aspirante_id)

    def upsert_entrevista(
        self,
        aspirante_id: UUID,
        email: str,
        payload: EntrevistaUpsertRequest,
        default_nombre: str | None = None,
    ) -> EntrevistaResponse:
        normalized = email.strip().lower()
        # Deduplicación canónica de materias compartidas (último valor gana)
        dedup_auto: dict[UUID, str] = {
            item.materia_id: item.nivel for item in payload.autopercepcion
        }
        # Deduplicación de ranuras por (dia_semana, tipo_ranura)
        dedup_disp: dict[tuple[int, str], tuple[int, int]] = {
            (d.dia_semana, d.tipo_ranura): (d.duracion_minutos, d.cantidad_ranuras)
            for d in payload.disponibilidad
        }

        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                # Asegurar fila base del Aspirante
                cur.execute(
                    """
                    INSERT INTO public.aspirantes (id, email, nombre)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO UPDATE
                        SET email = EXCLUDED.email
                    """,
                    (aspirante_id, normalized, default_nombre),
                )

                cur.execute(
                    """
                    INSERT INTO public.entrevista_inicial (
                        aspirante_id,
                        completada,
                        cuota_practica_semanal_min,
                        promedio_bachillerato,
                        contexto_abierto,
                        completada_at
                    )
                    VALUES (%s, true, %s, %s, %s, now())
                    ON CONFLICT (aspirante_id) DO UPDATE SET
                        completada = true,
                        cuota_practica_semanal_min = EXCLUDED.cuota_practica_semanal_min,
                        promedio_bachillerato = EXCLUDED.promedio_bachillerato,
                        contexto_abierto = EXCLUDED.contexto_abierto,
                        completada_at = COALESCE(public.entrevista_inicial.completada_at, now()),
                        updated_at = now()
                    """,
                    (
                        aspirante_id,
                        payload.cuota_practica_semanal_min,
                        payload.promedio_bachillerato,
                        payload.contexto_abierto,
                    ),
                )

                # Upsert objetivos preservando ID y created_at de objetivos existentes
                submitted_carrera_ids = [obj.carrera_id for obj in payload.objetivos]
                cur.execute(
                    """
                    DELETE FROM public.objetivos_admision
                    WHERE aspirante_id = %s
                      AND NOT (carrera_id = ANY(%s::uuid[]))
                    """,
                    (aspirante_id, submitted_carrera_ids),
                )
                for obj in payload.objetivos:
                    cur.execute(
                        """
                        INSERT INTO public.objetivos_admision (
                            aspirante_id,
                            carrera_id,
                            prioridad,
                            estado,
                            ventana_inicio,
                            ventana_fin,
                            fecha_examen_estimada
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (aspirante_id, carrera_id) DO UPDATE SET
                            prioridad = EXCLUDED.prioridad,
                            estado = EXCLUDED.estado,
                            ventana_inicio = EXCLUDED.ventana_inicio,
                            ventana_fin = EXCLUDED.ventana_fin,
                            fecha_examen_estimada = EXCLUDED.fecha_examen_estimada,
                            updated_at = now()
                        """,
                        (
                            aspirante_id,
                            obj.carrera_id,
                            obj.prioridad,
                            obj.estado,
                            obj.ventana_inicio,
                            obj.ventana_fin,
                            obj.fecha_examen_estimada,
                        ),
                    )

                # Sincronizar disponibilidad semanal del aspirante
                cur.execute(
                    "DELETE FROM public.disponibilidad_semanal WHERE aspirante_id = %s",
                    (aspirante_id,),
                )
                for (dia, tipo), (duracion, cantidad) in dedup_disp.items():
                    cur.execute(
                        """
                        INSERT INTO public.disponibilidad_semanal (
                            aspirante_id, dia_semana, tipo_ranura, duracion_minutos, cantidad_ranuras
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (aspirante_id, dia, tipo, duracion, cantidad),
                    )

                # Upsert autopercepción canónica deduplicada (no borra materias previas no enviadas)
                for materia_id, nivel in dedup_auto.items():
                    cur.execute(
                        """
                        INSERT INTO public.autopercepcion_materias (aspirante_id, materia_id, nivel)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (aspirante_id, materia_id) DO UPDATE SET
                            nivel = EXCLUDED.nivel,
                            updated_at = now()
                        """,
                        (aspirante_id, materia_id, nivel),
                    )

                result = self._load_entrevista(cur, aspirante_id)
                cur.execute("SELECT to_regclass('public.planes_estudio')")
                has_plan_table = cur.fetchone()
                if has_plan_table and has_plan_table[0] is not None:
                    self._generate_and_save_plan_in_tx(cur, aspirante_id, hoy=date.today())
            conn.commit()
        return result

    def _generate_and_save_plan_in_tx(
        self,
        cur: psycopg.Cursor,
        aspirante_id: UUID,
        *,
        hoy: date,
        arranque_ligero: bool = False,
        estado_plan: str = "preliminar",
    ) -> PlanConCalendarioResponse | None:
        plan_gen = self._calcular_plan_in_tx(
            cur, aspirante_id, hoy=hoy, arranque_ligero=arranque_ligero
        )
        if plan_gen is None:
            return None

        # Archivar planes previos no archivados del aspirante
        cur.execute(
            """
            UPDATE public.planes_estudio
            SET estado = 'archivado', updated_at = now()
            WHERE aspirante_id = %s AND estado <> 'archivado'
            """,
            (aspirante_id,),
        )

        cur.execute(
            """
            INSERT INTO public.planes_estudio (
                aspirante_id,
                estado,
                fecha_inicio,
                fecha_primer_examen,
                horizonte_tipo,
                fases,
                reparto_objetivos
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                aspirante_id,
                estado_plan,
                plan_gen.fecha_inicio,
                plan_gen.fecha_primer_examen,
                plan_gen.horizonte_tipo,
                Jsonb([f.to_dict() for f in plan_gen.fases]),
                Jsonb(plan_gen.reparto_objetivos.to_dict()),
            ),
        )
        plan_id = cur.fetchone()[0]
        self._reescribir_semana_in_tx(
            cur, aspirante_id, plan_id, plan_gen, resumen=plan_gen.resumen_ajuste
        )
        return self._load_plan_y_calendario(cur, aspirante_id)

    def _calcular_plan_in_tx(
        self,
        cur: psycopg.Cursor,
        aspirante_id: UUID,
        *,
        hoy: date,
        arranque_ligero: bool = False,
    ) -> PlanGenerado | None:
        """Corre el motor determinístico con el estado actual del Aspirante (sin guardar)."""
        cur.execute(
            """
            SELECT completada, cuota_practica_semanal_min
            FROM public.entrevista_inicial
            WHERE aspirante_id = %s
            """,
            (aspirante_id,),
        )
        ent_row = cur.fetchone()
        if not ent_row or not ent_row[0]:
            return None
        cuota_practica = int(ent_row[1])

        cur.execute(
            """
            SELECT
                o.id,
                o.carrera_id,
                c.nombre AS carrera_nombre,
                i.nombre_corto AS institucion_nombre,
                o.prioridad,
                COALESCE(o.fecha_examen_estimada, o.ventana_inicio) AS fecha_examen,
                c.examen_id
            FROM public.objetivos_admision o
            INNER JOIN public.carreras c ON c.id = o.carrera_id
            INNER JOIN public.areas_divisiones a ON a.id = c.area_id
            INNER JOIN public.instituciones i ON i.id = a.institucion_id
            WHERE o.aspirante_id = %s
              AND o.estado = 'activo'
            ORDER BY CASE o.prioridad WHEN 'principal' THEN 0 ELSE 1 END, o.created_at ASC
            """,
            (aspirante_id,),
        )
        obj_rows = cur.fetchall()
        if not obj_rows:
            return None

        examen_ids = list({row[6] for row in obj_rows})

        cur.execute(
            """
            SELECT DISTINCT st.examen_id, m.id, m.nombre
            FROM public.secciones_teoricas st
            INNER JOIN public.seccion_materias sm ON sm.seccion_id = st.id
            INNER JOIN public.materias m ON m.id = sm.materia_id
            WHERE st.examen_id = ANY(%s::uuid[])
            ORDER BY m.nombre ASC
            """,
            (examen_ids,),
        )
        materias_by_exam: dict[UUID, list[tuple[UUID, str]]] = {}
        all_materia_ids: set[UUID] = set()
        for ex_id, mat_id, mat_nombre in cur.fetchall():
            materias_by_exam.setdefault(ex_id, []).append((mat_id, mat_nombre))
            all_materia_ids.add(mat_id)

        temas_by_materia: dict[UUID, list[TemaPlanInput]] = {}
        if all_materia_ids:
            cur.execute(
                """
                SELECT id, materia_id, nombre, orden
                FROM public.temas
                WHERE materia_id = ANY(%s::uuid[])
                ORDER BY orden ASC, nombre ASC
                """,
                (list(all_materia_ids),),
            )
            for t_id, mat_id, t_nombre, t_orden in cur.fetchall():
                temas_by_materia.setdefault(mat_id, []).append(
                    TemaPlanInput(tema_id=t_id, nombre=t_nombre, orden=int(t_orden))
                )

        cur.execute(
            """
            SELECT examen_id, id, nombre, descripcion
            FROM public.componentes_practicos
            WHERE examen_id = ANY(%s::uuid[])
            ORDER BY orden ASC, nombre ASC
            """,
            (examen_ids,),
        )
        practicos_by_exam: dict[UUID, list[ComponentePracticoPlanInput]] = {}
        for ex_id, cp_id, cp_nombre, cp_desc in cur.fetchall():
            practicos_by_exam.setdefault(ex_id, []).append(
                ComponentePracticoPlanInput(
                    componente_practico_id=cp_id,
                    nombre=cp_nombre,
                    descripcion=cp_desc,
                )
            )

        objetivos_input = [
            ObjetivoPlanInput(
                objetivo_id=row[0],
                carrera_id=row[1],
                carrera_nombre=row[2],
                institucion_nombre=row[3],
                prioridad=row[4],
                fecha_examen=row[5],
                materias=[
                    MateriaPlanInput(
                        materia_id=m_id,
                        nombre=m_nombre,
                        temas=temas_by_materia.get(m_id, []),
                    )
                    for m_id, m_nombre in materias_by_exam.get(row[6], [])
                ],
                componentes_practicos=practicos_by_exam.get(row[6], []),
            )
            for row in obj_rows
        ]

        cur.execute(
            """
            SELECT dia_semana, tipo_ranura, duracion_minutos, cantidad_ranuras
            FROM public.disponibilidad_semanal
            WHERE aspirante_id = %s
            ORDER BY dia_semana ASC, tipo_ranura ASC
            """,
            (aspirante_id,),
        )
        disponibilidad_input = [
            DisponibilidadSlot(
                dia_semana=int(r[0]),
                tipo_ranura=r[1],
                duracion_minutos=int(r[2]),
                cantidad_ranuras=int(r[3]),
            )
            for r in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT materia_id, nivel
            FROM public.autopercepcion_materias
            WHERE aspirante_id = %s
            """,
            (aspirante_id,),
        )
        autopercepcion_map = {r[0]: r[1] for r in cur.fetchall()}

        dominio_map: dict[UUID, float] = {}
        cur.execute("SELECT to_regclass('public.dominio_temas')")
        has_dom = cur.fetchone()
        if has_dom and has_dom[0] is not None:
            cur.execute(
                "SELECT tema_id, nivel_dominio FROM public.dominio_temas WHERE aspirante_id = %s",
                (aspirante_id,),
            )
            dominio_map = {r[0]: float(r[1]) for r in cur.fetchall()}

        prereqs_map: dict[UUID, list[UUID]] = {}
        cur.execute("SELECT tema_id, prerrequisito_id FROM public.tema_prerrequisitos")
        for tid, pid in cur.fetchall():
            prereqs_map.setdefault(tid, []).append(pid)

        estancados_set: set[UUID] = set()
        cur.execute("SELECT to_regclass('public.patrones_fallo')")
        has_pf = cur.fetchone()
        if has_pf and has_pf[0] is not None:
            cur.execute(
                """
                SELECT DISTINCT tema_id
                FROM public.patrones_fallo
                WHERE aspirante_id = %s AND estado = 'activo' AND tema_id IS NOT NULL
                """,
                (aspirante_id,),
            )
            estancados_set = {r[0] for r in cur.fetchall()}

        plan_gen = generar_plan_y_calendario(
            hoy=hoy,
            objetivos=objetivos_input,
            disponibilidad=disponibilidad_input,
            cuota_practica_semanal_min=cuota_practica,
            autopercepcion=autopercepcion_map,
            dominio_temas=dominio_map or None,
            prerrequisitos_por_tema=prereqs_map if dominio_map else None,
            temas_estancados=estancados_set or None,
            arranque_ligero=arranque_ligero,
        )

        return plan_gen

    def _reescribir_semana_in_tx(
        self,
        cur: psycopg.Cursor,
        aspirante_id: UUID,
        plan_id: UUID,
        plan_gen: PlanGenerado,
        *,
        resumen: str | None,
    ) -> None:
        """Reemplaza solo los bloques aún planeados de la semana (preserva completados)."""
        cur.execute(
            """
            INSERT INTO public.calendarios_semanales (
                plan_id, aspirante_id, semana_inicio, resumen_ajuste
            )
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (aspirante_id, semana_inicio) DO UPDATE SET
                plan_id = EXCLUDED.plan_id,
                resumen_ajuste = EXCLUDED.resumen_ajuste,
                updated_at = now()
            RETURNING id
            """,
            (plan_id, aspirante_id, plan_gen.semana_inicio, resumen),
        )
        calendario_id = cur.fetchone()[0]

        # Reemplazar únicamente bloques aún planeados de esa semana (preservar completados)
        cur.execute(
            """
            DELETE FROM public.bloques_estudio
            WHERE calendario_id = %s AND estado = 'planeado'
            """,
            (calendario_id,),
        )
        for bloque in plan_gen.bloques:
            cur.execute(
                """
                INSERT INTO public.bloques_estudio (
                    calendario_id,
                    aspirante_id,
                    fecha,
                    dia_semana,
                    orden,
                    tipo,
                    protegido,
                    duracion_minutos,
                    estado,
                    objetivo_id,
                    materia_id,
                    tema_id,
                    componente_practico_id,
                    titulo,
                    subtitulo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'planeado', %s, %s, %s, %s, %s, %s)
                """,
                (
                    calendario_id,
                    aspirante_id,
                    bloque.fecha,
                    bloque.dia_semana,
                    bloque.orden,
                    bloque.tipo,
                    bloque.protegido,
                    bloque.duracion_minutos,
                    bloque.objetivo_id,
                    bloque.materia_id,
                    bloque.tema_id,
                    bloque.componente_practico_id,
                    bloque.titulo,
                    bloque.subtitulo,
                ),
            )

    def _load_plan_y_calendario(
        self, cur: psycopg.Cursor, aspirante_id: UUID
    ) -> PlanConCalendarioResponse | None:
        cur.execute(
            """
            SELECT id, estado, fecha_inicio, fecha_primer_examen, horizonte_tipo, fases, reparto_objetivos
            FROM public.planes_estudio
            WHERE aspirante_id = %s AND estado <> 'archivado'
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (aspirante_id,),
        )
        plan_row = cur.fetchone()
        if plan_row is None:
            return None

        plan_id = plan_row[0]
        cur.execute(
            """
            SELECT id, semana_inicio, resumen_ajuste
            FROM public.calendarios_semanales
            WHERE aspirante_id = %s AND plan_id = %s
            ORDER BY semana_inicio DESC
            LIMIT 1
            """,
            (aspirante_id, plan_id),
        )
        cal_row = cur.fetchone()
        if cal_row is None:
            return None

        cal_id = cal_row[0]
        calendario = self._load_calendario_by_id(cur, cal_id)

        return PlanConCalendarioResponse(
            plan=PlanEstudioOut(
                id=plan_id,
                estado=plan_row[1],
                fecha_inicio=plan_row[2],
                fecha_primer_examen=plan_row[3],
                horizonte_tipo=plan_row[4],
                fases=[FasePlanOut.model_validate(f) for f in (plan_row[5] or [])],
                reparto_objetivos=RepartoObjetivosOut.model_validate(plan_row[6] or {}),
            ),
            calendario=calendario,
        )

    def get_plan_y_calendario(self, aspirante_id: UUID) -> PlanConCalendarioResponse | None:
        self.aplicar_reajustes_automaticos(aspirante_id)
        with self._pool.connection() as conn, conn.cursor() as cur:
            return self._load_plan_y_calendario(cur, aspirante_id)

    def regenerar_plan_y_calendario(
        self, aspirante_id: UUID, *, hoy: date | None = None
    ) -> PlanConCalendarioResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                result = self._generate_and_save_plan_in_tx(
                    cur, aspirante_id, hoy=hoy or date.today()
                )
            conn.commit()
        return result

    def close(self) -> None:
        self._pool.close()
