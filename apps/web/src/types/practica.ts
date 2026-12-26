import { EstimuloTipo } from './reactivo';

export interface FichaTemaResponse {
  id: string;
  tema_id: string;
  tema_nombre: string;
  titulo: string;
  idea_central: string;
  desarrollo_md: string;
  formula_latex: string | null;
  ejemplo_resuelto_md: string;
  error_tipico: string;
  palabras_aprox: number;
}

export interface IniciarPracticaPayload {
  tema_id: string;
  bloque_id?: string | null;
  limite?: number;
}

export interface PracticaReactivo {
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

export interface IniciarPracticaResponse {
  practica_sesion_id: string;
  tema_id: string;
  tema_nombre: string;
  bloque_id: string | null;
  ficha_disponible: boolean;
  reactivos: PracticaReactivo[];
}

export interface RegistrarIntentoPayload {
  client_intento_id: string;
  reactivo_id: string;
  opcion_elegida: string | null;
  tiempo_activo_seg: number;
}

export interface RegistrarIntentoResponse {
  intento_id: string;
  client_intento_id: string;
  ya_registrado: boolean;
  es_correcto: boolean;
  atasco_tiempo: boolean;
  respuesta_correcta: string;
  explicacion_elegida_md: string;
  explicacion_correcta_md: string;
  desarrollo_paso_a_paso_md: string;
  dominio_tema_actualizado: number;
  entrada_error_id?: string | null;
}

export interface SincronizarIntentoItem {
  practica_sesion_id: string;
  client_intento_id: string;
  reactivo_id: string;
  opcion_elegida: string | null;
  tiempo_activo_seg: number;
}

export interface SincronizarIntentosResponse {
  sincronizados: number;
  duplicados_omitidos: number;
  resultados: RegistrarIntentoResponse[];
}

export interface CerrarPracticaResponse {
  practica_sesion_id: string;
  estado: 'completada' | 'cerrada_parcial';
  bloque_completado: boolean;
}

export interface ReportarReactivoResponse {
  reporte_id: string;
  reactivo_id: string;
  estado_reactivo: string;
}
