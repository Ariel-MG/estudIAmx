# 08: Diagnóstico fraccionado, reporte honesto y Puntos de control

**What to build:** La experiencia completa de `Diagnóstico` fraccionado por `Materia` canónica: mini-bloques no bloqueantes de ~10–15 min (~8–12 `Reactivos` de `Temas` troncales, sin repetir por `Institución`), con botón explícito **"No la sé / Saltar"**, medición silenciosa de tiempo sin cronómetro visible y resumen solo al cierre (excluido del `Cuaderno de errores`). Al concluir cada mini-bloque se calibra el `Dominio de tema` inicial; al completar las `Materias` de un `Objetivo de admisión`, el `Aspirante` recibe un reporte honesto de brecha real y, ante una brecha crítica, puede agendar un `Punto de control` a 4–6 semanas para decidir con evidencia si mantiene, reasigna horas, baja a *Secundario* o pausa/retira el objetivo (la plataforma nunca altera ni elimina un objetivo automáticamente).

**Blocked by:** 05: Motor de Plan de estudio (4 Fases) y Calendario semanal inicial; 07: Pipeline offline de contenido verificado y seed Ola 1 (Diagnóstico + Cimientos)

**Status:** resolved

- [ ] El `Aspirante` puede cursar el `Diagnóstico` en mini-bloques independientes por `Materia` canónica compartida sin bloquear el uso de su `Plan de estudio` ni de su `Calendario semanal` preliminar.
- [ ] Durante el mini-bloque existe el botón explícito **"No la sé / Saltar"**, no se muestra cronómetro visible (el tiempo se mide en silencio) y no hay feedback disruptivo pregunta por pregunta; al terminar el bloque se muestra un resumen claro.
- [ ] Ningún `Intento` fallido o saltado durante el `Diagnóstico` genera `Entradas de error` en el `Cuaderno de errores`.
- [ ] Cada mini-bloque completado actualiza el `Dominio de tema` inicial de los `Temas` evaluados y recalibra la priorización de `Temas` dentro del `Plan de estudio`.
- [ ] Al completar las `Materias` de un `Objetivo de admisión`, se muestra un reporte honesto de brecha real; cuando hay brecha crítica (nivel inicial muy bajo + peso alto + tiempo ajustado), se propone agendar un `Punto de control` fechado a 4–6 semanas.
- [ ] En la vista de un `Punto de control`, el `Aspirante` puede ver la evidencia acumulada y ejecutar voluntariamente una de las 4 decisiones (*mantener igual*, *reasignar horas*, *bajar a Secundario* o *pausar/retirar el objetivo*); nunca se modifica un objetivo automáticamente.
- [ ] Pruebas automatizadas verifican la calibración de `Dominio de tema`, exclusión del `Cuaderno de errores`, detección de brecha crítica y resolución de `Puntos de control`.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: ea70e1e.
