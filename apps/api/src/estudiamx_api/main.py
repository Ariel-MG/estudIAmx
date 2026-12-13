from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from estudiamx_api.auth import AuthenticatedClaims, SupabaseJWTVerifier
from estudiamx_api.config import Settings
from estudiamx_api.dependencies import get_repository, get_whitelisted_claims
from estudiamx_api.maia.prompts import LIMITE_TURNOS
from estudiamx_api.maia.servicio import (
    MENSAJE_SIMULACRO,
    ConsultaNoPermitida,
    HiloAgotado,
    HiloNoEncontrado,
    MaiaService,
    TurnoReservado,
    crear_servicio_maia,
)
from estudiamx_api.maia.sse import serializar_eventos
from estudiamx_api.material.almacen import ErrorAlmacen
from estudiamx_api.material.modelos import Material
from estudiamx_api.material.servicio import (
    MaterialInvalido,
    MaterialNoEncontrado,
    MaterialNoListo,
    MaterialService,
    crear_servicio_material,
)
from estudiamx_api.patrones_ops import ReajusteYaResuelto
from estudiamx_api.repository import (
    AspiranteRepository,
    InMemoryAspiranteRepository,
    PostgresAspiranteRepository,
)
from estudiamx_api.schemas import (
    ActualizarEntradaErrorRequest,
    AntiDeudaResponse,
    AreaDivisionOut,
    AspiranteProfile,
    AspiranteUpdate,
    CalendarioSemanalOut,
    CarreraOut,
    CerrarPracticaRequest,
    CerrarPracticaResponse,
    CompletarBloqueRequest,
    CompletarBloqueResponse,
    CompletarDiagnosticoRequest,
    CompletarDiagnosticoResponse,
    ConfirmarRevisionRequest,
    ConfirmarRevisionResponse,
    CrearPuntoControlRequest,
    CuadernoErroresResponse,
    DiagnosticoResumenResponse,
    EntradaErrorOut,
    EntrevistaResponse,
    EntrevistaUpsertRequest,
    EstadoEntradaError,
    EstadoMaiaResponse,
    ExamenDetalleOut,
    FechaReferenciaRequest,
    FichaConceptoOut,
    FinalizarSimulacroRequest,
    FinalizarSimulacroResponse,
    HealthResponse,
    IniciarDiagnosticoResponse,
    IniciarPracticaRequest,
    IniciarPracticaResponse,
    IniciarRepasoErroresRequest,
    IniciarRepasoErroresResponse,
    IniciarSimulacroRequest,
    IniciarSimulacroResponse,
    InstitucionOut,
    IntentoPracticaRequest,
    IntentoPracticaResponse,
    MaterialPersonalListaResponse,
    MaterialPersonalOut,
    MateriaTaxonomiaOut,
    MicroAjusteResponse,
    MoverBloqueRequest,
    PatronesYReajustesResponse,
    PlanConCalendarioResponse,
    PresentarObjetivoResponse,
    ProgresoSimulacroRequest,
    ProgresoSimulacroResponse,
    PuntoControlOut,
    RazonEntradaError,
    ReajustePlanOut,
    RecalcularPausaResponse,
    ReportarReactivoRequest,
    ReportarReactivoResponse,
    ResolverPuntoControlRequest,
    ResolverPuntoControlResponse,
    ResponderRepasoErrorRequest,
    ResponderRepasoErrorResponse,
    SesionLibreRequest,
    SesionLibreResponse,
    SimulacroResumenOut,
    SincronizarIntentosRequest,
    SincronizarIntentosResponse,
    SolicitudHiloMaia,
    SolicitudHiloMaterial,
)
from estudiamx_api.simulacros_ops import SimulacroCerrado


