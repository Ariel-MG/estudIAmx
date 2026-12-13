import { ApiClient, ApiError, AspirantePerfil, TemaPreferido } from '../types/auth';
import {
  AreaCatalogo,
  CarreraCatalogo,
  ExamenDetalleCatalogo,
  InstitucionCatalogo,
  MateriaTaxonomiaCatalogo,
} from '../types/catalogo';
import {
  CompletarDiagnosticoResponse,
  DecisionPuntoControl,
  DiagnosticoRespuestaInput,
  DiagnosticoResumenResponse,
  IniciarDiagnosticoResponse,
  PuntoControlItem,
} from '../types/diagnostico';
import { EntrevistaResponse, EntrevistaUpdatePayload } from '../types/entrevista';
import {
  EntradaErrorItem,
  ErroresFilters,
  ErroresListResponse,
  IniciarRepasoErroresResponse,
  RazonError,
  ResponderRepasoErrorPayload,
  ResponderRepasoErrorResponse,
} from '../types/errores';
import {
  ConfirmarRevisionResponse,
  MicroAjusteResponse,
  PatronesYReajustesResponse,
  ReajustePlanItem,
} from '../types/patrones';
import {
  AplicarAntiDeudaResponse,
  CalendarioSemanal,
  CompletarBloquePayload,
  CompletarBloqueResponse,
  MoverBloquePayload,
  PlanCalendarioResponse,
  PresentarObjetivoResponse,
  SesionLibrePayload,
  SesionLibreResponse,
} from '../types/plan';
import {
  CerrarPracticaResponse,
  FichaTemaResponse,
  IniciarPracticaPayload,
  IniciarPracticaResponse,
  RegistrarIntentoPayload,
  RegistrarIntentoResponse,
  ReportarReactivoResponse,
  SincronizarIntentoItem,
  SincronizarIntentosResponse,
} from '../types/practica';
import {
  FinalizarSimulacroPayload,
  FinalizarSimulacroResponse,
  IniciarSimulacroResponse,
  ProgresoSimulacroPayload,
  SimulacroHistorialItem,
} from '../types/simulacro';

import { MaterialPersonal, MaterialPersonalLista } from '../types/material';
import { streamMaiaHilo, streamMaiaMaterial } from './maiaClient';

const DEFAULT_API_BASE_URL = 'http://localhost:8000';

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (typeof configured === 'string' && configured.trim().length > 0) {
    return configured.trim().replace(/\/+$/, '');
  }
  return DEFAULT_API_BASE_URL;
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown };
    if (typeof data.detail === 'string' && data.detail.trim().length > 0) {
      return data.detail;
    }
  } catch {
    // Ignore non-JSON error bodies
  }
  return response.statusText || `Error ${response.status}`;
}

