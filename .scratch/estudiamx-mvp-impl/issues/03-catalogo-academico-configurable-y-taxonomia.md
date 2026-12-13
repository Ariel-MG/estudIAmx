# 03: Catálogo académico configurable (UNAM, IPN, UAM, INBAL) y taxonomía canónica

**What to build:** El catálogo académico completo de las 4 `Instituciones` del MVP (**UNAM**, **IPN**, **UAM** e **INBAL**) modelado como datos configurables en PostgreSQL —nunca reglas *hardcodeadas*— junto con la taxonomía canónica compartida de `Materias` y `Temas` (incluyendo dependencias de prerrequisito). Desde la API y la UI, el `Aspirante` puede consultar `Instituciones`, `Áreas / Divisiones`, `Carreras`, `Exámenes de admisión` (`Secciones teóricas`, `Componentes prácticos`, número de incisos, duración oficial y reglas de ponderación como el 70/30 con promedio de bachillerato en UAM) y ver cómo las `Materias` y `Temas` se comparten entre exámenes.

**Blocked by:** 01: Base del monorepo, Auth con lista blanca y shell de Cuenta

**Status:** resolved

- [ ] Todas las entidades del catálogo (`Institución`, `Área / División`, `Carrera`, `Examen de admisión`, `Sección teórica`, `Componente práctico`, duración, número de incisos y reglas de ponderación) están modeladas como datos configurables en PostgreSQL, permitiendo agregar otra institución futura (como EXANI-II) sin cambios de esquema ni código.
- [ ] El seed idempotente carga la estructura oficial verificada de UNAM, IPN, UAM e INBAL, incluyendo explícitamente UNAM Área 4 (Diseño Industrial / Artes Visuales), UAM División CAD (Diseño Industrial, ponderación 70/30), IPN Área 1 (Ing. Bioquímica) e INBAL (Artes Visuales con sus `Componentes prácticos`).
- [ ] `Materias` y `Temas` son canónicos y compartidos entre `Exámenes de admisión`, y los `Temas` pueden declarar prerrequisitos dentro de su `Materia` (sin ciclos).
- [ ] La API expone el catálogo y la taxonomía con pruebas automatizadas de integridad referencial y de las reglas de ponderación.
- [ ] La UI permite explorar y seleccionar `Institución` → `Área / División` → `Carrera` mostrando la estructura de su `Examen de admisión` (`Secciones teóricas` y `Componentes prácticos`).

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: 9e1751d.
