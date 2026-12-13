# Consolidación de la especificación final del MVP

Type: grilling
Status: resolved
Blocked by: 07, 08

## Question

Con todas las decisiones de dominio, producto, UX, contenido/IA y stack cerradas (y validadas con el prototipo), ¿qué debe quedar documentado en `.scratch/estudiamx-mvp/spec.md` para dar por terminado este mapa de Wayfinder y pasar a tickets de implementación?

Este ticket verifica consistencia entre todas las decisiones tomadas, resuelve cualquier cabo suelto remanente y cierra el entregable final del destino.

## Answer

Se cerró la consistencia integral de las decisiones del mapa y se generaron los entregables finales del destino:

1. **Especificación consolidada del MVP**: creada en [spec.md](../spec.md), unificando la nomenclatura oficial **INBAL**, el modelo de dominio ([GLOSSARY.md](../../../GLOSSARY.md)), los flujos completos (`Entrevista inicial`, `Diagnóstico`, `Plan de estudio`, `Calendario semanal`, `Práctica`, `Simulacro`, `Cuaderno de errores` y `Patrones de fallo`), la estrategia de contenido/IA y `MaIA`, el sistema de diseño **Cuenta** (con la regla obligatoria de evitar bordes de acento izquierdos en tarjetas) y el stack técnico del piloto.
2. **Decisiones de cierre incorporadas en `spec.md`**:
   - **Seed del piloto en 2 olas**: Ola 1 con estructura completa de las 4 `Instituciones` poblando primero `Reactivos` y `Fichas de concepto` para los 4 `Objetivos de admisión` de Mafer (arrancando con `Diagnóstico` + `Cimientos`, y `Simulacros` antes de semana 6–8); Ola 2 para el resto de áreas/divisiones post-piloto.
   - **Métricas del piloto e iteración segura**: 4 señales observables (adherencia a `Bloques de estudio` y `Componentes prácticos`, eficacia del `Cuaderno de errores`, calibración de tono/cuarentena de `Reactivos`, y estabilidad/UX en Galaxy Tab S9+ y celular) + regla de migraciones aditivas sin resetear el `Calendario semanal` ni perder historial.
   - **Graduación de `Not yet specified`**: validación física/visual pre-piloto (incluyendo pulido `/impeccable`, fuentes, marca y a11y) como checklist obligatorio en `spec.md`, y extensibilidad post-MVP como restricción de catálogo configurable en PostgreSQL.
   - **Hoja de ruta por cortes verticales**: 4 hitos (Hito 0 a Hito 3) listos para desglosar en tickets de implementación.
3. **ADRs registrados en `docs/adr/`**:
   - [0001-contenido-hibrido-y-material-personal-aislado.md](../../../docs/adr/0001-contenido-hibrido-y-material-personal-aislado.md)
   - [0002-motor-deterministico-y-maia-contextual.md](../../../docs/adr/0002-motor-deterministico-y-maia-contextual.md)
   - [0003-arquitectura-piloto-pwa-fastapi-silver-moose-supabase.md](../../../docs/adr/0003-arquitectura-piloto-pwa-fastapi-silver-moose-supabase.md)
