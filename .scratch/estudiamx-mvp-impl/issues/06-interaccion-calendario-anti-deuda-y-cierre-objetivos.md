# 06: Interacción diaria del Calendario semanal, política anti-deuda y cierre de objetivos

**What to build:** La operación cotidiana del `Calendario semanal` para que el `Aspirante` adapte su semana sin fricción ni culpa: mover o intercambiar `Bloques de estudio` con 1 toque dentro de la semana, registrar manualmente como completada una `Sesión de estudio` de un `Componente práctico`, iniciar o registrar `Sesiones de estudio` libres (que ofrecen marcar como *Completado* un bloque coincidente), aplicar la política anti-deuda (lo no hecho pasa a *Omitido* y nunca se apila como deuda roja al día siguiente), recalcular limpiamente tras pausas largas (≥7–10 días con 2–3 días de arranque ligero), aplicar sesgo de cercanía en las últimas 3–4 semanas antes de un examen y permitir marcar un `Objetivo de admisión` como *Presentado* reasignando de inmediato el 100% del presupuesto teórico a los objetivos restantes.

**Blocked by:** 05: Motor de Plan de estudio (4 Fases) y Calendario semanal inicial

**Status:** resolved

- [ ] El `Aspirante` puede mover o intercambiar `Bloques de estudio` dentro de la semana en curso con 1 toque (funcional en pantalla táctil y desktop).
- [ ] Los `Bloques de estudio` de `Componentes prácticos` pueden registrarse manualmente como *Completados* (creando su `Sesión de estudio`) sin evaluación automática.
- [ ] Al registrar una `Sesión de estudio` libre sobre un `Tema`, si existe un `Bloque de estudio` *Planeado* coincidente en la semana, la UI ofrece marcarlo como *Completado*.
- [ ] Al pasar el día sin realizarse, un bloque *Planeado* transiciona a *Omitido* sin generar deuda roja ni sobresaturar el día siguiente.
- [ ] Tras ≥7–10 días sin actividad registrada, el sistema ofrece y ejecuta un recálculo limpio desde hoy sin mensajes de regaño, programando 2–3 días de arranque ligero.
- [ ] El motor aplica el sesgo de cercanía en las últimas 3–4 semanas antes de un `Examen de admisión` y, cuando el `Aspirante` confirma un `Objetivo de admisión` como *Presentado*, reasigna de inmediato el 100% del presupuesto teórico a los objetivos restantes.
- [ ] Pruebas unitarias y de API verifican transiciones de estado (*Planeado* / *Completado* / *Omitido*), pausa larga, sesgo de cercanía y cierre de objetivo.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: ea70e1e.
