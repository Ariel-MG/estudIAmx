import type { EventoMaia, TurnoMaia } from './maia';

export type EstadoMaterial = 'procesando' | 'listo' | 'error';

export interface MaterialPersonal {
  id: string;
  nombre_archivo: string;
  tamano_bytes: number;
  estado: EstadoMaterial;
  paginas: number | null;
  fragmentos: number;
  error: string | null;
  creado_at: string;
  procesado_at: string | null;
}

export interface MaterialPersonalLista {
  materiales: MaterialPersonal[];
  max_materiales: number;
  max_mb: number;
}

export interface SolicitudHiloMaterial {
  turnos: TurnoMaia[];
  pregunta: string;
}

export type MaiaMaterialStreamFn = (
  accessToken: string,
  materialId: string,
  solicitud: SolicitudHiloMaterial,
  options?: { signal?: AbortSignal },
) => AsyncIterable<EventoMaia>;
