# estudIAmx — Design System v1.0

**Identidad aprobada por selección: 02 / Cuenta.** Estado: especificación de diseño v1.0, pendiente de validar con Mafer y de implementar en producción. Sustituye la exploración 0.1 y cualquier selección anterior. No determina el stack. Idioma: es-MX.

## 1. Principios de producto

estudIAmx prepara a Aspirantes de preparatoria para admisión a licenciatura en UNAM, IPN, UAM e INBAL. La plataforma es un cuaderno de taller digital, no un dashboard de rendimiento ni una experiencia gamificada. El estudio, el razonamiento y la revisión ocupan el primer plano. La interfaz no compite con el Reactivo.

- Serenidad: Papel alrededor de Hoja, tinta legible, bordes discretos, espacios amplios, sin sombras pesadas.
- Precisión: jerarquía editorial; cifras tabulares; estados explícitos y acciones con verbos.
- Autonomía: la persona puede revisar el Plan de estudio, retomar una Sesión de estudio y entender qué necesita atención. No castigar omisiones.
- Continuidad: preservar contexto, selección, respuestas, tiempo y posición al cambiar de panel o entrar/salir de Foco. Dibujo protegido no es tiempo sobrante.
- Sobriedad: cero rachas, XP, insignias, confeti, ranking, chat libre, mascotización, estética futurista, colores de alerta rojos o estética SaaS genérica.

## 2. Identidad Cuenta

**Concepto:** estudiar y razonar. El símbolo de estudIAmx representa un cuaderno abierto; el de MaIA, el número ocho en numeración maya (tres puntos sobre una barra: 3 + 5). La referencia es matemática, no una afirmación de autenticidad cultural ni un adorno folclórico.

### 2.1 Archivos maestros

| Activo | Uso |
| --- | --- |
| `logos/{claro,oscuro}/estudIAmx-firma.svg` | Acceso, encabezado amplio, portada de documento |
| `estudIAmx-wordmark.svg` | Firma tipográfica aislada, si el ancho lo requiere |
| `estudIAmx-icono.svg` | Rail, acceso de app, tamaños ≥ 21 px |
| `estudIAmx-icono-16.svg` | Versión óptica para 16–20 px (favicon y espacios pequeños) |
| `MaIA-firma.svg` | Documentación de marca o presentación contextual con espacio suficiente |
| `MaIA-wordmark.svg` | Firma tipográfica de MaIA |
| `MaIA-avatar.svg` | Tarjeta contextual, 32 px por defecto; ≥ 21 px |
| `MaIA-avatar-16.svg` | Versión óptica para 16–20 px |

Ambas firmas conservan los contornos de la propuesta Cuenta (Noto Serif Medium), incluidos los espacios relativos. No recrearlas con texto HTML ni sustituir su tipografía. No distribuir fuentes con este kit; los SVG son independientes. El nombre oficial siempre es **estudIAmx** y **MaIA**. En las firmas, las letras I y A se distinguen por un único recurso, el color de `brandIA`: #2C4A86 en claro y #AFC5FF en oscuro. Mismo tratamiento dentro de cada tema; no añadir peso, subrayado, tamaño ni separación. En texto corrido, usar `text`, sin resaltar IA. Los nombres accesibles también respetan esta escritura.

### 2.2 Construcción

