import type { MaiaStreamFn } from './maia';
import type { MaiaMaterialStreamFn, MaterialPersonal, MaterialPersonalLista } from './material';
import {
  AreaCatalogo,
  CarreraCatalogo,
  ExamenDetalleCatalogo,
  InstitucionCatalogo,
  MateriaTaxonomiaCatalogo,
} from './catalogo';
import {
  CompletarDiagnosticoResponse,
  DecisionPuntoControl,
  DiagnosticoRespuestaInput,
  DiagnosticoResumenResponse,
  IniciarDiagnosticoResponse,
  PuntoControlItem,
} from './diagnostico';
import { EntrevistaResponse, EntrevistaUpdatePayload } from './entrevista';
import {
  EntradaErrorItem,
  ErroresFilters,
  ErroresListResponse,
  IniciarRepasoErroresResponse,
  RazonError,
  ResponderRepasoErrorPayload,
  ResponderRepasoErrorResponse,
} from './errores';
import {
  ConfirmarRevisionResponse,
  MicroAjusteResponse,
  PatronesYReajustesResponse,
  ReajustePlanItem,
} from './patrones';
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
} from './plan';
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
} from './practica';
import {
  FinalizarSimulacroPayload,
  FinalizarSimulacroResponse,
  IniciarSimulacroResponse,
  ProgresoSimulacroPayload,
  SimulacroHistorialItem,
} from './simulacro';

export type TemaPreferido = 'claro' | 'oscuro';

export interface AspirantePerfil {
  aspirante_id: string;
  email: string;
  nombre: string | null;
  tema_preferido: TemaPreferido;
  rol: string;
  entrevista_completada?: boolean;
}

export interface AuthSession {
  accessToken: string;
  email: string;
  /** true mientras el usuario entra con una contraseña temporal y aún no define la suya. */
  debeDefinirPassword?: boolean;
}

