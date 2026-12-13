# 09: Modo foco de Práctica, Ficha de concepto y resiliencia a micro-cortes

**What to build:** La experiencia completa de `Práctica` en modo foco (lanzada desde un `Bloque de estudio` o como `Sesión de estudio` libre), incluyendo la consulta opcional de la `Ficha de concepto` del `Tema` antes o durante la sesión. Cada `Reactivo` conserva el formato nativo de su `Examen de admisión` de referencia (4 incisos UNAM/IPN, 5 incisos UAM) con etiqueta discreta (`Estilo UNAM`, `Estilo UAM`, etc.), entrega feedback inmediato con explicación concisa y desarrollo paso a paso desplegable, ofrece el botón *"Reportar error"* para poner un `Reactivo` en cuarentena, mide el tiempo en silencio con detección de inactividad marcando *atasco de tiempo* (~2× el tiempo objetivo), actualiza el `Dominio de tema` y guarda localmente el progreso en el navegador para sincronizar `Intentos` si ocurre un micro-corte de conexión.

**Blocked by:** 06: Interacción diaria del Calendario semanal, política anti-deuda y cierre de objetivos; 07: Pipeline offline de contenido verificado y seed Ola 1 (Diagnóstico + Cimientos)

**Status:** resolved

- [ ] El `Aspirante` puede abrir la `Ficha de concepto` del `Tema` (~200–350 palabras con idea central, regla/fórmula en KaTeX, ejemplo resuelto y error típico) antes o durante una `Práctica`.
- [ ] La `Práctica` corre en modo foco limpio, conserva el número nativo de incisos del examen de referencia con etiqueta discreta (`Estilo UNAM`, `Estilo UAM`, etc.) y permite cerrar antes sin penalización conservando los `Intentos` ya guardados.
- [ ] Al responder cada `Reactivo`, se muestra feedback inmediato (explicación concisa por inciso + desarrollo paso a paso desplegable) sin bordes de acento izquierdos en tarjetas.
- [ ] La medición de tiempo es silenciosa, pausa/descarta lapsos de inactividad y marca *atasco de tiempo* cuando el `Aspirante` acierta pero excede ~2× el tiempo objetivo.
- [ ] El botón *"Reportar error"* permite reportar un `Reactivo` en vivo, enviándolo a cuarentena para que deje de servirse en futuras sesiones.
- [ ] Cada `Intento` actualiza el `Dominio de tema` (precisión, velocidad y recencia) y, ante un micro-corte de red, los `Intentos` se persisten localmente en el navegador y se sincronizan de forma idempotente al recuperar conexión.
- [ ] Pruebas automatizadas cubren cálculo de *atasco de tiempo*, actualización de `Dominio de tema`, cuarentena de `Reactivos` y sincronización idempotente de `Intentos`.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: 33a6bda.
