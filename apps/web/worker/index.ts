/**
 * Worker de la PWA estudIAmx.
 *
 * - Los archivos estáticos (la PWA) los sirve Cloudflare directamente (assets con fallback SPA).
 * - `/api/*` y `/health` se reenvían a la API FastAPI de silver-moose (Cloudflare Tunnel),
 *   cuyo origen llega en `API_ORIGIN`. Así la web usa su mismo origen (sin CORS) y, si la
 *   URL del túnel cambia, basta volver a desplegar con otro `API_ORIGIN` sin reconstruir.
 */

interface Env {
  API_ORIGIN: string;
}

function esRutaApi(pathname: string): boolean {
  return pathname === '/health' || pathname.startsWith('/api/');
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);

    if (!esRutaApi(url.pathname)) {
      return new Response('No encontrado', { status: 404 });
    }

    const origen = env.API_ORIGIN?.trim();
    if (!origen) {
      return Response.json({ detail: 'La API del piloto no está configurada.' }, { status: 503 });
    }

    const destino = new URL(url.pathname + url.search, origen);
    const reenviada = new Request(destino, request);

    try {
      // El cuerpo se transmite tal cual: las respuestas SSE de MaIA llegan en streaming.
      return await fetch(reenviada);
    } catch {
      return Response.json(
        { detail: 'No se pudo contactar a la API del piloto.' },
        { status: 502 },
      );
    }
  },
};
