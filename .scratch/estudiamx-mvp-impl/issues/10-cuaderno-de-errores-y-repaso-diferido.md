# 10: Cuaderno de errores: captura automática, 5 razones y repaso diferido

**What to build:** El `Cuaderno de errores` completo de punta a punta: captura automática de `Entradas de error` (*Pendiente*) ante cualquier fallo o *atasco de tiempo* ocurrido en `Práctica` (y posteriormente en `Simulacro`, siempre excluyendo `Diagnóstico`), etiquetado opcional de 1 toque con las 5 razones cerradas (*No sabía el concepto / tema*, *Error de procedimiento / cálculo*, *Error de lectura / trampa*, *Confusión entre opciones*, *Falta de tiempo / atasco* —auto-asignada ante atasco o blanco por reloj) más una nota breve de 1 línea, dos vistas de uso (acción principal **"Repasar pendientes"** con cola inteligente de 8–12 elegibles ideal para huecos de ~25 min + vista filtrable por `Materia`, `Tema`, `Institución`, razón y estado), y superación automática a *Superada* mediante 1 `Intento` exitoso y ágil diferido (≥24h), priorizando una variación equivalente del `Reactivo`.

**Blocked by:** 09: Modo foco de Práctica, Ficha de concepto y resiliencia a micro-cortes

**Status:** resolved

- [ ] Todo `Intento` fallido o con *atasco de tiempo* en `Práctica` crea o reabre una `Entrada de error` en estado *Pendiente* en el `Cuaderno de errores` (y nunca desde `Diagnóstico`).
- [ ] Ante *atasco de tiempo* (o respuesta en blanco por reloj), la razón *Falta de tiempo / atasco* se auto-asigna; el `Aspirante` puede etiquetar o ajustar cualquiera de las 5 razones cerradas con 1 toque y añadir una nota de 1 línea tanto desde el feedback como desde el `Cuaderno de errores`.
- [ ] La acción principal **"Repasar pendientes"** genera una cola inteligente de 8–12 `Entradas de error` elegibles (con ≥24h desde el fallo o atasco) adecuada para un hueco corto (~25 min), sirviendo prioritariamente una variación equivalente del `Reactivo` original.
- [ ] Una `Entrada de error` pasa a *Superada* únicamente tras 1 `Intento` exitoso y ágil (sin *atasco de tiempo*) realizado de forma diferida (≥24h).
- [ ] La vista filtrable del `Cuaderno de errores` permite filtrar por `Materia`, `Tema`, `Institución`, razón y estado (*Pendiente* / *Superada*).
- [ ] Pruebas unitarias y de API verifican captura, auto-asignación de razón, elegibilidad ≥24h, selección de variación equivalente y transición a *Superada*.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: 9813a2a.