- Módulo de marca: 32 × 32 unidades, radio de 7 unidades. Cuaderno: dos hojas llenas sin líneas internas, fondo sólido Azul tinta y figura Papel. MaIA: tres puntos y una barra, fondo Azul lavado y figura Azul tinta. El avatar no es un estado ni un distintivo de una persona.
- El archivo óptico de 16 px aumenta ligeramente el grosor de la figura y abre el espacio central del cuaderno. No mezclar las dos geometrías en una firma. Usar el activo de 32 px al escalar hacia arriba.
- Área libre mínima: 0.25 × lado de la marca cuadrada, o 1/6 × altura de la firma, medidos hacia afuera desde los límites del SVG. No colocar texto, divisores u otros íconos dentro de ella.
- Mínimos recomendados: firma horizontal 32 px de altura, wordmark 24 px, ícono/avatar 16 px. Rail: marca de 32 px dentro de módulo de interacción de 44–48 px; tarjeta de MaIA 32 px, en encabezado de sección 40 px cuando sea necesario. Tamaños ópticos por verificar en la tablet física.
- Mantener proporciones y geometría. No rotar, inclinar, estirar, delinear, sombrear, cambiar colores arbitrariamente, superponer sobre fotografía ni recolorear con colores institucionales. Usar los activos del tema en Papel u Hoja, nunca sobre una superficie que comprometa la legibilidad. No usar IA aislada ni convertirla en un símbolo adicional.
- Si el nombre ya está presente al lado de un símbolo decorativo, el símbolo lleva `alt=""`; si el símbolo es el único identificador, la alternativa textual es el nombre. No duplicar anuncios.

## 3. Tokens

`design-tokens.json` es la fuente de valores numéricos, semántica, pares de contraste y medidas. `design-tokens.css` es su representación web de referencia. Los componentes consumen tokens semánticos, no valores hex independientes. No introducir colores por pantalla. Los tokens de modo oscuro son colores diseñados, no una inversión automática.

| Primitivo | Claro | Oscuro | Uso |
| --- | --- | --- | --- |
| paper | #F6F3EC | #181C25 | Fondo general |
| sheet | #FFFDF8 | #222732 | Hoja y controles |
| ink | #1E2230 | #F3EFE7 | Texto principal |
| muted | #5A5E6A | #B7BBC7 | Texto secundario |
| accent | #2C4A86 | #AFC5FF | Acciones, selección, foco y firmas |
| accent_soft | #E6EBF4 | #303D59 | Selección y contexto MaIA |
| success | #2F6B4F | #91C9A9 | Completado/Superada/Resuelto |
| success_soft | #E5EFE7 | #253C32 | Fondo semántico de logro |
| ochre | #925612 | #E7B879 | Pendiente/Activo/revisión/protección |
| ochre_soft | #F5E9D5 | #473822 | Fondo semántico de revisión |
| border | #858894 | #737C8E | Límites de controles |
| divider | #D8D3C9 | #3B414D | Líneas decorativas, no límites imprescindibles |
| accent_hover | #243D70 | #C1D2FF | Botón primario hover |
| accent_pressed | #1E335E | #D3DFFF | Botón primario presionado |

El ocre claro cambia de #9A5B13 a #925612 respecto a 0.1: mayor margen de contraste sobre ocre lavado. El azul de la marca no cambia. El texto normal requiere ≥ 4.5:1 y los límites de controles, indicadores de foco y otros gráficos esenciales ≥ 3:1 respecto a superficies adyacentes. Solo usar combinaciones validadas; para texto sobre fondos lavados, usar `ink`, `accent`, `success` u `ochre` según el estado. `paper` es `onAction` en ambos temas. El divisor decorativo no sustituye el borde de control. Comprobar estados combinados (selección, foco, error) al implementar. El cálculo sRGB del JSON no prueba por sí mismo conformidad WCAG AA del producto.

### 3.1 Tipografía

Newsreader (display, H1, H2, enunciado de Reactivo); Inter (H3, UI, incisos, cifras y controles). Fallbacks: Georgia y system-ui. Usar cifras tabulares en tiempo, índices y métricas. Los SVG de marca usan Noto Serif Medium trazada y no cambian si se cargan las fuentes de interfaz. No usar mayúsculas completas en acciones ni párrafos. Mantener ancho de lectura de 55–75 caracteres para prosa cuando sea posible; el lienzo completo tiene máximo 760 px. No truncar enunciados de Reactivo.

| Token | Fuente | Tamaño/interlineado px | Peso |
| --- | --- | --- | --- |
| display | Newsreader | 40/48 | 500 |
| h1 | Newsreader | 32/40 | 500 |
| h2 | Newsreader | 24/32 | 500 |
| reactivo | Newsreader | 24/34 | 400 |
| h3 | Inter | 18/26 | 600 |
| body | Inter | 16/24 | 400 |
| bodySmall | Inter | 14/20 | 400 |
| caption | Inter | 12/18 | 500 |
| button | Inter | 14/20 | 600 |