export interface AuthClient {
  getSession(): Promise<AuthSession | null>;
  signInWithPassword(email: string, password: string): Promise<AuthSession>;
  /** Define la contraseña propia y marca que ya no es temporal. */
  updatePassword(newPassword: string): Promise<AuthSession>;
  signOut(): Promise<void>;
  onAuthStateChange(callback: (session: AuthSession | null) => void): () => void;
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

export interface ApiClient {
  /** Mini-hilos de MaIA (SSE). Opcional: si falta, MaIA simplemente no aparece. */
  streamMaiaHilo?: MaiaStreamFn;
  /** Material personal privado (PDF). Opcional: sin estas funciones la sección lo indica. */
  listarMaterial?(accessToken: string): Promise<MaterialPersonalLista>;
  subirMaterial?(accessToken: string, archivo: File): Promise<MaterialPersonal>;
  eliminarMaterial?(accessToken: string, materialId: string): Promise<void>;
  streamMaiaMaterial?: MaiaMaterialStreamFn;
  getMe(accessToken: string): Promise<AspirantePerfil>;
  updateTheme(accessToken: string, tema: TemaPreferido): Promise<AspirantePerfil>;
  getInstituciones(accessToken: string): Promise<InstitucionCatalogo[]>;
  getAreas(accessToken: string, institucionId: string): Promise<AreaCatalogo[]>;
  getCarreras(accessToken: string, areaId: string): Promise<CarreraCatalogo[]>;
  getExamenDetalle(accessToken: string, carreraId: string): Promise<ExamenDetalleCatalogo>;
  getMateriasTaxonomia(accessToken: string): Promise<MateriaTaxonomiaCatalogo[]>;
  getEntrevista(accessToken: string): Promise<EntrevistaResponse>;
  saveEntrevista(accessToken: string, payload: EntrevistaUpdatePayload): Promise<EntrevistaResponse>;
  getPlan(accessToken: string): Promise<PlanCalendarioResponse>;
  regenerarPlan(accessToken: string): Promise<PlanCalendarioResponse>;
  moverBloque(
    accessToken: string,
    bloqueId: string,
    payload: MoverBloquePayload,
  ): Promise<CalendarioSemanal>;
  completarBloque(
    accessToken: string,
    bloqueId: string,
    payload: CompletarBloquePayload,
  ): Promise<CompletarBloqueResponse>;
  registrarSesionLibre(
    accessToken: string,
    payload: SesionLibrePayload,
  ): Promise<SesionLibreResponse>;
  aplicarAntiDeuda(
    accessToken: string,
    fechaReferencia?: string,
  ): Promise<AplicarAntiDeudaResponse>;
  recalcularTrasPausa(
    accessToken: string,
    fechaReferencia?: string,
  ): Promise<PlanCalendarioResponse>;
  presentarObjetivo(
    accessToken: string,
    objetivoId: string,
  ): Promise<PresentarObjetivoResponse>;
  getDiagnosticoResumen(accessToken: string): Promise<DiagnosticoResumenResponse>;
  iniciarDiagnosticoMateria(
    accessToken: string,
    materiaId: string,
  ): Promise<IniciarDiagnosticoResponse>;
  completarDiagnosticoBloque(
    accessToken: string,
    bloqueId: string,
    respuestas: DiagnosticoRespuestaInput[],
  ): Promise<CompletarDiagnosticoResponse>;
  crearPuntoControl(
    accessToken: string,
    payload: { objetivo_id: string; fecha_programada: string },
  ): Promise<PuntoControlItem>;
  resolverPuntoControl(
    accessToken: string,
    puntoControlId: string,
    decision: DecisionPuntoControl,
  ): Promise<PlanCalendarioResponse>;
  getFichaTema(accessToken: string, temaId: string): Promise<FichaTemaResponse>;
  iniciarPractica(
    accessToken: string,
    payload: IniciarPracticaPayload,
  ): Promise<IniciarPracticaResponse>;
  registrarIntentoPractica(
    accessToken: string,
    sesionId: string,
    payload: RegistrarIntentoPayload,
  ): Promise<RegistrarIntentoResponse>;
  sincronizarIntentosPractica(
    accessToken: string,
    intentos: SincronizarIntentoItem[],
  ): Promise<SincronizarIntentosResponse>;
  cerrarPractica(
    accessToken: string,
    sesionId: string,
    completada: boolean,
  ): Promise<CerrarPracticaResponse>;
  reportarReactivo(
    accessToken: string,
    reactivoId: string,
    motivo: string,
  ): Promise<ReportarReactivoResponse>;
  getErrores(accessToken: string, filters?: ErroresFilters): Promise<ErroresListResponse>;
  actualizarEntradaError(
    accessToken: string,
    entradaId: string,
    payload: { razon?: RazonError; nota_breve?: string },
  ): Promise<EntradaErrorItem>;
  iniciarRepasoErrores(
    accessToken: string,
    limite?: number,
  ): Promise<IniciarRepasoErroresResponse>;
  responderRepasoError(
    accessToken: string,
    payload: ResponderRepasoErrorPayload,
  ): Promise<ResponderRepasoErrorResponse>;
  listarSimulacros(accessToken: string): Promise<SimulacroHistorialItem[]>;
  iniciarSimulacro(
    accessToken: string,
    payload: { objetivo_id?: string; examen_id?: string },
  ): Promise<IniciarSimulacroResponse>;
  guardarProgresoSimulacro(
    accessToken: string,
    simulacroId: string,
    payload: ProgresoSimulacroPayload,
  ): Promise<{ ok?: boolean }>;
  finalizarSimulacro(
    accessToken: string,
    simulacroId: string,
    payload: FinalizarSimulacroPayload,
  ): Promise<FinalizarSimulacroResponse>;
  getPatronesYReajustes(accessToken: string): Promise<PatronesYReajustesResponse>;
  ejecutarMicroAjusteSemanal(accessToken: string): Promise<MicroAjusteResponse>;
  proponerRevisionEstructural(accessToken: string): Promise<ReajustePlanItem>;
  confirmarRevisionEstructural(
    accessToken: string,
    reajusteId: string,
    confirmar: boolean,
  ): Promise<ConfirmarRevisionResponse>;
}
