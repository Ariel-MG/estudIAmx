import { GuiaPracticaCatalogo } from './catalogo';
import { ObjetivoAdmisionItem } from './entrevista';

export type EstadoPlan = 'preliminar' | 'calibrado' | 'archivado';
export type HorizonteTipo = 'largo' | 'estandar' | 'corto';
export type TipoBloqueEstudio =
  | 'componente_practico'
  | 'practica_tema'
  | 'repaso_errores'
  | 'tema_nuevo'
  | 'simulacro';
export type EstadoBloqueEstudio = 'planeado' | 'completado' | 'omitido';

export interface FasePlan {
  nombre: string;
  fecha_inicio: string;
  fecha_fin: string;
  porcentaje: number;
  semanas: number;
  descripcion: string;
  simulacro_pulso_cada_semanas?: number | null;
}

export interface RepartoObjetivos {
  porcentaje_principal: number;
  porcentaje_secundario: number;
  materias_compartidas: string[];
}

export interface PlanEstudio {
  id: string;
  estado: EstadoPlan;
  fecha_inicio: string;
  fecha_primer_examen: string;
  horizonte_tipo: HorizonteTipo;
  fases: FasePlan[];
  reparto_objetivos: RepartoObjetivos;
}

export interface BloqueEstudio {
  id: string;
  fecha: string;
  dia_semana: number;
  orden: number;
  tipo: TipoBloqueEstudio;
  protegido: boolean;
  duracion_minutos: number;
  estado: EstadoBloqueEstudio;
  objetivo_id: string | null;
  materia_id: string | null;
  tema_id: string | null;
  componente_practico_id: string | null;
  titulo: string;
  subtitulo: string | null;
  componente_practico_descripcion?: string | null;
  guia_practica?: GuiaPracticaCatalogo | null;
}

export interface CalendarioSemanal {
  id: string;
  semana_inicio: string;
  resumen_ajuste: string | null;
  bloques: BloqueEstudio[];
}

export interface PlanCalendarioResponse {
  plan: PlanEstudio;
  calendario: CalendarioSemanal;
}

export interface MoverBloquePayload {
  fecha_destino: string;
  dia_semana_destino: number;
  intercambiar_con_bloque_id?: string;
}

export interface CompletarBloquePayload {
  duracion_real_minutos?: number;
  notas?: string;
}

export interface SesionEstudioResumen {
  id: string;
  duracion_real_minutos: number;
  tipo: string;
}

export interface CompletarBloqueResponse {
  bloque: BloqueEstudio;
  sesion: SesionEstudioResumen;
}

export interface SesionLibrePayload {
  tema_id: string;
  duracion_real_minutos: number;
  marcar_bloque_id?: string;
}

export interface SesionLibreResponse {
  sesion: SesionEstudioResumen;
  bloque_coincidente_sugerido: BloqueEstudio | null;
  bloque_marcado: BloqueEstudio | null;
}

export interface AplicarAntiDeudaResponse {
  bloques_omitidos: number;
  pausa_larga_detectada: boolean;
  dias_sin_actividad: number;
  calendario: CalendarioSemanal;
}

export interface PresentarObjetivoResponse {
  plan: PlanEstudio;
  calendario: CalendarioSemanal;
  objetivos: ObjetivoAdmisionItem[];
}
