import { EstimuloTipo } from './reactivo';

export interface SimulacroReactivo {
  id: string;
  orden: number;
  tema_id: string;
  materia_id: string;
  materia_nombre: string;
  enunciado_md: string;
  estimulo_tipo: EstimuloTipo;
  estimulo_contenido: string | null;
  opciones: Array<{ clave: string; texto_md: string }>;
}

export interface FrescuraResumen {
  nunca_vistos: number;
  variaciones: number;
  reutilizados: number;
}

export interface IniciarSimulacroResponse {
  simulacro_id: string;
  examen_id: string;
  examen_nombre: string;
  institucion_nombre: string;
  num_incisos: number;
  duracion_oficial_min: number;
  total_reactivos: number;
  iniciado_at: string;
  expira_at: string;
  reactivos: SimulacroReactivo[];
  frescura_resumen: FrescuraResumen;
}

export interface PausaEmergenciaItem {
  motivo?: string;
  timestamp?: string;
}

export interface ProgresoSimulacroPayload {
  respuestas?: Record<string, string>;
  banderas_revision?: string[];
  pausa_emergencia?: PausaEmergenciaItem;
}

export interface FinalizarSimulacroPayload {
  respuestas: Record<string, string>;
  tiempos_por_reactivo?: Record<string, number>;
  corte_por_tiempo?: boolean;
}

export interface DesgloseMateriaSimulacro {
  materia_id: string;
  materia_nombre: string;
  aciertos: number;
  total: number;
  porcentaje: number;
}

export interface FinalizarSimulacroResponse {
  simulacro_id: string;
  estado: 'finalizado' | 'corte_automatico';
  aciertos: number;
  total_reactivos: number;
  porcentaje_aciertos: number;
  puntaje_ponderado: number | null;
  detalle_ponderacion: Record<string, unknown> | null;
  pausas_emergencia: PausaEmergenciaItem[];
  desglose_materias: DesgloseMateriaSimulacro[];
  errores_enviados_cuaderno: number;
}

export interface SimulacroHistorialItem {
  id: string;
  examen_id: string;
  examen_nombre: string;
  institucion_nombre: string;
  estado: string;
  aciertos: number | null;
  total_reactivos: number;
  porcentaje_aciertos: number | null;
  puntaje_ponderado: number | null;
  iniciado_at: string;
  finalizado_at: string | null;
}
