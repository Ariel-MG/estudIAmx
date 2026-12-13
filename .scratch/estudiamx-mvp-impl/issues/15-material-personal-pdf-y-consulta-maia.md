# 15: Material personal privado en PDF (ingesta asíncrona y consulta con MaIA)

**What to build:** El espacio estrictamente privado de `Material personal` donde cada `Aspirante` puede subir sus propios PDFs (guías adquiridas o apuntes personales) para consultarlos en mini-hilos contextuales con `MaIA`. Los archivos se almacenan en Supabase Storage privado con RLS estricto por `Aspirante`, se procesan e indexan de forma asíncrona en FastAPI sin bloquear la navegación, utilizan fallback automático a Google Gemini API si un PDF excede la VRAM local de `silver-moose`, jamás se comparten con otros `Aspirantes` ni se mezclan con el banco global o `Simulacros`, y pueden eliminarse por completo (archivo + índice) en cualquier momento.

**Blocked by:** 14: Adaptador IA (LLM local + fallback Gemini) y mini-hilos contextuales de MaIA

**Status:** resolved

- [ ] El `Aspirante` puede subir uno o varios archivos PDF como `Material personal`, ver su estado de procesamiento asíncrono (*Procesando* / *Listo* / *Error*) y gestionarlos desde su espacio privado.
- [ ] Los PDFs en Supabase Storage y sus fragmentos/índices en PostgreSQL están protegidos por RLS estricto por `Aspirante`; pruebas automatizadas verifican que ningún otro `Aspirante` puede acceder a ellos y que nunca aparecen en el banco global ni en `Simulacros`.
- [ ] El `Aspirante` puede abrir un mini-hilo contextual de `MaIA` (3–5 turnos, SSE) sobre su `Material personal`, con fallback automático a Google Gemini API si el documento excede la VRAM local de `silver-moose`.
- [ ] La acción de borrado elimina de forma completa y verificable tanto el archivo en Storage como todos sus fragmentos/índices y metadatos asociados.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: 3a12ae3, b5412b0 (+ review fixes 6dd2b1e). Pending: apply migration 0014/0015 on Supabase and set SUPABASE_SERVICE_ROLE_KEY.
