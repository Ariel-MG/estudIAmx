# Ruta por fases, calendario semanal y reajuste dinámico

Type: grilling
Status: resolved

## Question

¿Cómo convierte `estudIAmx` los objetivos y el diagnóstico del aspirante en una **ruta por fases** y un **calendario semanal concreto**, y bajo qué reglas se adapta con el tiempo?

Decisiones clave a resolver:
1. Cómo se generan y distribuyen las fases según el tiempo restante hasta los exámenes (ej. base común → refuerzo de área débil → simulacros por universidad → afinación) y cómo coexisten múltiples universidades con pesos distintos.
2. Cómo se asignan los bloques concretos de la semana respetando horarios fijos, huecos cortos (ej. 25 min) y la prioridad de prácticas manuales (ej. 3 sesiones de 40 min de dibujo en papel).
3. Qué ocurre cuando el aspirante incumple bloques, avanza más rápido de lo esperado o se estanca en un área: con qué frecuencia y bajo qué señales se reajusta el plan (ej. revisión semanal/mensual) sin romper la estructura de fases.

## Answer

### 1. Estructura de Fases y convivencia de múltiples Objetivos de admisión
- **4 Fases canónicas**: El **Plan de estudio** se organiza en `Cimientos`, `Refuerzo dirigido`, `Simulacros por Institución` y `Afinación final`.
- **Escalamiento por horizonte temporal con topes prácticos**:
  - Referencia proporcional base: ~40% `Cimientos`, ~30% `Refuerzo dirigido`, ~20% `Simulacros por Institución`, ~10% `Afinación final`.
  - **Horizontes largos (>6 meses, ej. Mafer ~17 meses)**: `Simulacros por Institución` + `Afinación final` se acotan a las últimas **10–12 semanas** antes del primer examen (repartiendo el resto entre `Cimientos` y `Refuerzo dirigido`), insertando un **Simulacro** de pulso cada ~6–8 semanas durante `Refuerzo dirigido` para calibrar ritmo sin saturar.
  - **Horizontes cortos (<8 semanas)**: `Cimientos` y `Refuerzo dirigido` se fusionan en un *Refuerzo intensivo* enfocado en los **Temas** de mayor peso/rentabilidad para los objetivos *Principales*.
- **Criterio híbrido de transición**: Las ventanas de calendario determinan el paso entre **Fases** (para asegurar que nunca se llegue al examen sin **Simulacros**), mientras que el **Dominio de tema** determina qué **Temas** se priorizan dentro de cada **Fase**.
- **Ponderación entre múltiples Objetivos de admisión**:
  - Reparto automático ~75% del presupuesto teórico hacia **Materias/Temas** de objetivos *Principales* (aprovechando el traslape canónico entre **Instituciones**) y ~25% hacia **Temas** exclusivos de objetivos *Secundarios*.
  - **Sesgo de cercanía**: En las últimas 3–4 semanas previas a un **Examen de admisión** específico, aumenta el peso temporal de los **Temas** y formato propios de esa **Institución**.
  - **Cierre al presentar**: Cuando llega la fecha de un **Examen de admisión** y se confirma como *Presentado*, ese **Objetivo de admisión** sale de la programación activa y el 100% del presupuesto teórico se reasigna de inmediato a los objetivos restantes (entrando directo a `Simulacros por Institución` / `Afinación final` del siguiente examen si corresponde).

### 2. Aterrizaje al Calendario semanal y Bloques de estudio
- **Orden estricto de asignación por tipo de ranura**:
  1. **Componentes prácticos primero**: Su cuota semanal (ej. 3 sesiones de 40 min de dibujo en papel) se reserva en ranuras compatibles como prioridad no desplazable por teoría.
  2. **Ranuras cortas (~20–30 min)**: Exclusivamente para **Prácticas** acotadas de 1 **Tema** o repaso rápido del **Cuaderno de errores** (sin tareas pesadas que queden incompletas).
  3. **Ranuras largas (45–90 min)**: **Temas** nuevos o débiles y **Práctica** profunda. Los **Simulacros** completos se agendan en fines de semana o ventanas largas dedicadas (y si no existen, el sistema sugiere abrir una ventana específica).
- **Agenda diaria con flexibilidad de 1 toque**: Cada **Bloque de estudio** queda asignado a un día concreto de la semana (eliminando la fricción de decidir qué estudiar en un hueco corto), pero el **Aspirante** puede moverlo a otro día de la semana o intercambiarlo por otro bloque semanal con un toque.
- **Sesiones de estudio libres**: El **Calendario semanal** guía pero nunca encierra. Cualquier **Sesión de estudio** iniciada fuera de agenda actualiza el **Dominio de tema** y alimenta el micro-ajuste semanal (y si coincide con un bloque pendiente de esa semana, ofrece marcarlo como *Completado*).

### 3. Incumplimiento, estancamiento y reajuste dinámico
- **Política anti-deuda tóxica**: Si un **Bloque de estudio** no se realiza en su día, pasa a estado *Omitido*; **nunca** se apila como deuda en rojo sobre el día siguiente. Ese **Tema** simplemente conserva prioridad alta al generarse la semana siguiente (o puede recuperarse manualmente si sobra un hueco esa semana).
- **Regreso tras pausa prolongada (≥7–10 días sin estudiar)**: Sin regaños ni lista acumulada de atrasos; la plataforma recalcula limpiamente el **Calendario semanal** desde hoy con el tiempo restante real y propone 2–3 días de arranque ligero de reactivación para retomar inercia.
- **Reajuste en dos velocidades**:
  - **Micro-ajuste semanal (automático, con resumen breve de 2–3 líneas)**: Al cerrar/abrir cada semana recalcula qué **Temas** ocupan los nuevos **Bloques de estudio** según el **Dominio de tema** actualizado, **Entradas de error**, **Patrones de fallo** y adherencia real.
  - **Revisión estructural (cada ~4 semanas o en un Punto de control)**: Evalúa si el ritmo real alcanza para los objetivos; cualquier cambio estructural (pesos, horas o prioridad de un **Objetivo de admisión**) se propone con honestidad y **siempre requiere confirmación del Aspirante**.
- **Estancamiento en un Tema (rotación espaciada + candado de prerrequisitos)**:
  1. **Rotación anti-agotamiento**: Ante 2–3 bloques con baja precisión o atascos repetidos en el mismo **Patrón de fallo**, el **Calendario semanal** evita programar bloques consecutivos del mismo **Tema**; intercala **Materias** o **Temas** independientes (incubación y espaciado) y devuelve el **Tema** trabado cada 2–3 días en dosis cortas enfocadas en su **Patrón de fallo** o en su **Tema** prerrequisito.
  2. **Candado de prerrequisitos**: El **Tema** trabado no se elimina del **Plan de estudio** y retiene en espera a los **Temas** que dependen directamente de él (ej. no programa Cálculo mientras Álgebra esté estancada, aunque sí permite avanzar en **Materias** independientes).
  3. **Escalamiento**: Si persiste hasta la revisión mensual o un **Punto de control**, se presenta una alerta honesta al **Aspirante** con opciones concretas (más horas, ajustar profundidad o reevaluar el **Objetivo de admisión** afectado).
