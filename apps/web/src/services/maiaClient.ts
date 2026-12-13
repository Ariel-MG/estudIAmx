import { EventoMaia, SolicitudHiloMaia } from '../types/maia';
import { SolicitudHiloMaterial } from '../types/material';
import { getApiBaseUrl } from './apiClient';

export const MAIA_NO_DISPONIBLE =
  'MaIA no está disponible por ahora. Puedes seguir estudiando sin interrupciones.';
const MAIA_INTERRUMPIDA = 'La respuesta de MaIA se interrumpió. Intenta de nuevo.';

const EVENTOS_CONOCIDOS = new Set([
  'inicio',
  'fragmento',
  'fin',
  'no_disponible',
  'interrumpido',
]);

interface StreamOptions {
  baseUrl?: string;
  fetchFn?: typeof fetch;
  signal?: AbortSignal;
}

function isAbort(error: unknown, signal?: AbortSignal): boolean {
  return Boolean(signal?.aborted) || (error instanceof DOMException && error.name === 'AbortError');
}

function parseBlock(block: string): EventoMaia | null {
  let name = 'message';
  const data: string[] = [];
  for (const line of block.split('\n')) {
    if (line.startsWith(':')) continue;
    if (line.startsWith('event:')) name = line.slice(6).trim();
    else if (line.startsWith('data:')) data.push(line.slice(5).replace(/^ /, ''));
  }
  if (!EVENTOS_CONOCIDOS.has(name) || data.length === 0) return null;
  try {
    return { tipo: name, ...(JSON.parse(data.join('\n')) as object) } as EventoMaia;
  } catch {
    return null;
  }
}

async function readDetail(response: Response): Promise<string | null> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    return typeof body.detail === 'string' ? body.detail : null;
  } catch {
    return null;
  }
}

/**
 * Envía un turno del mini-hilo y transmite la respuesta SSE de MaIA.
 * Nunca lanza: cualquier falla se traduce en `no_disponible`/`interrumpido` para que
 * la vista que lo aloja siga funcionando.
 */
export function streamMaiaHilo(
  accessToken: string,
  solicitud: SolicitudHiloMaia,
  { baseUrl = getApiBaseUrl(), fetchFn = fetch, signal }: StreamOptions = {},
): AsyncGenerator<EventoMaia> {
  const url = `${baseUrl.replace(/\/+$/, '')}/api/v1/maia/hilos/mensajes`;
  return streamSse(url, accessToken, solicitud, fetchFn, signal);
}

/**
 * Mini-hilo sobre un Material personal: el backend arma el contexto con los fragmentos del
 * PDF del propio Aspirante, así que solo se envían el hilo y la pregunta.
 */
export function streamMaiaMaterial(
  accessToken: string,
  materialId: string,
  solicitud: SolicitudHiloMaterial,
  { baseUrl = getApiBaseUrl(), fetchFn = fetch, signal }: StreamOptions = {},
): AsyncGenerator<EventoMaia> {
  const url = `${baseUrl.replace(/\/+$/, '')}/api/v1/material-personal/${encodeURIComponent(materialId)}/maia`;
  return streamSse(url, accessToken, solicitud, fetchFn, signal);
}

async function* streamSse(
  url: string,
  accessToken: string,
  solicitud: unknown,
  fetchFn: typeof fetch,
  signal?: AbortSignal,
): AsyncGenerator<EventoMaia> {
  let response: Response;
  try {
    response = await fetchFn(url, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${accessToken}`,
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
      },
      body: JSON.stringify(solicitud),
      signal,
    });
  } catch (error) {
    if (isAbort(error, signal)) return;
    yield { tipo: 'no_disponible', motivo: 'red', mensaje: MAIA_NO_DISPONIBLE };
    return;
  }

  if ([403, 404, 409, 422].includes(response.status)) {
    const detail = await readDetail(response);
    yield {
      tipo: 'rechazado',
      status: response.status,
      mensaje: detail ?? 'MaIA no puede responder esta consulta aquí.',
    };
    return;
  }
  if (!response.ok || !response.body) {
    yield { tipo: 'no_disponible', motivo: `http_${response.status}`, mensaje: MAIA_NO_DISPONIBLE };
    return;
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  let cerrado = false;
  let agotado = false;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) {
        agotado = true;
        break;
      }
      buffer += value.replace(/\r\n?/g, '\n');
      let corte = buffer.indexOf('\n\n');
      while (corte !== -1) {
        const evento = parseBlock(buffer.slice(0, corte));
        buffer = buffer.slice(corte + 2);
        if (evento) {
          if (evento.tipo === 'fin' || evento.tipo === 'no_disponible' || evento.tipo === 'interrumpido') {
            cerrado = true;
          }
          yield evento;
        }
        corte = buffer.indexOf('\n\n');
      }
    }
  } catch (error) {
    if (isAbort(error, signal)) return;
  } finally {
    // Si la vista se desmonta o el Aspirante cancela, liberamos la conexión al servidor.
    if (!agotado) await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
  if (!cerrado && !signal?.aborted) {
    yield { tipo: 'interrumpido', mensaje: MAIA_INTERRUMPIDA };
  }
}
