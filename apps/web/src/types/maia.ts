export type TipoContextoMaia =
  | 'entrevista_cierre'
  | 'patron_fallo'
  | 'punto_control'
  | 'reactivo'
  | 'reactivo_acierto'
  | 'tema'
  | 'ensenar_tema'
  | 'ayuda_pantalla'
  | 'material_personal';

export interface ContextoMaia {
  tipo: TipoContextoMaia;
  titulo: string;
  detalle?: string;
  referencia_id?: string;
  en_simulacro?: boolean;
}

export interface SolicitudHiloMaia {
  contexto: ContextoMaia;
  /** Hilo abierto en servidor (llega en el evento `inicio`); el historial vive en servidor. */
  hilo_id?: string;
  pregunta: string;
}

export type EventoMaia =
  | { tipo: 'inicio'; limite_turnos: number; turno: number; hilo_id?: string }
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
