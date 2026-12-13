# Modelo de dominio y glosario canónico de estudIAmx

Type: grilling
Status: resolved

## Question

¿Cuáles son las entidades centrales, relaciones y vocabulario canónico del dominio de `estudIAmx` (para registrar en `GLOSSARY.md`)?

En concreto, necesitamos cerrar con precisión conceptos que hoy pueden solaparse:
- Cómo modelamos **Institución**, **Carrera**, **Área / División**, **Examen de admisión**, **Materia** y **Tema** (especialmente cuando un aspirante prepara 3 o 4 universidades a la vez que comparten materias pero con pesos y enfoques distintos).
- Cómo distinguimos **Diagnóstico**, **Ruta / Plan de estudio**, **Fase**, **Calendario semanal** y **Bloque de estudio** (incluyendo bloques teóricos vs. bloques de práctica manual como dibujo).
- Cómo modelamos **Reactivo / Ejercicio**, **Simulacro**, **Intento**, **Entrada del cuaderno de errores** y **Patrón de fallo**.

## Answer

Se definió el modelo de dominio y el vocabulario canónico de 25 términos en [GLOSSARY.md](../../../GLOSSARY.md):

1. **Catálogo académico y objetivos**:
   - Jerarquía `Institución` → `Área / División` → `Carrera` → `Examen de admisión`.
   - El `Aspirante` elige `Carreras` como sus `Objetivos de admisión` (con prioridad explícita: *Principal* / *Secundario* / orden de preferencia) y el sistema deriva los `Exámenes de admisión` correspondientes; opcionalmente registra su promedio de bachillerato para ponderar exámenes como UAM (70/30).
   - Un `Examen de admisión` admite `Secciones teóricas` (evaluables por opción múltiple) y `Componentes prácticos` (dibujo, portafolio, entrevista — agendados en el calendario sin evaluación automática).
   - `Materia` y `Tema` son una taxonomía canónica compartida entre exámenes; cada `Examen de admisión` referencia qué temas evalúa y con qué peso oficial para unificar el avance.

2. **Planificación y estudio**:
   - `Entrevista inicial` (objetivos, prioridad, disponibilidad y práctica manual) → `Diagnóstico` (evaluación inicial con `Reactivos`) → `Dominio de tema` (estado consolidado por precisión, velocidad y recencia).
   - Un único `Plan de estudio` unificado por `Aspirante`, dividido en `Fases` secuenciales que ponderan sus objetivos según fechas y prioridad.
   - `Calendario semanal` aterrizado en `Bloques de estudio` (teóricos o prácticos); la ejecución real se registra como `Sesión de estudio` (con cierre manual en `Componentes prácticos`).

3. **Evaluación y cuaderno de errores**:
   - `Reactivo` como entidad atómica, anclada a un `Tema` canónico, a un `Examen de admisión` de referencia (que fija formato de 4 o 5 incisos y estilo oficial) y a un origen (guía oficial o variación IA).
   - Dos modalidades: `Práctica` (focalizada por tema/materia) y `Simulacro` (cronometrado y estrictamente separado por `Institución` / `Examen de admisión`).
   - `Intento` (respuesta, acierto/fallo y **tiempo invertido**) → `Entrada de error` en el `Cuaderno de errores` (generada por fallo o por *atasco de tiempo*, con ciclo de vida *Pendiente* → *Superada* únicamente tras un nuevo `Intento` exitoso y ágil sobre el mismo reactivo o una variación equivalente) → `Patrón de fallo` (recurrencia agregada de errores o lentitud que retroalimenta el `Plan de estudio`).
