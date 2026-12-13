import { CalendarioSemanal, PlanEstudio } from './plan';

export interface PatronFalloItem {
  id: string;
  tema_id: string | null;
  tema_nombre?: string | null;
  materia_id: string | null;
  materia_nombre?: string | null;
  razon: string;
  alcance: 'tema_razon' | 'materia_razon';
  estado: 'activo' | 'resuelto';
  conteo_errores: number;
  intervencion_tipo: string;
  intervencion_texto: string;
  practicas_exitosas_consecutivas: number;
  detectado_at: string;
  resuelto_at: string | null;
}

export interface ReajustePlanItem {
  id: string;
  plan_id: string;
  tipo: 'micro_semanal' | 'revision_estructural';
  estado: 'aplicado' | 'pendiente_confirmacion' | 'confirmado' | 'descartado';
  resumen_lineas: string;
  cambios_propuestos: Record<string, unknown>;
  created_at: string;
  resuelto_at: string | null;
}

export interface PatronesYReajustesResponse {
  patrones_activos: PatronFalloItem[];
  patrones_resueltos: PatronFalloItem[];
  ultimo_micro_ajuste: ReajustePlanItem | null;
  revision_estructural_pendiente: ReajustePlanItem | null;
}

export interface MicroAjusteResponse {
  reajuste: ReajustePlanItem;
  calendario: CalendarioSemanal;
}

export interface ConfirmarRevisionResponse {
  reajuste: ReajustePlanItem;
  plan: PlanEstudio;
  calendario: CalendarioSemanal;
}