Usar tamaños relativos en producción para respetar preferencias del navegador; permitir zoom 200 % y reflujo. No usar texto menor de 12 px para información de producto. Los rótulos del manual pueden ser pequeños, pero no son componentes de lectura prolongada.

### 3.2 Espaciado, radios, bordes y movimiento

Retícula de 4 px: 0, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80. Separación por afinidad: 8 dentro de una relación, 16 entre elementos, 24 entre grupos, 32–48 entre secciones. Radios: 4 (estado/etiqueta), 8 (control), 12 (tarjeta); 7/32 (marca). Evitar píldoras salvo indicadores compactos necesarios. Borde funcional 1 px; foco 2 px con separación 3 px. Sombra no necesaria en superficies normales. Transiciones de 120/180 ms ease-out; preferir cambios instantáneos en Reactivos y estados críticos. Con `prefers-reduced-motion`, eliminar movimientos no esenciales. Nunca animar logros, avatar o tiempo restante para presionar.

### 3.3 Iconografía

`icons/` contiene 23 SVG de referencia: viewBox 24 × 24, stroke currentColor 1.75, extremos y uniones redondos, sin rellenos decorativos. Los controles deben tener objetivo de 44 × 44 px aunque el dibujo mida 24. `aria-label` describe la acción, no el objeto representado. Ícono + texto cuando el significado no es universal; los tooltips no sustituyen nombres accesibles. Usar los íconos de marca solo para la identidad. Nunca usar un fuego, trofeo, chispa o robot.

## 4. Arquitectura y layout

Priorizar desktop y tablet horizontal. Referencia 1280 × 800 CSS px, no dimensiones físicas de pantalla. A ≥1024 px: rail 84 px con etiquetas cortas de una palabra (`Plan`, `Práctica`, `Errores`, `Material`), maestro 320 px (mínimo 300) cuando el destino tiene 2 o más ítems, y detalle flexible con contenido máx. 760 px y margen/padding de 24–32 px. Cuando el destino activo tiene un solo ítem (`Cuaderno de errores`, `Material personal`), la columna maestra se oculta automáticamente en ≥1024 px (liberando 320 px para el cuaderno) y se suprime el botón redundante `Lista` en vistas compactas (<1024 px). Maestro y detalle tienen desplazamiento independiente en producción; el encabezado y controles críticos permanecen accesibles. Las listas son vivas: selección persistente y desplazamiento al elemento seleccionado, no saltos al actualizar datos. Rail: Plan de estudio (`Plan`), Práctica (`Práctica`), Cuaderno de errores (`Errores`), Material personal (`Material`); Simulacro y Diagnóstico son flujos de estudio, no destinos de MaIA. El rail puede alojar ajustes; no agregar funciones fuera de alcance.

En 681–1023 px, rail y un panel a la vez; botón Lista/Atrás explícito en destinos multi-ítem, restaurar foco a la fila seleccionada. En ≤680 px, navegación compacta y un panel; la maqueta usa una barra superior horizontal para preservar objetivos táctiles. En producción validar si la navegación superior funciona mejor que una inferior con Mafer. No comprimir un Reactivo en dos columnas estrechas. Mantener acciones sin superposición en landscape y portrait.

**Contrato unificado de Modo Foco** (aplica por igual a **Diagnóstico**, **Práctica** y **Simulacro**): ocultar rail y maestro; conservar Reactivo, tiempo, navegación, mapa y consulta contextual. Un único control visible **`Pausar y salir de Foco`** y la tecla `Escape` con guarda de confirmación suspenden la sesión sin finalizarla ni perder el avance; `Finalizar` queda como acción separada con confirmación. Precedencia de `Escape`: primero cierra paneles secundarios abiertos dentro de Foco (MaIA, reportar Reactivo), luego abre la guarda de salida, y dentro de la guarda la cancela. En **Simulacro**, `Pausar y salir de Foco` sustituye a *Pausa de emergencia*, guarda progreso, registra la pausa y avisa explícitamente en la guarda que el reloj oficial (`expira_at`) sigue corriendo. Al volver a una vista con sesión suspendida, mostrar una tarjeta explícita de **Sesión en pausa** (`Reanudar` / `Cerrar` o `Descartar` / `Finalizar` con confirmación) sin re-entrar automáticamente a Foco al montar. Implementar reloj robusto por marca de tiempo, sin depender de ticks del navegador. No forzar fullscreen si el dispositivo no lo permite. No mostrar notificaciones distractoras durante Foco.

