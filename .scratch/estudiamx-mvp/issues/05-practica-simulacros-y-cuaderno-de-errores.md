# Práctica por materia, simulacros y cuaderno de errores

Type: grilling
Status: resolved

## Question

¿Cómo funcionan en el día a día los bancos de ejercicios, los simulacros cronometrados por universidad y el **cuaderno de errores**?

Decisiones clave a resolver:
1. Cómo es una sesión de práctica corta (ej. bloque de 25 min en huecos libres) frente a un **simulacro completo** cronometrado por universidad (rotando UNAM / UAM / IPN, tiempos reales, hoja de respuestas, pausa o no pausa, y flujo obligatorio de revisión de errores).
2. Cómo se registra cada fallo en el **cuaderno de errores**: qué categorías de "razón del fallo" existen (ej. no sabía el concepto, error de lectura, cálculo/despeje, falta de tiempo, confusión entre opciones), cuánto captura el sistema automáticamente vs. el aspirante.
3. Cómo detecta la plataforma **patrones de fallo** repetidos y cómo esos patrones retroalimentan los bloques de estudio, el repaso y el reajuste del plan.

## Answer

### 1. Práctica por Materia / Tema (ranuras cortas y largas)
- **Retroalimentación inmediata y guardado progresivo**: Cada **Reactivo** muestra al instante si el **Aspirante** acertó o falló, una explicación concisa y la opción de desplegar el desarrollo paso a paso. Las tandas se acotan al tamaño de la ranura (ej. 8–12 **Reactivos** en ~25 min) y pueden cerrarse antes conservando todos los **Intentos** ya respondidos sin penalización.
- **Medición silenciosa de tiempo y *atasco de tiempo***: Por defecto no hay cronómetro presionando en pantalla (opcionalmente activable). El tiempo se registra en segundo plano con detección automática de pausa/inactividad para evitar falsos positivos por interrupciones reales. Se marca *atasco de tiempo* cuando el **Intento** acierta pero supera ~2× el tiempo objetivo del **Reactivo**.
- **Formato nativo entre Instituciones**: En **Temas** canónicos compartidos, cada **Reactivo** conserva el formato de su **Examen de admisión** de referencia (4 incisos en UNAM/IPN, 5 incisos en UAM) con una etiqueta discreta (ej. `Estilo UNAM`, `Estilo UAM`). El reparto se pondera por prioridad y cercanía de los **Objetivos de admisión** (y en sesiones libres el **Aspirante** puede filtrar por **Institución**).

### 2. Simulacros cronometrados por Institución
- **Fidelidad completa + pausa de emergencia registrada**: Cada **Simulacro** replica siempre la duración y extensión oficiales de un único **Examen de admisión** (sin "medios simulacros"), con navegación libre entre **Reactivos**, bandera de "marcar para revisar", mapa de respuestas y corte automático al agotarse el reloj. Se permite una pausa de emergencia ante imprevistos reales, quedando marcada en el registro para transparencia.
- **Rotación entre Instituciones y política de frescura**: En `Simulacros por Institución` (y simulacros de pulso), el **Plan de estudio** alterna **Instituciones** ponderando mayor frecuencia para objetivos *Principales* y concentrándose en la **Institución** próxima durante las últimas 3–4 semanas (con libertad para que el **Aspirante** elija otra). Para evitar puntajes inflados por memoria, el armado prioriza: (1) **Reactivos** nunca vistos → (2) variaciones generadas con IA del mismo **Tema** y estilo → (3) reutilización de **Reactivos** vistos hace mucho tiempo solo como último recurso.
- **Resumen inmediato + revisión desacoplada**: Al terminar, el **Aspirante** recibe un resumen honesto (aciertos globales, desglose por **Materia**/**Tema**, ritmo de tiempo y, en UAM, ponderación 70/30 si registró su promedio de bachillerato). Todos los fallos y *atascos de tiempo* pasan automáticamente al **Cuaderno de errores** como *Pendientes*, ofreciendo revisarlos de inmediato o repartirlos en bloques cortos posteriores (sin bloquear el cierre tras 2–3 horas de examen).

### 3. Cuaderno de errores
- **Captura automática y taxonomía cerrada de 5 razones**: Todo **Intento** fallido o con *atasco de tiempo* en **Práctica** o **Simulacro** (excluido el **Diagnóstico**) crea automáticamente una **Entrada de error** *Pendiente*. El **Aspirante** puede etiquetar la razón con 1 toque (opcional, nunca bloqueante) y añadir una nota breve opcional de 1 línea:
  1. *No sabía el concepto / tema*
  2. *Error de procedimiento / cálculo*
  3. *Error de lectura / trampa*
  4. *Confusión entre opciones*
  5. *Falta de tiempo / atasco* (auto-asignada por el sistema ante *atasco de tiempo* o **Reactivo** en blanco por fin de reloj)
- **Criterio de superación**: Una **Entrada de error** pasa de *Pendiente* a *Superada* con **1 Intento exitoso y ágil** (sin *atasco de tiempo*) realizado de forma diferida (≥24h después del fallo), priorizando una variación equivalente del **Reactivo** cuando exista (o el mismo **Reactivo** con incisos mezclados).
- **Dos vistas de uso diario**:
  1. **Acción principal — "Repasar pendientes" (cola inteligente)**: Arma una tanda de ~8–12 **Entradas de error** *Pendientes* elegibles (≥24h), priorizando las ligadas a **Patrones de fallo** *Activos* y objetivos *Principales* para aprovechar huecos de ~25 min.
  2. **Vista de consulta filtrable**: Lista filtrable por **Materia**, **Tema**, **Institución**, razón del fallo y estado (*Pendiente* / *Superada*) para consultar explicaciones y notas propias en cualquier momento.

### 4. Patrones de fallo y retroalimentación al Plan de estudio
- **Detección determinística + síntesis breve con IA**: Se activa un **Patrón de fallo** cuando en una ventana reciente (14–21 días) se acumulan **≥3 Entradas de error** con el mismo `(Tema + razón del fallo)` o **≥4 Entradas de error** con la misma razón transversal en una **Materia**. Solo al activarse el patrón, la IA genera una síntesis directa de 1–2 líneas a partir de los **Reactivos** fallados y las notas del **Aspirante**.
- **Intervención dirigida por razón del fallo**:
  - *No sabía el concepto / tema* → la siguiente **Práctica** abre con una ficha concisa del concepto y revisa el **Tema** prerrequisito.
  - *Error de procedimiento / cálculo* → **Práctica** con ejercicios paso a paso / verificación del paso crítico.
  - *Error de lectura / trampa* o *Confusión entre opciones* → micro-recordatorio al inicio de la tanda y énfasis en descarte de distractores.
  - *Falta de tiempo / atasco* → **Práctica** de ritmo sobre **Temas** que ya acierta, con cronómetro de referencia activado.
- **Integración con el Plan de estudio y cierre**: Un **Patrón de fallo** *Activo* eleva la prioridad del **Tema** en el micro-ajuste semanal del **Calendario semanal** (sujeto a la rotación espaciada y candado de prerrequisitos definidos en [Ruta por fases, calendario semanal y reajuste dinámico](04-rutas-calendario-y-adaptacion.md)) y pasa automáticamente a *Resuelto* al encadenar 1–2 **Prácticas** recientes con desempeño sólido y ágil (≥75–80% sin atascos).
