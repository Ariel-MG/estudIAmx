# 01: Reactivo repetido consecutivamente en Sesión de estudio

**Status:** ready-for-human
**Category:** bug
**Source:** Retro piloto #1 — Marianita (25/12/2026)
**Suggested flow:** `/diagnosing-bugs` (y luego `/retro`)

## Retro original

> "Error en sesión de cinética y vectores, me puso la misma pregunta 3 veces seguidas"

## Contexto en el dominio

Durante una **Sesión de estudio** (probablemente **Práctica**) sobre el **Tema** canónico **Cinemática y vectores** (`80000000-0000-4000-8000-000000000006`) de Física, la plataforma presentó el mismo **Reactivo** 3 veces seguidas al **Aspirante**.

## Diagnóstico confirmado

No fue un bug de estado/re-render en **Modo Foco** (`PracticaFocusView.tsx`) ni el mismo UUID repetido, sino 3 UUIDs distintos con **enunciado exacto idéntico**, servidos de forma consecutiva por el backend:

1. **Duplicados idénticos por Institución en el seed de simulacros:** en `packages/content-pipeline/src/estudiamx_content/wave1_simulacros_exactas.py` (`_sim_fisica_para_examen`), los parámetros (`v`, `t`, etc.) dependen solo de `idx` y no del examen, marcando los primeros 3 reactivos (`idx < 3`) como `es_variacion = false`. Esto generó **122 filas extra con `enunciado_md` duplicado (100 grupos)** en `supabase/migrations/0011_seed_simulacros_ola_1.sql` (`0006_seed_contenido_ola_1.sql` tiene 110/110 enunciados únicos).
2. **`grupo_variacion_id` distinto por prefijo institucional:** al construir `concepto_clave=f"sim-mru-distancia-{prefijo}"`, cada copia (`ipn`, `uam`, `unam`) obtuvo un `grupo_variacion_id` diferente (`98e92927`, `bb5eb905`, `e0c7cf68`). Por eso deduplicar solo por `grupo_variacion_id` no bastaba.
3. **Selección sin deduplicación y `ORDER BY` agrupado:**
   - `iniciar_practica` (`apps/api/src/estudiamx_api/practica_ops.py`) ejecutaba `ORDER BY r.es_variacion ASC, r.slug ASC LIMIT %s`, dejando consecutivos:
     - `sim-ipn-fis-cin-01` (*Estilo IPN*)
     - `sim-uam-fis-cin-01` (*Estilo UAM*)
     - `sim-unam-fis-cin-01` (*Estilo UNAM*)
   - `iniciar_diagnostico_materia` (`apps/api/src/estudiamx_api/study_ops.py`) sufría el mismo bug (p. ej. 4 duplicados en Física, 4 en Matemáticas y 2 en Química).
   - **Simulacro** (`simulacros_ops.py`) no se veía afectado porque filtra por `examen_referencia_id`.

### Radio de impacto antes de la corrección

- **Práctica (`limite=6`):** 11 de 29 Temas presentaban repeticiones consecutivas (4× en los 4 temas de Matemáticas, 3× en Cálculo y en los 3 temas de Física, 2× en los 3 temas de Química).
- **Diagnóstico (`LIMIT 10`):** Física, Matemáticas y Química presentaban enunciados duplicados.

## Corrección aplicada

Sin modificar migraciones ya aplicadas ni el seed `0011` (preservando la regla de piloto seguro y `test_archivo_0011_coincide_deterministamente_con_generador`):

- Se agregó el helper determinístico `normalizar_enunciado` y `seleccionar_reactivos_sin_repeticion` en `apps/api/src/estudiamx_api/practica.py`:
  1. Prioriza reactivos base (`es_variacion = false`), banco propio no `sim-*` sobre `sim-*`, orden secundario (orden de Tema en Diagnóstico) y `slug`.
  2. Deduplica estrictamente por `enunciado_md` normalizado (atrapa duplicados con distinto `id` o distinto `grupo_variacion_id`).
  3. Selecciona por rondas (máximo 1 por `grupo_variacion_id` por ronda) para intercalar conceptos y evitar variaciones consecutivas.
- Se integró en `iniciar_practica` (`practica_ops.py`) y `iniciar_diagnostico_materia` (`study_ops.py`), eliminando el `LIMIT` previo a la deduplicación.

### Tests de regresión

- Unit test en `apps/api/tests/test_practica_focus.py`: `test_seleccionar_reactivos_sin_repeticion_dedup_y_rondas`.
- Integración PostgreSQL 16 (migraciones `0001..0016`) en `apps/api/tests/test_seleccion_reactivos.py`:
  - `test_practica_cinematica_no_repite_enunciados_ni_grupos_consecutivos`
  - `test_practica_todos_los_temas_sin_enunciados_duplicados`
  - `test_diagnostico_todas_las_materias_sin_enunciados_duplicados`

## Follow-up pendiente (no bloqueante)

- En una futura ola de contenido (nueva migración aditiva), unificar `concepto_clave` entre instituciones o variar parámetros por examen para eliminar duplicados de origen en `reactivos`.

## Comments

- **2026-12-26:** Diagnóstico reproducido con PostgreSQL 16 (`0001..0016`), corrección aplicada en selector de backend y verificada con tests de regresión.