## 5. Estados semánticos

| Entidad | Estado | Color y señal |
| --- | --- | --- |
| Bloque de estudio | Planeado | Azul lavado, texto azul, calendario |
| Bloque de estudio | Completado | Verde lavado, texto verde, paloma |
| Bloque de estudio | Omitido | Hoja, texto grafito, borde punteado |
| Entrada de error | Pendiente | Ocre lavado, texto ocre, círculo abierto |
| Entrada de error | Superada | Verde lavado, texto verde, paloma |
| Patrón de fallo | Activo | Ocre lavado, texto ocre, ícono de patrón |
| Patrón de fallo | Resuelto | Verde lavado, texto verde, paloma |
| Dibujo protegido | Protección (no estado de avance) | Trama diagonal ocre, texto explícito sobre superficie sólida |

Mantener etiquetas completas, no solo color. Omitido no significa fallo ni penalización. Completado no equivale a Dominio de tema; Superada y Resuelto requieren criterios de producto explícitos. No inventar umbrales de aprendizaje en el Design System. Dibujo protegido no se desplaza automáticamente al replanificar. En un Simulacro, estado del mapa y evaluación son independientes.

## 6. Contratos de componentes

Todos los componentes se implementan con controles HTML nativos o equivalentes semánticos. La apariencia de `preview.html` sirve como referencia, no impone framework ni API. Evitar nombres de entidades alternativos en la interfaz.

| Componente | Entradas / variantes | Comportamiento y accesibilidad |
| --- | --- | --- |
| Button | label, variant primary/secondary/text/icon, disabled, pending, icon | Alto mínimo 44; padding inline 16; radio 8; hover/pressed/focus-visible; carga no cambia ancho ni duplica la acción; label claro. Disabled solo si acción no válida y con motivo cercano cuando sea necesario. |
| BlockCard | Materia/Tema, duración, tipo, estado, contexto, acción | Tarjeta 12 px, padding 16–20; una acción principal; estado textual. En Dibujo protegido, trama solo de fondo y textos en Hoja. No todo bloque es un examen ni una tarea. |
| Reactivo | id, enunciado, incisos 4 o 5, selección, modo, feedback, contexto | Fieldset/radiogroup con legend; incisos A–D o A–E, 52 px mínimo; selección azul, no evaluación implícita. En Práctica, evaluar bajo acción explícita; feedback con explicación y etiquetas Correcto/Revisar. En Simulacro ocultar solución y consulta que revele la respuesta hasta finalizar el Intento. No asumir formatos oficiales. |
| MaiaCard | contexto, título, síntesis, referencia, estado opcional, acción contextual | Avatar de 32 en un encabezado sobre `accent-soft` separado por divisor; contenedor en Hoja con borde `divider` de 1 px, sin borde lateral de acento; título sin colorear IA; 2–4 líneas y acción concreta; no simular chat. En consulta de PDF, referencia de página o mensaje de ausencia de evidencia. No usar avatar en mensajes de sistema genéricos. |
| ReactivoMap | índice, actual, respondido, marcado | Celda 44 × 44, gap 8; contorno para actual; punto para respondido; marca ocre para revisión; `aria-current`, nombre accesible con estados combinados. Marcado independiente de respondido; no mostrar acierto/fracaso durante Simulacro. |
| Rail | destino, selección, etiqueta corta | 84 px, control ≥ 44; ícono + etiqueta visible de 1 palabra (`Plan`, `Práctica`, `Errores`, `Material`); estado activo con borde y fondo; nombre accesible completo; no destino de MaIA. |
| MasterList | filas, seleccionado, filtro, empty | Solo visible cuando el destino tiene ≥ 2 ítems (oculta automáticamente en destinos de 1 ítem). Filas identificables por título/contexto, selección visible, desplazamiento restaurado. En vista compacta regresar al maestro y conservar foco. |
| Focus | sesión, tiempo restante, pausa, navegación | Contrato compartido en Diagnóstico, Práctica y Simulacro: oculta navegación general, preserva Intento; control único `Pausar y salir de Foco` + `Escape` con guarda y precedencia de paneles; reanudación explícita con tarjeta `Sesión en pausa`; `Finalizar` separado con guarda; en Simulacro el reloj sigue contra `expira_at` con aviso; sin alerta agresiva al finalizar. |
| EntradaErrorRow | resumen, estado, razón, nota | En reposo muestra solo resumen (`Materia · Tema`, enunciado resumido, fallos, estado `Pendiente`/`Superada`, píldora de razón o `Sin clasificar` e indicador de nota). La edición (5 razones + nota breve) se abre bajo demanda en acordeón inline de una fila a la vez, con estado de carga por fila y cierre con `Listo`, otra fila o `Escape`. |
| EntrevistaInicial | objetivos en cascada, bloques semanales | Paso 1: selector en cascada (`Institución` → `Área / División` → `Carrera`) sin preselección inicial, primer objetivo como `Principal` y siguientes `Secundario`, navegación de pasos bloqueada sin objetivo activo y auto-agregado de carrera seleccionada al continuar si la lista está vacía. Paso 2: 3 presets rápidos (`Ligero`, `Estándar`, `Intensivo`) + steppers táctiles (`−` / `+`, 44 px) de bloques de `25 min`, `60 min` y `40 min` para Componentes prácticos, con resumen semanal en vivo. |
| Empty/Loading/Error | descripción, acción de recuperación | Mensaje específico, sin adulación ni culpa; ocre para atención, nunca rojo. Anunciar actualizaciones relevantes sin saturar `aria-live`. Mostrar datos existentes al refrescar, cuando sea posible. |

