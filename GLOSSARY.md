# estudIAmx

Plataforma de preparación personalizada para aspirantes de preparatoria en México que presentan exámenes de admisión a licenciatura (iniciando con UNAM, IPN, UAM e INBAL).

## Language

### Catálogo académico y objetivos

**Aspirante**:
La persona que se prepara en la plataforma para presentar uno o más **Exámenes de admisión**; su perfil puede incluir datos académicos opcionales relevantes para la ponderación (como el promedio de bachillerato en UAM).
_Avoid_: Usuario, alumno, estudiante, cuenta

**Institución**:
La universidad o escuela de educación superior que organiza un proceso de ingreso (por ejemplo, UNAM, IPN, UAM o INBAL).
_Avoid_: Universidad (como nombre de entidad, ya que INBAL es un instituto), escuela, sede

**Área / División**:
La agrupación académica dentro de una **Institución** que agrupa carreras afines y determina qué **Examen de admisión** se aplica (por ejemplo, Área 4 en UNAM, Área 1 en IPN o División CAD en UAM).
_Avoid_: Facultad, rama, categoría

**Carrera**:
Un programa de licenciatura ofrecido por una **Institución**, adscrito a un **Área / División** y vinculado a un **Examen de admisión**.
_Avoid_: Licenciatura (como nombre de entidad), programa, opción

**Objetivo de admisión**:
La elección de una **Carrera** específica a la que el **Aspirante** busca ingresar, con un orden o nivel de prioridad explícito (*Principal* o *Secundario*) que pondera el tiempo en el **Plan de estudio**, y que pasa a *Presentado* una vez concluido su **Examen de admisión**.
_Avoid_: Meta, postulación, preferencia

**Examen de admisión**:
El instrumento o proceso oficial de selección asociado a un **Área / División** o **Carrera**, compuesto por **Secciones teóricas** y, cuando aplica, **Componentes prácticos**.
_Avoid_: Prueba, concurso, convocatoria

**Sección teórica**:
Una parte de un **Examen de admisión** evaluada mediante **Reactivos** de opción múltiple, con una distribución oficial de **Materias**, **Temas** y peso.
_Avoid_: Parte escrita, módulo teórico

**Componente práctico**:
Un requisito no evaluable por opción múltiple dentro de un **Examen de admisión** (por ejemplo, dibujo, portafolio o entrevista) que genera **Bloques de estudio** prácticos en el **Calendario semanal** sin evaluación automática.
_Avoid_: Prueba presencial, tarea manual, etapa práctica

**Materia**:
Una disciplina académica canónica y compartida entre distintos **Exámenes de admisión** (por ejemplo, Matemáticas, Física, Historia del Arte).
_Avoid_: Asignatura, curso, área de conocimiento

**Tema**:
Una unidad específica de contenido dentro de una **Materia**, compartida de forma canónica entre **Exámenes de admisión** para unificar el avance del **Aspirante**; puede declarar dependencias de prerrequisito respecto a otros **Temas** de su **Materia**.
_Avoid_: Subtema, lección, unidad, tópico

### Planificación y estudio

**Entrevista inicial**:
El primer intercambio guiado con el **Aspirante** para capturar sus **Objetivos de admisión**, prioridad, disponibilidad semanal y necesidades de **Componentes prácticos** antes de iniciar el **Diagnóstico**.
_Avoid_: Onboarding, cuestionario inicial, registro

**Diagnóstico**:
La evaluación inicial con **Reactivos** que estima el **Dominio de tema** de partida del **Aspirante** en las **Materias** relevantes antes de calibrar su **Plan de estudio**.
_Avoid_: Examen de ubicación, test inicial, evaluación diagnóstica

**Dominio de tema**:
El estado consolidado del nivel actual de un **Aspirante** en un **Tema** canónico, calculado a partir de la precisión, velocidad y recencia de sus **Intentos** en **Diagnóstico**, **Práctica** y **Simulacro**.
_Avoid_: Nivel, maestría, score de tema, progreso

**Plan de estudio**:
La ruta unificada de preparación de un **Aspirante**, organizada en **Fases** secuenciales que integran los **Objetivos de admisión** según sus fechas y prioridad.
_Avoid_: Ruta, programa, currículo, roadmap

**Fase**:
Una etapa temporal dentro de un **Plan de estudio** con un enfoque predominante (`Cimientos`, `Refuerzo dirigido`, `Simulacros por Institución` o `Afinación final`).
_Avoid_: Etapa, bloque temporal, sprint, periodo

**Punto de control**:
Un hito fechado dentro del **Plan de estudio** que se agenda cuando el **Diagnóstico** o el avance revela una brecha crítica en un **Objetivo de admisión**, para reevaluar con evidencia real si conviene mantenerlo, ajustar su prioridad o reasignar esfuerzo.
_Avoid_: Checkpoint, revisión, hito de corte, evaluación intermedia

**Calendario semanal**:
La agenda concreta de la semana en curso donde el **Plan de estudio** se aterriza en **Bloques de estudio** distribuidos según la disponibilidad real del **Aspirante**.
_Avoid_: Horario, agenda, cronograma

