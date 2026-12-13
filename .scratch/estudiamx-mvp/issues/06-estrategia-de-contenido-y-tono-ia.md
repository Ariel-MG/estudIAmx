# Estrategia híbrida de contenido y tono natural de la IA

Type: grilling
Status: resolved
Blocked by: 01

## Question

Bajo el enfoque híbrido acordado (guías/temarios oficiales como columna vertebral + IA controlada), ¿cómo se estructuran los contenidos y cómo garantizamos precisión académica y un tono humano natural?

Decisiones clave a resolver:
1. Qué rol exacto cumple el material oficial vs. la IA en cada módulo: banco de reactivos, explicaciones de respuestas, entrevistas/diagnósticos, generación del plan y análisis del cuaderno de errores.
2. Cómo prevenimos errores de precisión (alucinaciones en matemáticas, física, química o historia de México) cuando la IA genera variaciones de ejercicios o explicaciones.
3. Qué reglas editoriales y de sistema garantizan el tono buscado ("directo, sin relleno, sin motivación vacía, que se sienta escrito por una persona") y cómo evaluamos si un material pasa ese filtro.

## Answer

Se cierra la estrategia híbrida de contenido, verificación académica, aislamiento de material privado y tono natural de la IA:

### 1. Arquitectura de contenido: banco propio verificado + `Material personal` aislado
- **Columna vertebral (banco global)**: Los temarios y guías oficiales de UNAM, IPN, UAM e INBAL se usan exclusivamente como **especificación de estructura, temario, dificultad y estilo de distractores**. El banco global de `estudIAmx` se compone 100% de `Reactivos` propios verificados (base + al menos 2–3 variaciones equivalentes por concepto clave para el `Cuaderno de errores`), sin copiar preguntas protegidas por derechos de autor. En UAM/INBAL (guías públicas) se pueden enlazar lecturas oficiales abiertas.
- **`Material personal` (tipo NotebookLM privado, en el MVP)**: El `Aspirante` puede subir sus propios PDFs adquiridos lícitamente (por ejemplo, su guía oficial UNAM/IPN o apuntes) a un espacio **100% aislado por cuenta** (con detección de `Institución`/`Materia` y borrado total disponible). Se usa únicamente como contexto privado para consulta de dudas y apoyo personal — **nunca** se comparte entre usuarios, **nunca** entrena modelos ni alimenta el banco global, y **no** se parsea automáticamente hacia `Simulacros` oficiales.
- **`Ficha de concepto` por `Tema`**: Cada `Tema` canónico incluye una ficha breve y pre-curada (~200–350 palabras: idea central, fórmula/regla clave, 1 ejemplo resuelto y error típico de examen), opcional para quien ya domina el tema y sugerida en `Cimientos`, tras marcar *"No la sé"* en `Diagnóstico` o al activar un `Patrón de fallo` conceptual.
- **Estímulos visuales y fórmulas**: Soporte nativo de **LaTeX** para fórmulas y **SVG determinístico** (generado por código/plantillas verificables) para gráficas y geometría; los estímulos complejos de Historia del Arte y percepción espacial 3D (UAM CAD) se cubren con un set acotado de imágenes curadas manualmente (dominio público o diagramas limpios), nunca generadas al vuelo por IA.

### 2. Frontera estricta entre lógica determinística e IA
- **100% determinístico (código y reglas)**: cálculo de `Dominio de tema`, distribución de `Fases` y `Calendario semanal`, política anti-deuda, medición de *atasco de tiempo*, captura en `Cuaderno de errores` y detección de `Patrones de fallo`.
- **Generación *offline* por lotes (pre-curada antes de publicar)**: `Reactivos`, variaciones equivalentes, `Fichas de concepto` y explicaciones principales específicas por inciso (por qué la correcta es correcta y en qué trampa cae cada distractor). El flujo central de estudio (`Diagnóstico`, `Práctica`, `Simulacro`, explicaciones base) funciona con latencia mínima y sin depender de llamadas IA en vivo.
- **IA en vivo (acotada y sobre datos ya calculados)**:
  1. Interpretación del cierre abierto de la `Entrevista inicial` para extraer señales estructuradas.
  2. Síntesis legible de un `Patrón de fallo` activo y del reporte de brecha / `Punto de control`.
  3. Consulta puntual acotada dentro de un `Reactivo` (*"no entendí este paso"*), sin convertirse en chat abierto.
  4. Consulta privada sobre el `Material personal` del `Aspirante`.

### 3. Pipeline de precisión académica (3 capas)
Antes de publicar cualquier `Reactivo` o explicación al banco activo:
1. **Verificación programática (ciencias exactas)**: en Matemáticas, Física y Química, un script ejecuta Python/SymPy para validar el cálculo, confirmar una única respuesta correcta y asegurar que todos los distractores sean distintos y plausibles.
2. **Doble pase crítico (auditor IA independiente)**: un segundo pase valida alineación con el temario oficial, ausencia de ambigüedad, calidad de distractores y precisión factual en humanidades y artes.
3. **Muestreo humano + cuarentena en vivo**: revisión manual del desarrollador sobre una muestra inicial por `Materia` (y sobre cualquier reactivo marcado como dudoso por el auditor IA), más un botón de 1 toque *"Reportar error"* en la app que envía el `Reactivo` a cuarentena para revisión.

### 4. Reglas editoriales y validación del tono natural (Guía de voz)
Contrato obligatorio en todos los prompts y en el pipeline de curación:
- **Prohibido**: openings de adulación o motivación vacía (*"¡Excelente pregunta!"*, *"¡Vas muy bien!"*, *"¡Tú puedes!"*), introducciones de relleno (*"En el fascinante mundo de..."*), listas infladas, emojis decorativos y tono paternalista o corporativo.
- **Obligatorio**: español de México natural (tuteo directo y respetuoso), ir al grano desde la primera oración (qué falló, por qué ese inciso es trampa y cuál es la regla concreta) y límites de longitud estrictos (2–4 líneas por explicación de inciso; ≤1 párrafo + acción concreta en síntesis de `Patrones de fallo`).
- **Criterio de aprobación**: *golden set* pequeño (~15–20 ejemplos buenos vs. rechazados) validado al cambiar prompts + calibración rápida con Mafer en la semana 1 del piloto sobre ~10 explicaciones reales.

### Actualizaciones de dominio
- Actualizado [GLOSSARY.md](../../../GLOSSARY.md): refinada la definición de `Reactivo` (banco global 100% propio verificado con explicación por inciso) y agregados `Ficha de concepto` y `Material personal`.