### 6.1 MaIA: contextos permitidos (mini-hilo contextual acotado)

1. Entrevista inicial: interpretación del cierre abierto, resumen verificable, opción de corregir lo interpretado antes de construir Plan de estudio.
2. Patrones de fallo y Puntos de control: evidencia del patrón, impacto y siguiente acción específica. No inferir habilidades o desempeño sin datos. Ejemplo de maqueta: «MaIA detectó un patrón en Álgebra».
3. Reactivo y Tema / Ficha de concepto: «Preguntar a MaIA sobre este paso» o duda puntual sobre el Tema en curso (mini-hilo contextual acotado de 3–5 turnos, nunca conversación general). Respetar el momento de evaluación; durante un Simulacro en curso no facilitar respuestas.
4. Material personal: consulta privada dentro de la ficha del PDF; identificar documento y página. Si no hay evidencia suficiente, explicarlo. No inventar una cita ni compartir archivos del Aspirante.
5. Ayuda breve de uso de la pantalla actual: orientación puntual sobre cómo navegar o usar los controles de la vista abierta (mini-hilo acotado, sin convertirse en chat libre).

MaIA no tiene destino propio, burbuja flotante, mascota ni presencia permanente. Nunca llamarla «Tutor IA», «chatbot», «bot» ni «asistente». La ayuda breve de pantalla se ofrece con un disparador de texto discreto, sin avatar, y solo se despliega a petición. Mantener un registro neutral de los datos del Aspirante, sin exposición pública ni promesas de admisión.

## 7. Voz, vocabulario y contenido

Español de México natural, tuteo, directo y respetuoso. Explicaciones de 2–4 líneas; describe el paso, la evidencia o la acción. Nada de «¡Excelente!», «¡Tú puedes!», emojis decorativos, tono paternalista o frases vacías. Evitar «fallaste»; usar «Revisa este procedimiento». Un botón indica acción, no una promesa.

