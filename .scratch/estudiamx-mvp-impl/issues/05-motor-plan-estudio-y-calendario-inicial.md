# 05: Motor de Plan de estudio (4 Fases) y Calendario semanal inicial

**What to build:** El motor determinístico en FastAPI que, inmediatamente al concluir la `Entrevista inicial`, genera un `Plan de estudio` preliminar y el primer `Calendario semanal` visible en la UI. El `Plan de estudio` organiza la preparación en las 4 `Fases` canónicas (`Cimientos`, `Refuerzo dirigido`, `Simulacros por Institución` y `Afinación final`), respeta los topes de horizonte largo (>6 meses) y la fusión de horizonte corto (<8 semanas), reparte el presupuesto teórico ~75/25 entre objetivos *Principales* y *Secundarios* aprovechando el traslape canónico, y aterriza los `Bloques de estudio` respetando estrictamente la prioridad: `Componentes prácticos` protegidos primero, huecos cortos para `Práctica` de 1 `Tema` o repaso, y bloques largos para `Temas` nuevos/débiles o `Simulacros`.

**Blocked by:** 04: Entrevista inicial y edición de Objetivos de admisión

**Status:** resolved

- [ ] Al terminar la `Entrevista inicial`, el `Aspirante` recibe de inmediato su `Plan de estudio` preliminar y su primer `Calendario semanal` sin esperar a completar el `Diagnóstico`.
- [ ] El motor determinístico calcula las 4 `Fases` (`Cimientos` ~40%, `Refuerzo dirigido` ~30%, `Simulacros por Institución` ~20%, `Afinación final` ~10%), acotando las dos últimas fases a las últimas 10–12 semanas en horizontes >6 meses (con `Simulacro` de pulso cada ~6–8 semanas en `Refuerzo dirigido`) y fusionando `Cimientos` + `Refuerzo dirigido` en horizontes <8 semanas.
- [ ] Cuando coexisten objetivos *Principales* y *Secundarios*, el reparto base asigna ~75% a `Materias`/`Temas` de *Principales* (aprovechando traslape canónico) y ~25% a `Temas` exclusivos de *Secundarios*.
- [ ] El generador del `Calendario semanal` asigna primero los `Componentes prácticos` (protegidos, nunca desplazados por teoría), luego ranuras cortas (~20–30 min) exclusivamente para `Práctica` de 1 `Tema` o repaso rápido, y finalmente ranuras largas (45–90 min) para `Temas` nuevos/débiles y `Simulacros`.
- [ ] La UI muestra la vista del `Plan de estudio` (`Fases`, horizonte y distribución) y el `Calendario semanal` con `Bloques de estudio` diferenciando claramente bloques teóricos, `Componentes prácticos` y duración.
- [ ] Toda la lógica del motor está cubierta por pruebas unitarias determinísticas (horizontes largos, cortos, 1 objetivo, múltiples objetivos con traslape y protección de `Componentes prácticos`).

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: f0f8504.
