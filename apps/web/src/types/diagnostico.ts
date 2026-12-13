import { EstimuloTipo } from './reactivo';

export type DiagnosticoMateriaEstado = 'pendiente' | 'en_curso' | 'completado';

export type DecisionPuntoControl =
  | 'mantener_igual'
  | 'reasignar_horas'
  | 'bajar_a_secundario'
  | 'pausar_o_retirar';

export interface DiagnosticoMateriaResumen {
  materia_id: string;
  materia_nombre: string;
  examenes_que_la_comparten: string[];
  estado: DiagnosticoMateriaEstado;
  reactivos_disponibles: number;
  dominio_promedio: number | null;
  ultimo_bloque_id: string | null;
}

export interface PuntoControlItem {
  id: string;
  objetivo_id: string;
  fecha_programada: string;
  estado: 'pendiente' | 'resuelto';
  decision: DecisionPuntoControl | null;
  resumen_evidencia: Record<string, unknown>;
}

export interface ReporteObjetivoDiagnostico {
  objetivo_id: string;
  carrera_nombre: string;
  institucion_nombre: string;
  completo: boolean;
  brecha_critica: boolean;
  dominio_promedio: number | null;
  semanas_restantes: number;
  resumen_honesto: string;
  punto_control_sugerido_fecha: string | null;
  punto_control: PuntoControlItem | null;
}

export interface DiagnosticoResumenResponse {
  materias: DiagnosticoMateriaResumen[];
  reportes_objetivos: ReporteObjetivoDiagnostico[];
  puntos_control: PuntoControlItem[];
}

export interface DiagnosticoReactivo {
  id: string;
  tema_id: string;
  tema_nombre: string;
  examen_referencia_nombre: string;
  num_incisos: number;
  enunciado_md: string;
  estimulo_tipo: EstimuloTipo;
  estimulo_contenido: string | null;
  opciones: Array<{ clave: string; texto_md: string }>;
}

export interface IniciarDiagnosticoResponse {
  diagnostico_bloque_id: string;
  materia_id: string;
  materia_nombre: string;
  reactivos: DiagnosticoReactivo[];
}

export interface DiagnosticoRespuestaInput {
  reactivo_id: string;
  opcion_elegida?: string;
  saltado: boolean;
  tiempo_seg: number;
}

export interface CompletarDiagnosticoTemaResumen {
  tema_id: string;
  tema_nombre: string;
  dominio_nuevo: number;
  aciertos: number;
  total: number;
}

export interface CompletarDiagnosticoResponse {
  diagnostico_bloque_id: string;
  total: number;
  aciertos: number;
  saltados: number;
  tiempo_total_seg: number;
  resumen_temas: CompletarDiagnosticoTemaResumen[];
  reporte_objetivo?: ReporteObjetivoDiagnostico | null;
}