**Bloque de estudio**:
Una ranura de tiempo planeada dentro del **Calendario semanal** (en estado *Planeado*, *Completado* u *Omitido*), asignada a un **Tema** (teórico) o a un **Componente práctico** (práctico).
_Avoid_: Tarea, evento, slot, clase

**Sesión de estudio**:
La ejecución real de estudio realizada por el **Aspirante** (vinculada o no a un **Bloque de estudio** planeado); en un **Componente práctico** se registra manualmente como completada.
_Avoid_: Actividad, corrida, registro de estudio

**Modo Foco**:
El estado de trabajo despejado de una **Sesión de estudio** (**Diagnóstico**, **Práctica** o **Simulacro**) que oculta la navegación general para concentrar al **Aspirante** en el **Reactivo** activo y permite pausar y salir sin perder el avance.
_Avoid_: Pantalla completa, modo examen, modo inmersivo

### Evaluación y cuaderno de errores

**Reactivo**:
La unidad atómica de evaluación de opción múltiple (enunciado, estímulo opcional en LaTeX, SVG o imagen curada, incisos, respuesta correcta y explicación verificada por inciso) anclada a un **Tema** canónico y a un **Examen de admisión** de referencia (que fija su formato, estilo y dificultad); en el banco global son reactivos propios verificados (base o variación equivalente), calibrados con temarios y guías oficiales.
_Avoid_: Pregunta, ítem, ejercicio, problema

**Ficha de concepto**:
Un resumen breve y directo (~200–350 palabras) anclado a un **Tema** canónico —idea central, regla o fórmula clave, un ejemplo resuelto y el error típico de examen— que el **Aspirante** puede consultar antes de la **Práctica** cuando no domina el tema o activa un **Patrón de fallo** conceptual.
_Avoid_: Lección, apunte, artículo, clase teórica

**Material personal**:
Un documento privado en PDF (como una guía oficial adquirida por el **Aspirante** o apuntes propios) que se sube a su espacio estrictamente aislado para consulta de dudas y apoyo de estudio personal, sin compartirse con otros **Aspirantes**, sin entrenar modelos y sin mezclarse con el banco global ni los **Simulacros**.
_Avoid_: Notebook, biblioteca compartida, archivo global, recurso público

**Práctica**:
Una **Sesión de estudio** focalizada en resolver **Reactivos** de una **Materia** o **Tema** específico, sin replicar las condiciones completas de un examen oficial.
_Avoid_: Quiz, tanda, ejercitación, drill

**Simulacro**:
Una **Sesión de estudio** cronometrada y específica por **Institución** que replica fielmente el número de **Reactivos**, incisos, distribución, reglas de ponderación y tiempo oficial de un único **Examen de admisión**.
_Avoid_: Examen de prueba, mock, evaluación completa

**Intento**:
El registro individual de la respuesta de un **Aspirante** a un **Reactivo**, incluyendo la opción elegida (o la declaración explícita de *"No sé"* cuando decide no adivinar), si acertó o falló y el tiempo invertido.
_Avoid_: Respuesta, envío, resolución

**Cuaderno de errores**:
El espacio de revisión del **Aspirante** que concentra las **Entradas de error** generadas a partir de **Intentos** fallidos o problemáticos.
_Avoid_: Bitácora de fallos, lista de errores, historial de fallos

**Entrada de error**:
Un registro revisable dentro del **Cuaderno de errores** originado por un **Intento** fallido o por un *atasco de tiempo* (acierto con tiempo excesivo) durante **Práctica** o **Simulacro** (excluido el **Diagnóstico**); puede etiquetarse con una razón del fallo (*No sabía el concepto / tema*, *Error de procedimiento / cálculo*, *Error de lectura / trampa*, *Confusión entre opciones* o *Falta de tiempo / atasco*) y una nota breve, y permanece *Pendiente* hasta quedar *Superada* mediante un nuevo **Intento** exitoso y ágil diferido sobre una variación equivalente o el mismo **Reactivo**.
_Avoid_: Error, fallo, registro de error

**Patrón de fallo**:
Una recurrencia detectada sobre múltiples **Intentos** o **Entradas de error** (en estado *Activo* o *Resuelto*) que agrupa fallos repetidos por **Tema** o **Materia** y razón del fallo para activar intervenciones de **Práctica** y orientar el ajuste del **Plan de estudio**.
_Avoid_: Debilidad, tendencia, diagnóstico de error

### Acompañamiento

**MaIA**:
La inteligencia artificial acotada de `estudIAmx` que responde al **Aspirante** con tono directo mediante mini-hilos contextuales (3–5 turnos, nunca chat libre global) en momentos específicos (**Entrevista inicial**, síntesis de **Patrones de fallo** y **Puntos de control**, dudas puntuales en **Reactivos** o explicación del por qué y asociación tras un acierto en **Práctica**, dudas sobre un **Tema** / **Ficha de concepto**, explicación activa de un **Tema** en *Enseñar a MaIA*, consultas sobre **Material personal** y ayuda breve sobre cómo usar la pantalla actual).
_Avoid_: Tutor IA, chatbot, bot, asistente