def create_app(
    *,
    settings: Settings | None = None,
    repository: AspiranteRepository | None = None,
    jwt_verifier: SupabaseJWTVerifier | None = None,
    maia_service: MaiaService | None = None,
    material_service: MaterialService | None = None,
) -> FastAPI:
    effective_settings = settings or Settings()
    owns_repository = repository is None

    if repository is not None:
        effective_repository: AspiranteRepository = repository
    elif effective_settings.database_url:
        effective_repository = PostgresAspiranteRepository(
            effective_settings.database_url,
            fallback_whitelist=effective_settings.pilot_whitelist_set,
        )
    else:
        effective_repository = InMemoryAspiranteRepository(
            whitelisted_emails=effective_settings.pilot_whitelist_set
        )

    effective_verifier = jwt_verifier or SupabaseJWTVerifier(
        jwt_secret=effective_settings.supabase_jwt_secret,
        supabase_url=effective_settings.supabase_url,
        audience=effective_settings.supabase_jwt_aud,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            if owns_repository:
                effective_repository.close()

    app = FastAPI(
        title="estudIAmx API",
        version="0.2.0",
        lifespan=lifespan,
    )
    app.state.settings = effective_settings
    app.state.repository = effective_repository
    app.state.jwt_verifier = effective_verifier
    app.state.maia_service = maia_service or crear_servicio_maia(effective_settings)

    app.state.material_service = material_service or crear_servicio_material(effective_settings)

    _registrar_rutas_maia(app)
    _registrar_rutas_material(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=effective_settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "PATCH", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "CF-Access-Jwt-Assertion"],
    )

    @app.get(
        "/health",
        response_model=HealthResponse,
        responses={503: {"model": HealthResponse}},
        tags=["sistema"],
    )
    def health(
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> HealthResponse | JSONResponse:
        db_status = repo.check_database_health()
        if db_status == "error":
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content=HealthResponse(status="degraded", database="error").model_dump(),
            )
        return HealthResponse(status="ok", database=db_status)

    @app.get("/api/v1/me", response_model=AspiranteProfile, tags=["aspirante"])
    def get_me(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> AspiranteProfile:
        return repo.get_or_create_aspirante(
            aspirante_id=claims.sub,
            email=claims.email,
            default_nombre=claims.nombre_sugerido,
        )

    @app.patch("/api/v1/me", response_model=AspiranteProfile, tags=["aspirante"])
    def patch_me(
        payload: AspiranteUpdate,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> AspiranteProfile:
        return repo.update_aspirante(
            aspirante_id=claims.sub,
            email=claims.email,
            update=payload,
            default_nombre=claims.nombre_sugerido,
        )

    @app.get(
        "/api/v1/catalogo/instituciones",
        response_model=list[InstitucionOut],
        tags=["catalogo"],
    )
    def list_instituciones(
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[InstitucionOut]:
        return repo.list_instituciones()

    @app.get(
        "/api/v1/catalogo/instituciones/{institucion_id}/areas",
        response_model=list[AreaDivisionOut],
        tags=["catalogo"],
    )
    def list_areas(
        institucion_id: UUID,
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[AreaDivisionOut]:
        areas = repo.list_areas_by_institucion(institucion_id)
        if areas is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Institución no encontrada.",
            )
        return areas

    @app.get(
        "/api/v1/catalogo/areas/{area_id}/carreras",
        response_model=list[CarreraOut],
        tags=["catalogo"],
    )
    def list_carreras(
        area_id: UUID,
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[CarreraOut]:
        carreras = repo.list_carreras_by_area(area_id)
        if carreras is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Área o División no encontrada.",
            )
        return carreras

    @app.get(
        "/api/v1/catalogo/carreras/{carrera_id}/examen",
        response_model=ExamenDetalleOut,
        tags=["catalogo"],
    )
    def get_carrera_examen(
        carrera_id: UUID,
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> ExamenDetalleOut:
        examen = repo.get_examen_by_carrera(carrera_id)
        if examen is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Carrera o Examen de admisión no encontrado.",
            )
        return examen

    @app.get(
        "/api/v1/catalogo/materias",
        response_model=list[MateriaTaxonomiaOut],
        tags=["catalogo"],
    )
    def list_materias(
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[MateriaTaxonomiaOut]:
        return repo.list_materias_taxonomia()

    @app.get(
        "/api/v1/entrevista",
        response_model=EntrevistaResponse,
        tags=["entrevista"],
    )
    def get_entrevista(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> EntrevistaResponse:
        return repo.get_entrevista(claims.sub)

    @app.put(
        "/api/v1/entrevista",
        response_model=EntrevistaResponse,
        tags=["entrevista"],
    )
    def put_entrevista(
        payload: EntrevistaUpsertRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> EntrevistaResponse:
        try:
            return repo.upsert_entrevista(
                aspirante_id=claims.sub,
                email=claims.email,
                payload=payload,
                default_nombre=claims.nombre_sugerido,
            )
        except psycopg.errors.ForeignKeyViolation as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Alguna Carrera o Materia indicada no existe en el catálogo oficial.",
            ) from exc

    @app.get(
        "/api/v1/plan",
        response_model=PlanConCalendarioResponse,
        tags=["plan"],
    )
    def get_plan(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> PlanConCalendarioResponse:
        plan = repo.get_plan_y_calendario(claims.sub)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Completa tu Entrevista inicial para generar tu Plan de estudio.",
            )
        return plan

    @app.post(
        "/api/v1/plan/regenerar",
        response_model=PlanConCalendarioResponse,
        tags=["plan"],
    )
    def regenerar_plan(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> PlanConCalendarioResponse:
        plan = repo.regenerar_plan_y_calendario(claims.sub)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Completa tu Entrevista inicial antes de regenerar tu Plan de estudio.",
            )
        return plan

    # -----------------------------------------------------------------------
    # Ticket 06: Calendario diario, sesiones, anti-deuda y cierre de objetivo
    # -----------------------------------------------------------------------
    @app.post(
        "/api/v1/calendario/bloques/{bloque_id}/mover",
        response_model=CalendarioSemanalOut,
        tags=["calendario"],
    )
    def mover_bloque(
        bloque_id: UUID,
        payload: MoverBloqueRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> CalendarioSemanalOut:
        cal = repo.mover_bloque(claims.sub, bloque_id, payload)
        if cal is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bloque de estudio no encontrado.",
            )
        return cal

    @app.post(
        "/api/v1/calendario/bloques/{bloque_id}/completar",
        response_model=CompletarBloqueResponse,
        tags=["calendario"],
    )
    def completar_bloque(
        bloque_id: UUID,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
        payload: CompletarBloqueRequest | None = None,
    ) -> CompletarBloqueResponse:
        res = repo.completar_bloque(claims.sub, bloque_id, payload or CompletarBloqueRequest())
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bloque de estudio no encontrado.",
            )
        return res

    @app.post(
        "/api/v1/sesiones/libres",
        response_model=SesionLibreResponse,
        tags=["calendario"],
    )
    def registrar_sesion_libre(
        payload: SesionLibreRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> SesionLibreResponse:
        return repo.registrar_sesion_libre(claims.sub, payload)

    @app.post(
        "/api/v1/calendario/aplicar-anti-deuda",
        response_model=AntiDeudaResponse,
        tags=["calendario"],
    )
    def aplicar_anti_deuda(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
        payload: FechaReferenciaRequest | None = None,
    ) -> AntiDeudaResponse:
        res = repo.aplicar_anti_deuda(
            claims.sub,
            fecha_referencia=payload.fecha_referencia if payload else None,
        )
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No existe un Calendario semanal activo.",
            )
        return res

    @app.post(
        "/api/v1/calendario/recalcular-tras-pausa",
        response_model=RecalcularPausaResponse,
        tags=["calendario"],
    )
    def recalcular_tras_pausa(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
        payload: FechaReferenciaRequest | None = None,
    ) -> RecalcularPausaResponse:
        res = repo.recalcular_tras_pausa(
            claims.sub,
            fecha_referencia=payload.fecha_referencia if payload else None,
        )
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Completa tu Entrevista inicial para recalcular tu calendario.",
            )
        return res

    @app.post(
        "/api/v1/objetivos/{objetivo_id}/presentar",
        response_model=PresentarObjetivoResponse,
        tags=["objetivos"],
    )
    def presentar_objetivo(
        objetivo_id: UUID,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> PresentarObjetivoResponse:
        res = repo.presentar_objetivo(claims.sub, objetivo_id)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Objetivo de admisión no encontrado.",
            )
        return res

    # -----------------------------------------------------------------------
    # Ticket 08: Diagnóstico fraccionado y Puntos de control
    # -----------------------------------------------------------------------
    @app.get(
        "/api/v1/diagnostico/resumen",
        response_model=DiagnosticoResumenResponse,
        tags=["diagnostico"],
    )
    def get_diagnostico_resumen(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> DiagnosticoResumenResponse:
        return repo.get_diagnostico_resumen(claims.sub)

    @app.post(
        "/api/v1/diagnostico/materias/{materia_id}/iniciar",
        response_model=IniciarDiagnosticoResponse,
        tags=["diagnostico"],
    )
    def iniciar_diagnostico(
        materia_id: UUID,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> IniciarDiagnosticoResponse:
        res = repo.iniciar_diagnostico_materia(claims.sub, materia_id)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Materia no encontrada o sin reactivos publicados disponibles.",
            )
        return res

    @app.post(
        "/api/v1/diagnostico/bloques/{diagnostico_bloque_id}/completar",
        response_model=CompletarDiagnosticoResponse,
        tags=["diagnostico"],
    )
    def completar_diagnostico(
        diagnostico_bloque_id: UUID,
        payload: CompletarDiagnosticoRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> CompletarDiagnosticoResponse:
        res = repo.completar_diagnostico_bloque(claims.sub, diagnostico_bloque_id, payload)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bloque de diagnóstico no encontrado.",
            )
        return res

    @app.post(
        "/api/v1/puntos-control",
        response_model=PuntoControlOut,
        tags=["diagnostico"],
    )
    def crear_punto_control(
        payload: CrearPuntoControlRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> PuntoControlOut:
        pc = repo.crear_punto_control(claims.sub, payload)
        if pc is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Objetivo de admisión no encontrado.",
            )
        return pc

    @app.post(
        "/api/v1/puntos-control/{punto_control_id}/resolver",
        response_model=ResolverPuntoControlResponse,
        tags=["diagnostico"],
    )
    def resolver_punto_control(
        punto_control_id: UUID,
        payload: ResolverPuntoControlRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> ResolverPuntoControlResponse:
        res = repo.resolver_punto_control(claims.sub, punto_control_id, payload)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Punto de control no encontrado.",
            )
        return res

    # -----------------------------------------------------------------------
    # Ticket 09: Modo foco de Práctica, Ficha de concepto y cuarentena
    # -----------------------------------------------------------------------
    @app.get(
        "/api/v1/temas/{tema_id}/ficha",
        response_model=FichaConceptoOut,
        tags=["practica"],
    )
    def get_ficha_tema(
        tema_id: UUID,
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> FichaConceptoOut:
        ficha = repo.get_ficha_tema(tema_id)
        if ficha is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ficha de concepto no encontrada para este Tema.",
            )
        return ficha

    @app.post(
        "/api/v1/practica/iniciar",
        response_model=IniciarPracticaResponse,
        tags=["practica"],
    )
    def iniciar_practica(
        payload: IniciarPracticaRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> IniciarPracticaResponse:
        res = repo.iniciar_practica(claims.sub, payload)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tema no encontrado o sin reactivos publicados disponibles.",
            )
        return res

    @app.post(
        "/api/v1/practica/{practica_sesion_id}/intentos",
        response_model=IntentoPracticaResponse,
        tags=["practica"],
    )
    def registrar_intento_practica(
        practica_sesion_id: UUID,
        payload: IntentoPracticaRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> IntentoPracticaResponse:
        res = repo.registrar_intento_practica(claims.sub, practica_sesion_id, payload)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sesión de práctica o Reactivo no encontrado.",
            )
        return res

    @app.post(
        "/api/v1/practica/sincronizar",
        response_model=SincronizarIntentosResponse,
        tags=["practica"],
    )
    def sincronizar_intentos_practica(
        payload: SincronizarIntentosRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> SincronizarIntentosResponse:
        return repo.sincronizar_intentos_practica(claims.sub, payload)

    @app.post(
        "/api/v1/practica/{practica_sesion_id}/cerrar",
        response_model=CerrarPracticaResponse,
        tags=["practica"],
    )
    def cerrar_practica(
        practica_sesion_id: UUID,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
        payload: CerrarPracticaRequest | None = None,
    ) -> CerrarPracticaResponse:
        res = repo.cerrar_practica(
            claims.sub, practica_sesion_id, payload or CerrarPracticaRequest()
        )
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sesión de práctica no encontrada.",
            )
        return res

    @app.post(
        "/api/v1/reactivos/{reactivo_id}/reportar",
        response_model=ReportarReactivoResponse,
        tags=["practica"],
    )
    def reportar_reactivo(
        reactivo_id: UUID,
        payload: ReportarReactivoRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> ReportarReactivoResponse:
        res = repo.reportar_reactivo(claims.sub, reactivo_id, payload)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reactivo no encontrado.",
            )
        return res

    # -----------------------------------------------------------------------
    # Ticket 10: Cuaderno de errores y repaso diferido (>=24h)
    # -----------------------------------------------------------------------
    @app.get(
        "/api/v1/errores",
        response_model=CuadernoErroresResponse,
        tags=["errores"],
    )
    def get_errores(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
        materia_id: UUID | None = None,
        tema_id: UUID | None = None,
        institucion_id: UUID | None = None,
        razon: RazonEntradaError | None = None,
        estado: EstadoEntradaError | None = None,
    ) -> CuadernoErroresResponse:
        return repo.list_entradas_error(
            claims.sub,
            materia_id=materia_id,
            tema_id=tema_id,
            institucion_id=institucion_id,
            razon=razon,
            estado=estado,
        )

    @app.patch(
        "/api/v1/errores/{entrada_id}",
        response_model=EntradaErrorOut,
        tags=["errores"],
    )
    def patch_entrada_error(
        entrada_id: UUID,
        payload: ActualizarEntradaErrorRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> EntradaErrorOut:
        entrada = repo.actualizar_entrada_error(claims.sub, entrada_id, payload)
        if entrada is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Entrada de error no encontrada.",
            )
        return entrada

    @app.post(
        "/api/v1/errores/repaso/iniciar",
        response_model=IniciarRepasoErroresResponse,
        tags=["errores"],
    )
    def iniciar_repaso_errores(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
        payload: IniciarRepasoErroresRequest | None = None,
    ) -> IniciarRepasoErroresResponse:
        limite = payload.limite if payload is not None else 10
        return repo.iniciar_repaso_errores(claims.sub, limite=limite)

    @app.post(
        "/api/v1/errores/repaso/responder",
        response_model=ResponderRepasoErrorResponse,
        tags=["errores"],
    )
    def responder_repaso_error(
        payload: ResponderRepasoErrorRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> ResponderRepasoErrorResponse:
        res = repo.responder_repaso_error(claims.sub, payload)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Entrada de error o Reactivo no encontrado.",
            )
        return res

    # -----------------------------------------------------------------------
    # Ticket 12: Simulacros completos por Institución y revisión desacoplada
    # -----------------------------------------------------------------------
    @app.get(
        "/api/v1/simulacros",
        response_model=list[SimulacroResumenOut],
        tags=["simulacros"],
    )
    def listar_simulacros(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> list[SimulacroResumenOut]:
        return repo.listar_simulacros(claims.sub)

    @app.post(
        "/api/v1/simulacros/iniciar",
        response_model=IniciarSimulacroResponse,
        tags=["simulacros"],
    )
    def iniciar_simulacro(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
        payload: IniciarSimulacroRequest | None = None,
    ) -> IniciarSimulacroResponse:
        res = repo.iniciar_simulacro(claims.sub, payload or IniciarSimulacroRequest())
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Examen de admisión no encontrado o sin reactivos publicados.",
            )
        return res

    @app.patch(
        "/api/v1/simulacros/{simulacro_id}/progreso",
        response_model=ProgresoSimulacroResponse,
        tags=["simulacros"],
    )
    def guardar_progreso_simulacro(
        simulacro_id: UUID,
        payload: ProgresoSimulacroRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> ProgresoSimulacroResponse:
        try:
            res = repo.guardar_progreso_simulacro(claims.sub, simulacro_id, payload)
        except SimulacroCerrado as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Simulacro no encontrado.",
            )
        return res

    @app.post(
        "/api/v1/simulacros/{simulacro_id}/finalizar",
        response_model=FinalizarSimulacroResponse,
        tags=["simulacros"],
    )
    def finalizar_simulacro(
        simulacro_id: UUID,
        payload: FinalizarSimulacroRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> FinalizarSimulacroResponse:
        res = repo.finalizar_simulacro(claims.sub, simulacro_id, payload)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Simulacro no encontrado.",
            )
        return res

    # -----------------------------------------------------------------------
    # Ticket 13: Patrones de fallo, intervenciones y reajuste en dos velocidades
    # -----------------------------------------------------------------------
    @app.get(
        "/api/v1/patrones",
        response_model=PatronesYReajustesResponse,
        tags=["patrones"],
    )
    def get_patrones(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> PatronesYReajustesResponse:
        return repo.get_patrones_y_reajustes(claims.sub)

    @app.post(
        "/api/v1/plan/micro-ajuste-semanal",
        response_model=MicroAjusteResponse,
        tags=["patrones"],
    )
    def ejecutar_micro_ajuste_semanal(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> MicroAjusteResponse:
        res = repo.ejecutar_micro_ajuste_semanal(claims.sub)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Completa tu Entrevista inicial antes de ejecutar el micro-ajuste.",
            )
        return res

    @app.post(
        "/api/v1/plan/revision-estructural",
        response_model=ReajustePlanOut,
        tags=["patrones"],
    )
    def proponer_revision_estructural(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> ReajustePlanOut:
        res = repo.proponer_revision_estructural(claims.sub)
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No existe un Plan de estudio activo para revisar.",
            )
        return res

    @app.post(
        "/api/v1/plan/revision-estructural/{reajuste_id}/confirmar",
        response_model=ConfirmarRevisionResponse,
        tags=["patrones"],
    )
    def confirmar_revision_estructural(
        reajuste_id: UUID,
        payload: ConfirmarRevisionRequest,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> ConfirmarRevisionResponse:
        try:
            res = repo.confirmar_revision_estructural(
                claims.sub, reajuste_id, confirmar=payload.confirmar
            )
        except ReajusteYaResuelto as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        if res is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Propuesta de revisión estructural no encontrada.",
            )
        return res

    return app

def _registrar_rutas_maia(app: FastAPI) -> None:
    """Mini-hilos contextuales de MaIA. Aislados: si fallan, el resto de la API sigue igual."""

    @app.get("/api/v1/maia/estado", response_model=EstadoMaiaResponse, tags=["maia"])
    def estado_maia(
        _claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    ) -> EstadoMaiaResponse:
        servicio: MaiaService = app.state.maia_service
        try:
            disponible, motivo = servicio.estado()
        except (psycopg.Error, OSError):
            disponible, motivo = False, "sin_proveedor"
        return EstadoMaiaResponse(
            disponible=disponible,
            motivo=motivo,  # type: ignore[arg-type]
            limites_turnos=dict(LIMITE_TURNOS),
        )

    @app.post("/api/v1/maia/hilos/mensajes", tags=["maia"])
    def enviar_mensaje_maia(
        payload: SolicitudHiloMaia,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> StreamingResponse:
        servicio: MaiaService = app.state.maia_service
        ctx = payload.contexto
        if ctx.tipo == "material_personal":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Las consultas sobre Material personal se hacen desde ese PDF.",
            )
        if ctx.tipo == "reactivo":
            # El servidor decide si hay un Simulacro en curso; no se confía en el cliente.
            bloqueados = repo.reactivos_en_simulacro_en_curso(claims.sub)
            if bloqueados is not None and (
                ctx.referencia_id is None or ctx.referencia_id in bloqueados
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, detail=MENSAJE_SIMULACRO
                )
        repo.get_or_create_aspirante(
            aspirante_id=claims.sub, email=claims.email, default_nombre=claims.nombre_sugerido
        )
        reservado = _abrir_turno(servicio, claims.sub, payload)
        return StreamingResponse(
            serializar_eventos(servicio.responder(claims.sub, payload, reservado)),
            media_type="text/event-stream",
            headers=_SSE_HEADERS,
        )


def _abrir_turno(
    servicio: MaiaService, aspirante_id: UUID, solicitud: SolicitudHiloMaia
) -> TurnoReservado:
    """Reserva el turno en servidor antes de abrir el stream (los rechazos son HTTP, no SSE)."""
    try:
        return servicio.abrir_turno(aspirante_id, solicitud)
    except HiloAgotado as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except HiloNoEncontrado as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConsultaNoPermitida as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except (psycopg.Error, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MaIA no está disponible por ahora. Puedes seguir estudiando sin interrupciones.",
        ) from exc


_SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}


def _material_out(material: Material) -> MaterialPersonalOut:
    return MaterialPersonalOut(
        id=material.id,
        nombre_archivo=material.nombre_archivo,
        tamano_bytes=material.tamano_bytes,
        estado=material.estado,
        paginas=material.paginas,
        fragmentos=material.fragmentos,
        error=material.error,
        creado_at=material.creado_at,
        procesado_at=material.procesado_at,
    )


def _registrar_rutas_material(app: FastAPI) -> None:
    """Material personal privado: cada ruta usa el `sub` del JWT; nunca un id de Aspirante del
    cliente. Un material ajeno responde 404, igual que uno inexistente."""

    def _servicio() -> MaterialService:
        return app.state.material_service

    def _no_encontrado() -> HTTPException:
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material personal no encontrado.")

    @app.get(
        "/api/v1/material-personal",
        response_model=MaterialPersonalListaResponse,
        tags=["material-personal"],
    )
    def listar_material(
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    ) -> MaterialPersonalListaResponse:
        servicio = _servicio()
        return MaterialPersonalListaResponse(
            materiales=[_material_out(m) for m in servicio.listar(claims.sub)],
            max_materiales=servicio.config.max_materiales,
            max_mb=servicio.config.max_bytes // (1024 * 1024),
        )

    @app.post(
        "/api/v1/material-personal",
        response_model=MaterialPersonalOut,
        status_code=status.HTTP_202_ACCEPTED,
        tags=["material-personal"],
    )
    async def subir_material(
        request: Request,
        nombre: str,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
        repo: Annotated[AspiranteRepository, Depends(get_repository)],
    ) -> MaterialPersonalOut:
        servicio = _servicio()
        limite = servicio.config.max_bytes
        demasiado_grande = HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"El PDF supera el límite de {limite // (1024 * 1024)} MB.",
        )
        declarado = request.headers.get("content-length")
        if declarado and declarado.isdigit() and int(declarado) > limite:
            raise demasiado_grande
        cuerpo = bytearray()
        async for parte in request.stream():
            cuerpo += parte
            if len(cuerpo) > limite:
                raise demasiado_grande
        # El material referencia al Aspirante (FK): garantiza su registro antes de guardar.
        await run_in_threadpool(
            repo.get_or_create_aspirante,
            aspirante_id=claims.sub,
            email=claims.email,
            default_nombre=claims.nombre_sugerido,
        )
        try:
            material = await run_in_threadpool(
                servicio.subir,
                claims.sub,
                nombre_archivo=nombre,
                contenido=bytes(cuerpo),
                tipo=request.headers.get("content-type", ""),
            )
        except MaterialInvalido as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
        except ErrorAlmacen as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No pudimos guardar el PDF. Intenta de nuevo en un momento.",
            ) from exc
        return _material_out(material)

    @app.get(
        "/api/v1/material-personal/{material_id}",
        response_model=MaterialPersonalOut,
        tags=["material-personal"],
    )
    def obtener_material(
        material_id: UUID,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    ) -> MaterialPersonalOut:
        try:
            return _material_out(_servicio().obtener(claims.sub, material_id))
        except MaterialNoEncontrado as exc:
            raise _no_encontrado() from exc

    @app.delete(
        "/api/v1/material-personal/{material_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["material-personal"],
    )
    def eliminar_material(
        material_id: UUID,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    ) -> None:
        try:
            _servicio().eliminar(claims.sub, material_id)
            # Los mini-hilos sobre ese PDF contienen su texto privado: se borran con él.
            maia: MaiaService = app.state.maia_service
            with contextlib.suppress(psycopg.Error, OSError):
                maia.hilos.olvidar_referencia(claims.sub, "material_personal", str(material_id))
        except MaterialNoEncontrado as exc:
            raise _no_encontrado() from exc
        except ErrorAlmacen as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No pudimos borrar el archivo. Intenta de nuevo; no se borró nada.",
            ) from exc

    @app.post("/api/v1/material-personal/{material_id}/maia", tags=["material-personal"])
    def consultar_material_maia(
        material_id: UUID,
        payload: SolicitudHiloMaterial,
        claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    ) -> StreamingResponse:
        maia: MaiaService = app.state.maia_service
        try:
            material, _ = _servicio().contexto_consulta(claims.sub, material_id, payload.pregunta)
        except MaterialNoEncontrado as exc:
            raise _no_encontrado() from exc
        except MaterialNoListo as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

        solicitud = SolicitudHiloMaia(
            contexto={
                "tipo": "material_personal",
                "titulo": material.nombre_archivo[:160],
                "referencia_id": str(material.id),
            },
            hilo_id=payload.hilo_id,
            pregunta=payload.pregunta,
        )
        reservado = _abrir_turno(maia, claims.sub, solicitud)
        # La búsqueda usa las preguntas previas del hilo guardadas en servidor.
        consulta = " ".join(
            [*(t.texto for t in reservado.historial if t.rol == "aspirante"), payload.pregunta]
        )
        try:
            _, fragmentos = _servicio().contexto_consulta(claims.sub, material_id, consulta)
        except (MaterialNoEncontrado, MaterialNoListo) as exc:
            maia.hilos.liberar_turno(claims.sub, reservado.hilo_id)
            raise _no_encontrado() from exc
        documento = "\n\n".join(f"[p. {f.pagina}] {f.texto}" for f in fragmentos)
        return StreamingResponse(
            serializar_eventos(
                maia.responder(claims.sub, solicitud, reservado, documento=documento)
            ),
            media_type="text/event-stream",
            headers=_SSE_HEADERS,
        )

app = create_app()
