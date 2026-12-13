# 04: Entrevista inicial y edición de Objetivos de admisión

**What to build:** El flujo guiado de `Entrevista inicial` (~5 min) donde el `Aspirante` define sus `Objetivos de admisión` (`Institución`, `Carrera`, prioridad *Principal* o *Secundario*), revisa o edita las ventanas estimadas de cada `Examen de admisión`, configura su disponibilidad semanal por ranuras (huecos cortos ~20–30 min y bloques largos 45–90 min), asigna su cuota semanal prioritaria de `Componentes prácticos`, opcionalmente captura su promedio de bachillerato (para ponderación UAM), indica su autopercepción en 3 niveles (*fuerte / regular / en cero*) por `Materia` y puede dejar un texto abierto opcional al final con su contexto real. Todo lo capturado puede editarse posteriormente desde el perfil sin rehacer el `Diagnóstico`.

**Blocked by:** 03: Catálogo académico configurable (UNAM, IPN, UAM, INBAL) y taxonomía canónica

**Status:** resolved

- [ ] El `Aspirante` nuevo entra directamente a la `Entrevista inicial` paso a paso con selectores ligeros y sin fricción, utilizable cómodamente en desktop, Galaxy Tab S9+ y celular.
- [ ] Soporta uno o varios `Objetivos de admisión` de distintas `Instituciones`, cada uno con prioridad *Principal* o *Secundario* y fecha/ventana estimada precargada y editable.
- [ ] Captura ranuras semanales diferenciando huecos cortos (~20–30 min) y bloques largos (45–90 min), además de una cuota semanal explícita para `Componentes prácticos` cuando alguno de sus exámenes los incluye.
- [ ] Captura promedio de bachillerato opcional, autopercepción en 3 niveles (*fuerte / regular / en cero*) por cada `Materia` canónica aplicable (sin duplicar por `Institución`) y campo opcional abierto de contexto al cierre.
- [ ] Al completar la `Entrevista inicial`, los datos quedan persistidos en Supabase con RLS por `Aspirante` y son editables después en cualquier momento sin borrar ni reiniciar el `Diagnóstico`.
- [ ] El flujo y validaciones de API están cubiertos con pruebas automatizadas.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: 743e873.
