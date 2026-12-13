# 13: Patrones de fallo, intervenciones y reajuste dinámico del Plan de estudio

**What to build:** La inteligencia determinística de adaptación continua en el backend y su visibilidad en la UI: detección automática de `Patrones de fallo` en ventana de 14–21 días (**≥3 `Entradas de error`** con mismo `Tema + razón` o **≥4** con la misma razón transversal en una `Materia`), activación de intervenciones concretas según la razón (`Ficha de concepto` + prerrequisito, ejercicios paso a paso, micro-recordatorio de lectura/descarte o `Práctica` de ritmo con cronómetro), cierre automático del patrón a *Resuelto* tras 1–2 `Prácticas` recientes con ≥75–80% sin atascos, rotación espaciada anti-estancamiento con candado de prerrequisitos (sin bloquear `Materias` independientes), micro-ajuste semanal automático del `Calendario semanal` (con resumen visible de 2–3 líneas) y revisión estructural cada ~4 semanas siempre confirmada por el `Aspirante`.

**Blocked by:** 06: Interacción diaria del Calendario semanal, política anti-deuda y cierre de objetivos; 10: Cuaderno de errores: captura automática, 5 razones y repaso diferido

**Status:** resolved

- [ ] El motor detecta y activa `Patrones de fallo` (*Activo*) de forma determinística en ventana de 14–21 días ante ≥3 `Entradas de error` con mismo `(Tema + razón)` o ≥4 con la misma razón transversal en una `Materia`.
- [ ] Cada `Patrón de fallo` activo dispara la intervención correspondiente según su razón (`Ficha de concepto` + prerrequisito para *No sabía el concepto / tema*, paso a paso para *Error de procedimiento / cálculo*, micro-recordatorio de lectura/descarte para *Error de lectura / trampa* o *Confusión entre opciones*, y `Práctica` de ritmo con cronómetro para *Falta de tiempo / atasco*).
- [ ] Un `Patrón de fallo` pasa automáticamente a *Resuelto* tras 1–2 `Prácticas` recientes sobre ese foco con ≥75–80% de acierto y sin *atascos de tiempo*.
- [ ] Ante estancamiento en un `Tema`, el planificador aplica rotación espaciada anti-agotamiento (intercala otras `Materias`/`Temas` y devuelve el `Tema` trabado cada 2–3 días en dosis cortas) y respeta el candado de prerrequisitos reteniendo `Temas` dependientes sin frenar `Materias` independientes.
- [ ] El micro-ajuste semanal se ejecuta automáticamente y presenta un resumen conciso de 2–3 líneas de los cambios aplicados; la revisión estructural (~cada 4 semanas) propone cambios que requieren confirmación explícita del `Aspirante`.
- [ ] Pruebas unitarias determinísticas cubren detección, intervenciones, resolución, rotación espaciada, candado de prerrequisitos y reajuste en dos velocidades.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: f6f5e04 (+ review fixes eda8304).
