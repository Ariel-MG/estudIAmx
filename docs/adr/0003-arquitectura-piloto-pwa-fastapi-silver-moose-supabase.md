# Arquitectura del piloto: PWA + FastAPI en Docker + LLM local en silver-moose + Supabase

Para lanzar el piloto con Mafer a costo \$0/mes con un solo desarrollador y sin comprometer la ruta de escalado, el cliente se construye como aplicación web responsiva instalable (**PWA** en React + TypeScript + Vite + KaTeX + SVG determinístico) desplegada en **Cloudflare Pages**; la persistencia, autenticación (restringida a lista blanca en piloto) y almacenamiento privado de PDFs viven en **Supabase** (PostgreSQL con RLS + Auth + Storage); y el backend **Python (FastAPI)** empaquetado en Docker corre junto al microservicio LLM local en el servidor `silver-moose` (RTX A4000 16 GB), expuesto mediante **Cloudflare Tunnel + Cloudflare Access**, con un adaptador multimodelo y respaldo automático (*fallback*) a **Google Gemini API** (con tope mensual) cuando un PDF excede la VRAM local o el servicio local falla.

## Considered Options

- **App nativa/multiplataforma (Flutter o Kotlin Multiplatform)**: descartada para el MVP por mayor fricción de distribución y mantenimiento para 1 desarrollador, y porque la PWA aprovecha directamente el Design System `Cuenta` (CSS tokens, SVG maestros y accesibilidad HTML) cubriendo desktop, Galaxy Tab S9+ y celular con una sola base de código.
- **Backend en nube gestionada (AWS ECS/Lightsail, Fly.io o Railway) desde el día 1**: descartado en el piloto para evitar costo fijo mensual y latencia de red hacia la GPU local; al empaquetar FastAPI en Docker y mantener todo el estado en Supabase, mover el backend a nube post-piloto es un cambio de despliegue sin reescribir código.
- **Depender solo de APIs LLM en la nube sin servidor local**: descartado en el piloto para aprovechar el hardware disponible en `silver-moose` tanto para el pipeline *offline* como para `MaIA` en vivo.

## Consequences

- Durante el piloto, la disponibilidad de la API depende de la red y energía eléctrica de `silver-moose`; la PWA mitiga micro-cortes guardando localmente la `Práctica` o `Simulacro` en curso y sincronizando `Intentos` al recuperar señal.
- Las respuestas de `MaIA` usan streaming SSE para respetar el límite de 100 s de Cloudflare Tunnel, y la ingesta de PDFs de `Material personal` corre como jobs asíncronos.
