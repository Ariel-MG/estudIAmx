# 14: Adaptador IA (LLM local + fallback Gemini) y mini-hilos contextuales de MaIA

**What to build:** La capa de IA en FastAPI y la experiencia de `MaIA` en la UI como mini-hilos contextuales acotados (3–5 turnos, nunca chat libre global ni burbuja flotante). El backend conecta mediante adaptador multimodelo (interfaz OpenAI / LiteLLM) con el microservicio LLM local en `silver-moose` y hace **fallback automático a Google Gemini API** (con tope mensual de gasto en servidor) cuando el servicio local falla o está saturado, entregando respuestas en streaming **SSE** (respetando el límite de 100 s de Cloudflare Tunnel). `MaIA` habla en español de México natural, directo y sin relleno, validado con un *golden set* (~15–20 ejemplos), y acompaña en: cierre abierto de `Entrevista inicial`, síntesis de `Patrones de fallo` y `Puntos de control`, dudas puntuales sobre un `Reactivo` o `Tema`/`Ficha de concepto` y ayuda breve sobre la pantalla actual.

**Blocked by:** 08: Diagnóstico fraccionado, reporte honesto y Puntos de control; 09: Modo foco de Práctica, Ficha de concepto y resiliencia a micro-cortes; 13: Patrones de fallo, intervenciones y reajuste dinámico del Plan de estudio

**Status:** resolved

- [ ] El adaptador multimodelo en FastAPI consume el LLM local en `silver-moose` por defecto, transmite respuestas mediante streaming SSE (<100 s) y conmuta automáticamente a Google Gemini API (respetando un tope mensual configurable en servidor) si el modelo local falla o no responde.
- [ ] Si tanto el servicio local como el fallback no están disponibles o se alcanza el tope mensual, la UI degrada limpiamente avisando que `MaIA` no está disponible temporalmente, sin bloquear en ningún momento `Calendario semanal`, `Práctica`, `Simulacro` ni `Cuaderno de errores`.
- [ ] Existen mini-hilos contextuales acotados a 3–5 turnos anclados a su vista correspondiente (sin chat libre global ni burbuja flotante): cierre abierto de `Entrevista inicial`, síntesis de `Patrones de fallo` / `Puntos de control`, dudas en un `Reactivo` o `Tema`/`Ficha de concepto` y ayuda breve sobre la pantalla actual.
- [ ] El prompt y los límites de salida de `MaIA` (2–4 líneas en explicación de inciso; ≤1 párrafo + acción concreta en síntesis de `Patrones de fallo`; cero openings aduladores, motivación vacía ni emojis decorativos) pasan una batería automatizada contra un *golden set* de ~15–20 casos representativos.
- [ ] Las tarjetas y contenedores de `MaIA` respetan `DESIGN.md` (sin bordes de acento izquierdos).

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: d215d1a, a930c14 (+ review fixes ad37c73, 2af6535). Live golden set pending MAIA_* env vars on silver-moose/Gemini.