export function createApiClient(
  baseUrl: string = getApiBaseUrl(),
  fetchFn: typeof fetch = fetch,
): ApiClient {
  const normalizedBase = baseUrl.replace(/\/+$/, '');

  async function authorizedRequest<T>(
    method: 'GET' | 'PATCH' | 'PUT' | 'POST',
    path: string,
    accessToken: string,
    body?: unknown,
  ): Promise<T> {
    const headers: Record<string, string> = {
      Authorization: `Bearer ${accessToken}`,
    };
    const init: RequestInit = { method, headers };

    if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }

    const response = await fetchFn(`${normalizedBase}${path}`, init);

    if (!response.ok) {
      const detail = await parseErrorDetail(response);
      throw new ApiError(response.status, detail);
    }

    return (await response.json()) as T;
  }

  async function rawRequest(
    method: 'POST' | 'DELETE',
    path: string,
    accessToken: string,
    init: { body?: BodyInit; contentType?: string } = {},
  ): Promise<Response> {
    const headers: Record<string, string> = { Authorization: `Bearer ${accessToken}` };
    if (init.contentType) headers['Content-Type'] = init.contentType;
    const response = await fetchFn(`${normalizedBase}${path}`, {
      method,
      headers,
      body: init.body,
    });
    if (!response.ok) {
      throw new ApiError(response.status, await parseErrorDetail(response));
    }
    return response;
  }

  return {
    listarMaterial(accessToken) {
      return authorizedRequest<MaterialPersonalLista>('GET', '/api/v1/material-personal', accessToken);
    },

    async subirMaterial(accessToken, archivo) {
      // Cuerpo binario directo (application/pdf): sin multipart ni copia en memoria extra.
      const response = await rawRequest(
        'POST',
        `/api/v1/material-personal?nombre=${encodeURIComponent(archivo.name)}`,
        accessToken,
        { body: archivo, contentType: 'application/pdf' },
      );
      return (await response.json()) as MaterialPersonal;
    },

    async eliminarMaterial(accessToken, materialId) {
      await rawRequest(
        'DELETE',
        `/api/v1/material-personal/${encodeURIComponent(materialId)}`,
        accessToken,
      );
    },

    streamMaiaMaterial(accessToken, materialId, solicitud, options) {
      return streamMaiaMaterial(accessToken, materialId, solicitud, {
        baseUrl: normalizedBase,
        fetchFn,
        signal: options?.signal,
      });
    },

    streamMaiaHilo(accessToken, solicitud, options) {
      return streamMaiaHilo(accessToken, solicitud, {
        baseUrl: normalizedBase,
        fetchFn,
        signal: options?.signal,
      });
    },

    getMe(accessToken: string): Promise<AspirantePerfil> {
      return authorizedRequest<AspirantePerfil>('GET', '/api/v1/me', accessToken);
    },

    updateTheme(accessToken: string, tema: TemaPreferido): Promise<AspirantePerfil> {
      return authorizedRequest<AspirantePerfil>('PATCH', '/api/v1/me', accessToken, {
        tema_preferido: tema,
      });
    },

    getInstituciones(accessToken: string): Promise<InstitucionCatalogo[]> {
      return authorizedRequest<InstitucionCatalogo[]>(
        'GET',
        '/api/v1/catalogo/instituciones',
        accessToken,
      );
    },

    getAreas(accessToken: string, institucionId: string): Promise<AreaCatalogo[]> {
      return authorizedRequest<AreaCatalogo[]>(
        'GET',
        `/api/v1/catalogo/instituciones/${encodeURIComponent(institucionId)}/areas`,
        accessToken,
      );
    },

    getCarreras(accessToken: string, areaId: string): Promise<CarreraCatalogo[]> {
      return authorizedRequest<CarreraCatalogo[]>(
        'GET',
        `/api/v1/catalogo/areas/${encodeURIComponent(areaId)}/carreras`,
        accessToken,
      );
    },

    getExamenDetalle(accessToken: string, carreraId: string): Promise<ExamenDetalleCatalogo> {
      return authorizedRequest<ExamenDetalleCatalogo>(
        'GET',
        `/api/v1/catalogo/carreras/${encodeURIComponent(carreraId)}/examen`,
        accessToken,
      );
    },

    getMateriasTaxonomia(accessToken: string): Promise<MateriaTaxonomiaCatalogo[]> {
      return authorizedRequest<MateriaTaxonomiaCatalogo[]>(
        'GET',
        '/api/v1/catalogo/materias',
        accessToken,
      );
    },

    getEntrevista(accessToken: string): Promise<EntrevistaResponse> {
      return authorizedRequest<EntrevistaResponse>('GET', '/api/v1/entrevista', accessToken);
    },

    saveEntrevista(
      accessToken: string,
      payload: EntrevistaUpdatePayload,
    ): Promise<EntrevistaResponse> {
      return authorizedRequest<EntrevistaResponse>('PUT', '/api/v1/entrevista', accessToken, payload);
    },

    getPlan(accessToken: string): Promise<PlanCalendarioResponse> {
      return authorizedRequest<PlanCalendarioResponse>('GET', '/api/v1/plan', accessToken);
    },

    regenerarPlan(accessToken: string): Promise<PlanCalendarioResponse> {
      return authorizedRequest<PlanCalendarioResponse>(
        'POST',
        '/api/v1/plan/regenerar',
        accessToken,
      );
    },

    moverBloque(
      accessToken: string,
      bloqueId: string,
      payload: MoverBloquePayload,
    ): Promise<CalendarioSemanal> {
      return authorizedRequest<CalendarioSemanal>(
        'POST',
        `/api/v1/calendario/bloques/${encodeURIComponent(bloqueId)}/mover`,
        accessToken,
        payload,
      );
    },

    completarBloque(
      accessToken: string,
      bloqueId: string,
      payload: CompletarBloquePayload,
    ): Promise<CompletarBloqueResponse> {
      return authorizedRequest<CompletarBloqueResponse>(
        'POST',
        `/api/v1/calendario/bloques/${encodeURIComponent(bloqueId)}/completar`,
        accessToken,
        payload,
      );
    },

    registrarSesionLibre(
      accessToken: string,
      payload: SesionLibrePayload,
    ): Promise<SesionLibreResponse> {
      return authorizedRequest<SesionLibreResponse>(
        'POST',
        '/api/v1/sesiones/libres',
        accessToken,
        payload,
      );
    },

    aplicarAntiDeuda(
      accessToken: string,
      fechaReferencia?: string,
    ): Promise<AplicarAntiDeudaResponse> {
      return authorizedRequest<AplicarAntiDeudaResponse>(
        'POST',
        '/api/v1/calendario/aplicar-anti-deuda',
        accessToken,
        fechaReferencia ? { fecha_referencia: fechaReferencia } : {},
      );
    },

    recalcularTrasPausa(
      accessToken: string,
      fechaReferencia?: string,
    ): Promise<PlanCalendarioResponse> {
      return authorizedRequest<PlanCalendarioResponse>(
        'POST',
        '/api/v1/calendario/recalcular-tras-pausa',
        accessToken,
        fechaReferencia ? { fecha_referencia: fechaReferencia } : {},
      );
    },

    presentarObjetivo(
      accessToken: string,
      objetivoId: string,
    ): Promise<PresentarObjetivoResponse> {
      return authorizedRequest<PresentarObjetivoResponse>(
        'POST',
        `/api/v1/objetivos/${encodeURIComponent(objetivoId)}/presentar`,
        accessToken,
        {},
      );
    },

    getDiagnosticoResumen(accessToken: string): Promise<DiagnosticoResumenResponse> {
      return authorizedRequest<DiagnosticoResumenResponse>(
        'GET',
        '/api/v1/diagnostico/resumen',
        accessToken,
      );
    },

    iniciarDiagnosticoMateria(
      accessToken: string,
      materiaId: string,
    ): Promise<IniciarDiagnosticoResponse> {
      return authorizedRequest<IniciarDiagnosticoResponse>(
        'POST',
        `/api/v1/diagnostico/materias/${encodeURIComponent(materiaId)}/iniciar`,
        accessToken,
        {},
      );
    },

    completarDiagnosticoBloque(
      accessToken: string,
      bloqueId: string,
      respuestas: DiagnosticoRespuestaInput[],
    ): Promise<CompletarDiagnosticoResponse> {
      return authorizedRequest<CompletarDiagnosticoResponse>(
        'POST',
        `/api/v1/diagnostico/bloques/${encodeURIComponent(bloqueId)}/completar`,
        accessToken,
        { respuestas },
      );
    },

    crearPuntoControl(
      accessToken: string,
      payload: { objetivo_id: string; fecha_programada: string },
    ): Promise<PuntoControlItem> {
      return authorizedRequest<PuntoControlItem>(
        'POST',
        '/api/v1/puntos-control',
        accessToken,
        payload,
      );
    },

    resolverPuntoControl(
      accessToken: string,
      puntoControlId: string,
      decision: DecisionPuntoControl,
    ): Promise<PlanCalendarioResponse> {
      return authorizedRequest<PlanCalendarioResponse>(
        'POST',
        `/api/v1/puntos-control/${encodeURIComponent(puntoControlId)}/resolver`,
        accessToken,
        { decision },
      );
    },

    getFichaTema(accessToken: string, temaId: string): Promise<FichaTemaResponse> {
      return authorizedRequest<FichaTemaResponse>(
        'GET',
        `/api/v1/temas/${encodeURIComponent(temaId)}/ficha`,
        accessToken,
      );
    },

    iniciarPractica(
      accessToken: string,
      payload: IniciarPracticaPayload,
    ): Promise<IniciarPracticaResponse> {
      return authorizedRequest<IniciarPracticaResponse>(
        'POST',
        '/api/v1/practica/iniciar',
        accessToken,
        payload,
      );
    },

    registrarIntentoPractica(
      accessToken: string,
      sesionId: string,
      payload: RegistrarIntentoPayload,
    ): Promise<RegistrarIntentoResponse> {
      return authorizedRequest<RegistrarIntentoResponse>(
        'POST',
        `/api/v1/practica/${encodeURIComponent(sesionId)}/intentos`,
        accessToken,
        payload,
      );
    },

    sincronizarIntentosPractica(
      accessToken: string,
      intentos: SincronizarIntentoItem[],
    ): Promise<SincronizarIntentosResponse> {
      return authorizedRequest<SincronizarIntentosResponse>(
        'POST',
        '/api/v1/practica/sincronizar',
        accessToken,
        { intentos },
      );
    },

    cerrarPractica(
      accessToken: string,
      sesionId: string,
      completada: boolean,
    ): Promise<CerrarPracticaResponse> {
      return authorizedRequest<CerrarPracticaResponse>(
        'POST',
        `/api/v1/practica/${encodeURIComponent(sesionId)}/cerrar`,
        accessToken,
        { completada },
      );
    },

    reportarReactivo(
      accessToken: string,
      reactivoId: string,
      motivo: string,
    ): Promise<ReportarReactivoResponse> {
      return authorizedRequest<ReportarReactivoResponse>(
        'POST',
        `/api/v1/reactivos/${encodeURIComponent(reactivoId)}/reportar`,
        accessToken,
        { motivo },
      );
    },

    getErrores(accessToken: string, filters?: ErroresFilters): Promise<ErroresListResponse> {
      const params = new URLSearchParams();
      if (filters?.materia_id) params.set('materia_id', filters.materia_id);
      if (filters?.tema_id) params.set('tema_id', filters.tema_id);
      if (filters?.institucion_id) params.set('institucion_id', filters.institucion_id);
      if (filters?.razon) params.set('razon', filters.razon);
      if (filters?.estado) params.set('estado', filters.estado);
      const qs = params.toString();
      return authorizedRequest<ErroresListResponse>(
        'GET',
        `/api/v1/errores${qs ? `?${qs}` : ''}`,
        accessToken,
      );
    },

    actualizarEntradaError(
      accessToken: string,
      entradaId: string,
      payload: { razon?: RazonError; nota_breve?: string },
    ): Promise<EntradaErrorItem> {
      return authorizedRequest<EntradaErrorItem>(
        'PATCH',
        `/api/v1/errores/${encodeURIComponent(entradaId)}`,
        accessToken,
        payload,
      );
    },

    iniciarRepasoErrores(
      accessToken: string,
      limite: number = 10,
    ): Promise<IniciarRepasoErroresResponse> {
      return authorizedRequest<IniciarRepasoErroresResponse>(
        'POST',
        '/api/v1/errores/repaso/iniciar',
        accessToken,
        { limite },
      );
    },

    responderRepasoError(
      accessToken: string,
      payload: ResponderRepasoErrorPayload,
    ): Promise<ResponderRepasoErrorResponse> {
      return authorizedRequest<ResponderRepasoErrorResponse>(
        'POST',
        '/api/v1/errores/repaso/responder',
        accessToken,
        payload,
      );
    },

    listarSimulacros(accessToken: string): Promise<SimulacroHistorialItem[]> {
      return authorizedRequest<SimulacroHistorialItem[]>('GET', '/api/v1/simulacros', accessToken);
    },

    iniciarSimulacro(
      accessToken: string,
      payload: { objetivo_id?: string; examen_id?: string },
    ): Promise<IniciarSimulacroResponse> {
      return authorizedRequest<IniciarSimulacroResponse>(
        'POST',
        '/api/v1/simulacros/iniciar',
        accessToken,
        payload,
      );
    },

    guardarProgresoSimulacro(
      accessToken: string,
      simulacroId: string,
      payload: ProgresoSimulacroPayload,
    ): Promise<{ ok?: boolean }> {
      return authorizedRequest<{ ok?: boolean }>(
        'PATCH',
        `/api/v1/simulacros/${encodeURIComponent(simulacroId)}/progreso`,
        accessToken,
        payload,
      );
    },

    finalizarSimulacro(
      accessToken: string,
      simulacroId: string,
      payload: FinalizarSimulacroPayload,
    ): Promise<FinalizarSimulacroResponse> {
      return authorizedRequest<FinalizarSimulacroResponse>(
        'POST',
        `/api/v1/simulacros/${encodeURIComponent(simulacroId)}/finalizar`,
        accessToken,
        payload,
      );
    },

    getPatronesYReajustes(accessToken: string): Promise<PatronesYReajustesResponse> {
      return authorizedRequest<PatronesYReajustesResponse>('GET', '/api/v1/patrones', accessToken);
    },

    ejecutarMicroAjusteSemanal(accessToken: string): Promise<MicroAjusteResponse> {
      return authorizedRequest<MicroAjusteResponse>(
        'POST',
        '/api/v1/plan/micro-ajuste-semanal',
        accessToken,
        {},
      );
    },

    proponerRevisionEstructural(accessToken: string): Promise<ReajustePlanItem> {
      return authorizedRequest<ReajustePlanItem>(
        'POST',
        '/api/v1/plan/revision-estructural',
        accessToken,
        {},
      );
    },

    confirmarRevisionEstructural(
      accessToken: string,
      reajusteId: string,
      confirmar: boolean,
    ): Promise<ConfirmarRevisionResponse> {
      return authorizedRequest<ConfirmarRevisionResponse>(
        'POST',
        `/api/v1/plan/revision-estructural/${encodeURIComponent(reajusteId)}/confirmar`,
        accessToken,
        { confirmar },
      );
    },
  };
}
