import { ComponentePracticoCatalogo } from './catalogo';

export type PrioridadObjetivo = 'principal' | 'secundario';
export type EstadoObjetivo = 'activo' | 'pausado' | 'presentado' | 'retirado';
export type TipoRanura = 'corta' | 'larga';
export type NivelAutopercepcion = 'fuerte' | 'regular' | 'en_cero';

export interface ObjetivoAdmisionItem {
  id?: string;
  carrera_id: string;
  carrera_nombre?: string;
  institucion_nombre?: string;
  area_nombre?: string;
  prioridad: PrioridadObjetivo;
  estado: EstadoObjetivo;
  ventana_inicio: string | null;
  ventana_fin: string | null;
  fecha_examen_estimada: string | null;
  componentes_practicos?: ComponentePracticoCatalogo[];
}

export interface DisponibilidadRanura {
  dia_semana: number;
  tipo_ranura: TipoRanura;
  duracion_minutos: number;
  cantidad_ranuras: number;
}

export interface AutopercepcionMateriaItem {
  materia_id: string;
  materia_nombre?: string;
  nivel: NivelAutopercepcion;
}

export interface EntrevistaResponse {
  completada: boolean;
  cuota_practica_semanal_min: number;
  promedio_bachillerato: number | null;
  contexto_abierto: string | null;
  tiene_componentes_practicos: boolean;
  componentes_practicos?: ComponentePracticoCatalogo[];
  objetivos: ObjetivoAdmisionItem[];
  disponibilidad: DisponibilidadRanura[];
  autopercepcion: AutopercepcionMateriaItem[];
}

export interface EntrevistaUpdatePayload {
  cuota_practica_semanal_min: number;
  promedio_bachillerato: number | null;
  contexto_abierto: string | null;
  objetivos: Array<{
    carrera_id: string;
    prioridad: PrioridadObjetivo;
    estado?: EstadoObjetivo;
    ventana_inicio?: string | null;
    ventana_fin?: string | null;
    fecha_examen_estimada?: string | null;
  }>;
  disponibilidad: DisponibilidadRanura[];
  autopercepcion: Array<{
    materia_id: string;
    nivel: NivelAutopercepcion;
  }>;
}
