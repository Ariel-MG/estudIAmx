export type TipoContextoMaia =
  | 'entrevista_cierre'
  | 'patron_fallo'
  | 'punto_control'
  | 'reactivo'
  | 'tema'
  | 'ayuda_pantalla'
  | 'material_personal';

export interface ContextoMaia {
  tipo: TipoContextoMaia;
  titulo: string;
  detalle?: string;
  referencia_id?: string;
  en_simulacro?: boolean;
}

export interface TurnoMaia {
  rol: 'aspirante' | 'maia';
  texto: string;
}

export interface SolicitudHiloMaia {
  contexto: ContextoMaia;
  turnos: TurnoMaia[];
  pregunta: string;
}

export type EventoMaia =
  | { tipo: 'inicio'; limite_turnos: number; turno: number }
  | { tipo: 'fragmento'; texto: string }
  | { tipo: 'fin'; truncado: boolean; proveedor?: string; turnos_restantes?: number }
  | { tipo: 'no_disponible'; motivo: string; mensaje: string }
  | { tipo: 'interrumpido'; mensaje: string }
  | { tipo: 'rechazado'; status: number; mensaje: string };

export type MaiaStreamFn = (
  accessToken: string,
  solicitud: SolicitudHiloMaia,
  options?: { signal?: AbortSignal },
) => AsyncIterable<EventoMaia>;
