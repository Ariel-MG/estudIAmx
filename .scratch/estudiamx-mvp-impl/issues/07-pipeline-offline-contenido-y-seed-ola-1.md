# 07: Pipeline offline de contenido verificado y seed Ola 1 (Diagnóstico + Cimientos)

**What to build:** El modelo de datos y el pipeline *offline* en Python (3 capas de verificación) que produce y carga la **Ola 1** del banco global 100% propio de `Reactivos` verificados (base + 2–3 variaciones equivalentes por concepto clave, explicaciones específicas por inciso, estímulos en LaTeX, SVG determinístico e imágenes curadas) y `Fichas de concepto` (~200–350 palabras por `Tema`) para los 4 `Objetivos de admisión` del piloto (UNAM Área 4, UAM CAD, IPN Área 1 e INBAL Artes Visuales), priorizando `Diagnóstico` y `Temas` troncales de `Cimientos`, junto con la capacidad de renderizar fórmulas KaTeX y SVG en la UI.

**Blocked by:** 03: Catálogo académico configurable (UNAM, IPN, UAM, INBAL) y taxonomía canónica

**Status:** resolved

- [ ] El esquema en PostgreSQL modela `Reactivos` (anclados a `Tema` canónico y `Examen de admisión` de referencia, con grupo de variaciones equivalentes, 4 o 5 incisos según formato oficial, explicación por inciso, estímulo opcional en LaTeX/SVG/imagen curada, tiempo objetivo y estado de publicación/cuarentena) y `Fichas de concepto` por `Tema`.
- [ ] El pipeline *offline* en Python implementa las 3 capas de verificación: (1) validación programática con `SymPy` en ciencias exactas, (2) doble pase con auditor IA independiente (distinta familia de modelo) y (3) exportación/registro para muestreo humano del desarrollador antes de publicar.
- [ ] La carga a Supabase es idempotente y respeta estrictamente el aislamiento del banco global (solo reactivos propios verificados, nunca copias de guías oficiales ni mezclados con `Material personal`).
- [ ] La Ola 1 puebla `Reactivos` verificados (con variaciones equivalentes) y `Fichas de concepto` suficientes para cubrir los mini-bloques de `Diagnóstico` y los `Temas` troncales de `Cimientos` (~15–20 `Reactivos` por `Tema` troncal) de UNAM Área 4, UAM CAD, IPN Área 1 e INBAL Artes Visuales.
- [ ] La UI renderiza correctamente `Reactivos` y `Fichas de concepto` con fórmulas en KaTeX, gráficas en SVG determinístico e imágenes curadas (Historia del Arte y percepción espacial 3D) tanto en modo claro como oscuro.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: 743e873.
