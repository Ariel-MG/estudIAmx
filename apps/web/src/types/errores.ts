import { EstimuloTipo } from './reactivo';

export type RazonError =
  | 'no_sabia_concepto'
  | 'error_procedimiento'
  | 'error_lectura'
  | 'confusion_opciones'
  | 'falta_tiempo_atasco';

export type EstadoEntradaError = 'pendiente' | 'superada';

/** Etiqueta visible de cada Razón de error (fuente única para listas, filtros y MaIA). */
export const ETIQUETA_RAZON: Record<RazonError, string> = {
  no_sabia_concepto: 'No sabía el concepto / tema',
  error_procedimiento: 'Error de procedimiento / cálculo',
  error_lectura: 'Error de lectura / trampa',
  confusion_opciones: 'Confusión entre opciones',
  falta_tiempo_atasco: 'Falta de tiempo / atasco',
};

export function etiquetaRazon(razon: string | null | undefined): string {
  if (!razon) return 'Sin razón';
  return ETIQUETA_RAZON[razon as RazonError] ?? razon;
}

export const RAZONES_ERROR: Array<{ value: RazonError; label: string }> = (
  Object.keys(ETIQUETA_RAZON) as RazonError[]
).map((value) => ({ value, label: ETIQUETA_RAZON[value] }));

export interface EntradaErrorItem {
  id: string;
  reactivo_id: string;
  reactivo_enunciado_resumen: string;
  tema_id: string;
  tema_nombre: string;
  materia_id: string;
  materia_nombre: string;
  institucion_id: string | null;
  institucion_nombre: string | null;
  estado: EstadoEntradaError;
  razon: RazonError | null;
  nota_breve: string | null;
  veces_fallado: number;
  ultimo_fallo_at: string;
  elegible_repaso_at: string;
  es_elegible_ahora: boolean;
}

export interface ErroresListResponse {
  total_pendientes: number;
  total_elegibles_repaso: number;
  total_superadas: number;
  entradas: EntradaErrorItem[];
}

export interface ErroresFilters {
  materia_id?: string;
  tema_id?: string;
  institucion_id?: string;
  razon?: RazonError | '';
  estado?: EstadoEntradaError | '';
}

export interface RepasoErrorReactivo {
  id: string;
  tema_id: string;
  examen_referencia_nombre: string;
  estilo_etiqueta: string;
  num_incisos: number;
  tiempo_objetivo_seg: number;
  enunciado_md: string;
  estimulo_tipo: EstimuloTipo;
  estimulo_contenido: string | null;
  opciones: Array<{ clave: string; texto_md: string }>;
}

export interface RepasoErrorQueueItem {
  entrada_error_id: string;
  reactivo_original_id: string;
  es_variacion_equivalente: boolean;
  reactivo: RepasoErrorReactivo;
}

export interface IniciarRepasoErroresResponse {
  total: number;
  items: RepasoErrorQueueItem[];
}

export interface ResponderRepasoErrorPayload {
  entrada_error_id: string;
  reactivo_id: string;
  client_intento_id: string;
  opcion_elegida: string | null;
  tiempo_activo_seg: number;
}

export interface ResponderRepasoErrorResponse {
  entrada_error_id: string;
  estado_nuevo: EstadoEntradaError;
  superada: boolean;
  es_correcto: boolean;
  atasco_tiempo: boolean;
  respuesta_correcta: string;
  explicacion_elegida_md: string;
  explicacion_correcta_md: string;
  desarrollo_paso_a_paso_md: string;
}
