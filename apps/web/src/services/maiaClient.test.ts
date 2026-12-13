import { describe, expect, it, vi } from 'vitest';
import { streamMaiaHilo, streamMaiaMaterial } from './maiaClient';
import { EventoMaia, SolicitudHiloMaia } from '../types/maia';

const SOLICITUD: SolicitudHiloMaia = {
  contexto: { tipo: 'reactivo', titulo: 'Ecuaciones lineales', detalle: '2x + 3 = 11' },
  turnos: [],
  pregunta: '¿Por qué no es 7?',
};

function sseResponse(chunks: string[], init: ResponseInit = { status: 200 }): Response {
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  });
  return new Response(body, {
    ...init,
    headers: { 'Content-Type': 'text/event-stream' },
  });
}

async function collect(gen: AsyncIterable<EventoMaia>): Promise<EventoMaia[]> {
  const out: EventoMaia[] = [];
  for await (const e of gen) out.push(e);
  return out;
}

describe('streamMaiaHilo', () => {
  it('posts the thread with Bearer token and parses SSE events split across chunks', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      sseResponse([
        ': maia\n\n',
        'event: inicio\ndata: {"limite_turnos": 5, "turno": 1}\n\n',
        'event: fragmento\ndata: {"texto": "Resta "}\n\nevent: frag',
        'mento\ndata: {"texto": "3 primero."}\n\n',
        'event: fin\ndata: {"truncado": false, "turnos_restantes": 4}\n\n',
      ]),
    );

    const eventos = await collect(
      streamMaiaHilo('tok-1', SOLICITUD, { baseUrl: 'http://api.test/', fetchFn: fetchMock }),
    );

    expect(fetchMock).toHaveBeenCalledWith(
      'http://api.test/api/v1/maia/hilos/mensajes',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          Authorization: 'Bearer tok-1',
          Accept: 'text/event-stream',
        }),
        body: JSON.stringify(SOLICITUD),
      }),
    );
    expect(eventos).toEqual([
      { tipo: 'inicio', limite_turnos: 5, turno: 1 },
      { tipo: 'fragmento', texto: 'Resta ' },
      { tipo: 'fragmento', texto: '3 primero.' },
      { tipo: 'fin', truncado: false, turnos_restantes: 4 },
    ]);
  });

  it('turns a rejected thread (409 límite) into a rechazado event with the server detail', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Este mini-hilo llegó a su límite.' }), {
        status: 409,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const eventos = await collect(
      streamMaiaHilo('tok', SOLICITUD, { baseUrl: 'http://api.test', fetchFn: fetchMock }),
    );

    expect(eventos).toEqual([
      { tipo: 'rechazado', status: 409, mensaje: 'Este mini-hilo llegó a su límite.' },
    ]);
  });

  it('degrades to no_disponible on network failure or server error, never throwing', async () => {
    for (const fetchMock of [
      vi.fn().mockRejectedValue(new TypeError('Failed to fetch')),
      vi.fn().mockResolvedValue(new Response('Bad gateway', { status: 502 })),
    ]) {
      const eventos = await collect(
        streamMaiaHilo('tok', SOLICITUD, { baseUrl: 'http://api.test', fetchFn: fetchMock }),
      );
      expect(eventos).toHaveLength(1);
      expect(eventos[0]).toMatchObject({ tipo: 'no_disponible' });
    }
  });

  it('reports interruption if the stream ends without a closing event', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      sseResponse(['event: inicio\ndata: {"limite_turnos":3,"turno":1}\n\n', 'event: fragmento\ndata: {"texto":"Par"}\n\n']),
    );

    const eventos = await collect(
      streamMaiaHilo('tok', SOLICITUD, { baseUrl: 'http://api.test', fetchFn: fetchMock }),
    );

    expect(eventos.at(-1)).toMatchObject({ tipo: 'interrumpido' });
  });

  it('stops quietly when aborted by the Aspirante', async () => {
    const controller = new AbortController();
    const fetchMock = vi.fn().mockImplementation(() => {
      controller.abort();
      return Promise.reject(new DOMException('Aborted', 'AbortError'));
    });

    const eventos = await collect(
      streamMaiaHilo('tok', SOLICITUD, {
        baseUrl: 'http://api.test',
        fetchFn: fetchMock,
        signal: controller.signal,
      }),
    );

    expect(eventos).toEqual([]);
  });
});

describe('streamMaiaMaterial', () => {
  it('posts turns and question to the material endpoint and parses SSE', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      sseResponse([
        'event: inicio\ndata: {"limite_turnos": 5, "turno": 1}\n\n',
        'event: fragmento\ndata: {"texto": "En la p. 2."}\n\n',
        'event: fin\ndata: {"truncado": false, "proveedor": "respaldo"}\n\n',
      ]),
    );

    const eventos = await collect(
      streamMaiaMaterial(
        'tok-1',
        'mat-1',
        { turnos: [], pregunta: '¿Dónde está?' },
        { baseUrl: 'http://api.test', fetchFn: fetchMock },
      ),
    );

    expect(fetchMock).toHaveBeenCalledWith(
      'http://api.test/api/v1/material-personal/mat-1/maia',
      expect.objectContaining({ method: 'POST' }),
    );
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      turnos: [],
      pregunta: '¿Dónde está?',
    });
    expect(eventos.map((e) => e.tipo)).toEqual(['inicio', 'fragmento', 'fin']);
  });

  it('maps a 404 (material ajeno o borrado) to a rejected event, never throws', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ detail: 'Material personal no encontrado.' }), { status: 404 }),
      );
    const eventos = await collect(
      streamMaiaMaterial('t', 'x', { turnos: [], pregunta: 'a' }, { fetchFn: fetchMock }),
    );
    expect(eventos).toEqual([
      { tipo: 'rechazado', status: 404, mensaje: 'Material personal no encontrado.' },
    ]);
  });
});