| Usar | Evitar |
| --- | --- |
| Aspirante | alumno, usuario en UI |
| Institución | universidad como categoría general |
| Área/División y Carrera | categorías genéricas distintas |
| Objetivo de admisión (Principal/Secundario/Presentado) | meta gamificada |
| Sección teórica y Componente práctico | categorías no canónicas |
| Materia y Tema | categorías inventadas |
| Entrevista inicial | onboarding |
| Diagnóstico | examen de ubicación |
| Dominio de tema | XP, nivel |
| Plan de estudio | roadmap en UI |
| Fase: Cimientos, Refuerzo dirigido, Simulacros por Institución, Afinación final | fases alternativas |
| Punto de control, Calendario semanal, Bloque de estudio, Sesión de estudio | checkpoint, sprint |
| Reactivo, Ficha de concepto, Material personal | pregunta como entidad, flashcard, archivos como destino |
| Práctica, Simulacro, Intento | quiz, test genérico |
| Modo Foco | pantalla completa, modo examen, modo inmersivo |
| Cuaderno de errores, Entrada de error, Patrón de fallo | errores como etiqueta de la persona |

### 7.1 Datos del piloto

Mafer: exámenes previstos en junio–julio de 2027 (sin fijar fechas de convocatoria). Principales (~75 %): UNAM Área 4 — Diseño Industrial; UAM División CAD — Diseño Industrial; INBAL — Artes Visuales. Secundario (~25 %): IPN Área 1 — Ing. Bioquímica. Sesiones: huecos de ~25 min, bloque nocturno de 60 min, tres sesiones semanales de 40 min de dibujo en papel. Las horas/días específicos, el reparto entre objetivos principales, el Dominio de tema y los resultados no están informados. Todos los Reactivos, estados, Patrones de fallo e Intentos de la maqueta son ejemplos ficticios; no son evidencias de desempeño ni formatos oficiales de las Instituciones.

## 8. Fuera de alcance y criterios de aceptación

No diseñar ni implementar trámites/convocatorias, otras Instituciones, calificación de dibujo con IA, pagos, suscripciones, comunidad, rankings, gamificación, paneles de padres o tutores, ni chat libre con IA. Mantener estos límites incluso si un componente genérico permite agregarlos.

Antes de aprobar implementación:

- [ ] Ambos temas respetan los tokens; cada par de contraste de uso se comprueba al incorporar nuevas superficies. Estado no depende solo del color.
- [ ] Los activos Cuenta se usan sin modificar; la versión de 16 px permanece reconocible a zoom 100 % en la tablet real. Revisar disponibilidad marcaria por separado.
- [ ] Teclado, lector de pantalla, foco visible y orden lógico; controles con nombre accesible; sin trampas de foco; navegación y diálogos restauran foco.
- [ ] Reflujo a 320 CSS px y zoom 200 %, sin perder Reactivos ni acciones. Contenido matemático y PDFs largos se pueden consultar sin cortar información.
- [ ] 1280 × 800 y 1400 × 875: maestro-detalle útil; Foco preserva selección y tiempo. Validar Galaxy Tab S9+ real, teclado y touch.
- [ ] A–D/A–E y mapa muestran respuesta/marca/actual sin filtrar evaluación durante Simulacro. Revisión y explicación solo cuando corresponde.
- [ ] Dibujo protegido se mantiene ante replanificación; no se califica con IA.
- [ ] MaIA aparece únicamente en los contextos permitidos (mini-hilo contextual acotado de 3–5 turnos); referencias de PDF verificables y privadas; sin chat libre global ni burbuja flotante.
- [ ] Revisar flujos con Mafer: iniciar una Sesión de 25 min, retomar un Bloque de estudio, revisar una Entrada de error, navegar con tablet y salir de Foco.

La demostración HTML prueba la presentación, selección de incisos, revisión en Práctica, mapa, marcado, navegación, temas y reloj en memoria. No es la aplicación final, no implementa persistencia, gestión de PDFs, evaluación de aprendizaje, autenticación ni Simulacro completo. No incluye fuentes de terceros. No supone stack. Congelar cambios de identidad después de validar la versión en dispositivos; cualquier cambio de tokens o estados se versiona.
