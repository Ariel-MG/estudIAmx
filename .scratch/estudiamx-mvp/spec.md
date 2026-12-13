# Especificación del MVP: estudIAmx

> **Estado**: Cerrada y validada (destino del [Mapa de Wayfinder](map.md)). Lista para desglosar en tickets de implementación por un solo desarrollador.
> **Vocabulario canónico**: [GLOSSARY.md](../../GLOSSARY.md)
> **Sistema de diseño**: [DESIGN.md](../../DESIGN.md) y maqueta navegable [docs/design/preview.html](../../docs/design/preview.html)
> **ADRs**:
> - [0001 — Estrategia híbrida de contenido y Material personal aislado](../../docs/adr/0001-contenido-hibrido-y-material-personal-aislado.md)
> - [0002 — Motor determinístico separado de MaIA en mini-hilos contextuales](../../docs/adr/0002-motor-deterministico-y-maia-contextual.md)
> - [0003 — Arquitectura del piloto: PWA + FastAPI en Docker + LLM local en silver-moose + Supabase](../../docs/adr/0003-arquitectura-piloto-pwa-fastapi-silver-moose-supabase.md)
> **Investigaciones de respaldo**: [examenes-oficiales.md](research/examenes-oficiales.md) · [aws-hosting-y-llm-local.md](research/aws-hosting-y-llm-local.md)

---

## 1. Propósito, usuaria piloto y alcance

**estudIAmx** es una plataforma de preparación personalizada para aspirantes de nivel medio-superior en México que presentan exámenes de admisión a licenciatura.

- **Usuaria piloto real**: Mafer (perfil artístico, exámenes en junio–julio 2027: UNAM Área 4 Diseño Industrial / Artes Visuales, UAM División CAD Diseño Industrial, IPN Área 1 Ing. Bioquímica, INBAL Artes Visuales; trabaja en una cafetería y estudia tanto en bloques largos como en huecos cortos de ~25 min).
- **Alcance institucional del MVP**: **UNAM**, **IPN**, **UAM** e **INBAL** (estructura verificada en [examenes-oficiales.md](research/examenes-oficiales.md)).
- **Dispositivos prioritarios**: Desktop y tablet horizontal (**Galaxy Tab S9+**, 12.4" 16:10), con soporte responsivo en celular para huecos cortos (~25 min).
- **Restricción de ejecución**: 1 solo desarrollador; prioridad en lanzar rápido para el piloto de Mafer a costo \$0/mes sobre una base limpia y migrable.
- **Idioma y tono**: Español de México natural, directo, sin relleno ni motivación vacía.

### Fuera de alcance del MVP

- Trámites, convocatorias y requisitos administrativos (la plataforma es solo para estudiar).
- Universidades fuera del paquete inicial (EXANI-II/CENEVAL general, universidades estatales y privadas).
- Evaluación automática con IA de dibujo, carpeta artística o pruebas prácticas (se agendan y registran como prioridad en el `Calendario semanal`, pero sin evaluación automática).
- Monetización, pagos y suscripciones.
- Comunidad, foros, rankings, rachas gamificadas o grupos.
- Rol separado de tutor o acompañante.
- Notificaciones push y modo *offline-first* completo.

---

## 2. Modelo de dominio y extensibilidad

El vocabulario canónico de 26 términos (25 de dominio + `MaIA`) vive en [GLOSSARY.md](../../GLOSSARY.md) y debe reflejarse consistentemente en el esquema de base de datos, API y UI:

- **Catálogo académico**: `Institución` → `Área / División` → `Carrera` → `Examen de admisión` (compuesto por `Secciones teóricas` con distribución oficial de `Materias`/`Temas` y reglas de ponderación —como 70/30 con promedio de bachillerato en UAM— y, cuando aplica, `Componentes prácticos`).
- **Taxonomía compartida**: `Materia` y `Tema` son canónicos y compartidos entre `Instituciones` para unificar el `Dominio de tema` del `Aspirante`; los `Temas` pueden declarar dependencias de prerrequisito dentro de su `Materia`.
- **Planificación**: `Entrevista inicial` → `Diagnóstico` → `Plan de estudio` (4 `Fases`, `Puntos de control`) → `Calendario semanal` (`Bloques de estudio` *Planeado* / *Completado* / *Omitido*) → `Sesión de estudio`.
- **Evaluación y errores**: `Reactivo` (con examen de referencia y origen propio verificado), `Ficha de concepto`, `Material personal`, `Práctica`, `Simulacro`, `Intento` (con tiempo invertido) → `Entrada de error` (*Pendiente* / *Superada*) dentro del `Cuaderno de errores` → `Patrón de fallo` (*Activo* / *Resuelto*).
- **Acompañamiento**: `MaIA`.

### Extensibilidad post-MVP (restricción de diseño de datos)

Todas las entidades del catálogo (`Institución`, `Área / División`, `Carrera`, `Examen de admisión`, `Sección teórica`, `Componente práctico`, número de incisos, duración oficial y reglas de ponderación) se modelan como **datos configurables en PostgreSQL**, nunca reglas *hardcodeadas* en código. Esto permite incorporar después EXANI-II/CENEVAL y universidades estatales sin rehacer el esquema ni el motor de planeación.

---

## 3. Experiencia y flujos principales

### 3.1 Entrevista inicial y Diagnóstico

- **Entrevista inicial (~5 min)**:
  - Flujo estructurado paso a paso con selectores ligeros + campo opcional abierto al final para contexto real (turnos, huecos cortos, preocupaciones).
  - Captura: `Objetivos de admisión` (`Institución`, `Carrera`, prioridad *Principal* / *Secundario*), ventanas estimadas de examen precargadas y editables, disponibilidad semanal por ranuras (huecos cortos ~20–30 min y bloques largos 45–90 min), cuota semanal prioritaria de `Componentes prácticos`, promedio de bachillerato opcional (para ponderación UAM) y autopercepción en 3 niveles (*fuerte / regular / en cero*) por `Materia`.
  - Todos los datos son editables posteriormente sin rehacer el `Diagnóstico`. Al terminar, se genera de inmediato un `Plan de estudio` preliminar y el primer `Calendario semanal`.
- **Diagnóstico fraccionado por `Materia` canónica**:
  - Mini-bloques de ~10–15 min (~8–12 `Reactivos` de `Temas` troncales) por `Materia` compartida, sin repetir por `Institución`.
  - **Nunca bloqueante**: el `Aspirante` puede estudiar con su `Plan de estudio` preliminar mientras completa el `Diagnóstico` en sus primeros días.
  - Botón explícito **"No la sé / Saltar"**, medición silenciosa de tiempo **sin cronómetro visible**, sin feedback disruptivo pregunta por pregunta (resumen al cierre del mini-bloque).
  - **Excluido del `Cuaderno de errores`**: sus `Intentos` fallidos o saltados solo calibran el `Dominio de tema` inicial.
- **Diagnóstico honesto y `Puntos de control`**:
  - Al completar las `Materias` de un `Objetivo de admisión`, se presenta un reporte directo de brecha real.
  - Si se detecta una brecha crítica (nivel inicial muy bajo + peso alto + tiempo ajustado), se propone agendar un `Punto de control` fechado a 4–6 semanas. En esa fecha, el `Aspirante` decide con evidencia entre *mantener igual*, *reasignar horas*, *bajar a Secundario* o *pausar/retirar el objetivo*. La plataforma nunca altera ni elimina un objetivo automáticamente.

### 3.2 Plan de estudio, Calendario semanal y reajuste dinámico

- **4 `Fases` canónicas**: `Cimientos` (~40%), `Refuerzo dirigido` (~30%), `Simulacros por Institución` (~20%) y `Afinación final` (~10%).
  - **Horizontes largos (>6 meses)**: `Simulacros por Institución` + `Afinación final` se acotan a las últimas **10–12 semanas** previas al primer examen, con un `Simulacro` de pulso cada ~6–8 semanas durante `Refuerzo dirigido`.
  - **Horizontes cortos (<8 semanas)**: `Cimientos` y `Refuerzo dirigido` se fusionan en *Refuerzo intensivo* sobre `Temas` de mayor rentabilidad.
  - Transición híbrida: el calendario rige el paso entre `Fases`; el `Dominio de tema` rige qué `Temas` se priorizan dentro de cada `Fase`.
- **Convivencia de múltiples `Objetivos de admisión`**:
  - Reparto base ~75% a `Materias`/`Temas` de objetivos *Principales* (aprovechando traslape canónico) y ~25% a `Temas` exclusivos de *Secundarios*.
  - **Sesgo de cercanía**: en las últimas 3–4 semanas previas a un examen específico, sube temporalmente el peso de sus `Temas` y formato.
  - **Cierre al presentar**: al confirmar un objetivo como *Presentado*, el 100% del presupuesto teórico se reasigna de inmediato a los objetivos restantes.
- **Aterrizaje al `Calendario semanal`**:
  - Orden estricto de asignación: (1) `Componentes prácticos` primero (protegidos, no desplazables por teoría), (2) ranuras cortas (~20–30 min) exclusivamente para `Práctica` de 1 `Tema` o repaso rápido del `Cuaderno de errores`, (3) ranuras largas (45–90 min) para `Temas` nuevos/débiles y `Simulacros` completos en ventanas dedicadas.
  - Agenda día a día con **flexibilidad de 1 toque** (mover o intercambiar bloques dentro de la semana) y soporte a `Sesiones de estudio` libres que actualizan `Dominio de tema` y ofrecen marcar como *Completado* un bloque coincidente.
- **Política anti-deuda, pausas y reajuste**:
  - Un bloque no realizado pasa a *Omitido*; **nunca** se acumula como deuda roja sobre el día siguiente.
  - Tras pausas largas (≥7–10 días sin estudiar), se recalcula limpiamente desde hoy sin regaños, con 2–3 días de arranque ligero.
  - **Reajuste en dos velocidades**: micro-ajuste semanal automático (con resumen de 2–3 líneas) + revisión estructural cada ~4 semanas o en un `Punto de control` (siempre confirmada por el `Aspirante`).
  - **Estancamiento**: rotación espaciada anti-agotamiento (intercala otras `Materias`/`Temas` y devuelve el `Tema` trabado cada 2–3 días en dosis cortas) + **candado de prerrequisitos** (retiene `Temas` dependientes sin bloquear `Materias` independientes).

### 3.3 Práctica, Simulacros, Cuaderno de errores y Patrones de fallo

- **`Práctica`**:
  - Feedback inmediato por `Reactivo` (explicación concisa + desarrollo paso a paso desplegable), guardado progresivo sin penalización al cerrar antes.
  - Medición silenciosa de tiempo con detección de inactividad; marca *atasco de tiempo* si acierta pero excede ~2× el tiempo objetivo.
  - Conserva el formato nativo del examen de referencia (4 incisos UNAM/IPN, 5 incisos UAM) con etiqueta discreta (`Estilo UNAM`, `Estilo UAM`, etc.).
- **`Simulacro`**:
  - Siempre en extensión y duración oficial de un único `Examen de admisión` (UNAM 120/3h, IPN 140/3h, UAM CAD 80/2h, INBAL según estructura vigente), con navegación libre, bandera "marcar para revisar", mapa de respuestas, corte automático al agotarse el reloj y pausa de emergencia registrada.
  - Política de frescura: (1) `Reactivos` nunca vistos → (2) variaciones equivalentes → (3) reutilización antigua solo como último recurso.
  - Al finalizar: resumen inmediato (incluyendo ponderación 70/30 en UAM si hay promedio) y revisión post-simulacro desacoplada (todos los fallos y atascos pasan como *Pendientes* al `Cuaderno de errores` sin bloquear el cierre).
- **`Cuaderno de errores`**:
  - Captura automática de fallos y *atascos de tiempo* en `Práctica` y `Simulacro` (excluido `Diagnóstico`).
  - Etiquetado opcional de 1 toque con **5 razones cerradas** (*No sabía el concepto / tema*, *Error de procedimiento / cálculo*, *Error de lectura / trampa*, *Confusión entre opciones*, *Falta de tiempo / atasco* —auto-asignada ante atasco o blanco por reloj) + nota breve de 1 línea.
  - Superación con **1 `Intento` exitoso y ágil diferido (≥24h)**, priorizando variación equivalente.
  - Dos vistas: acción principal **"Repasar pendientes"** (cola inteligente de 8–12 elegibles para huecos de ~25 min) + **vista filtrable** por `Materia`, `Tema`, `Institución`, razón y estado.
- **`Patrones de fallo`**:
  - Detección determinística en ventana de 14–21 días: **≥3 `Entradas de error`** con mismo `(Tema + razón)` o **≥4** con misma razón transversal en una `Materia`.
  - Al activarse, `MaIA` sintetiza en 1–2 líneas el patrón y el motor activa una intervención concreta según la razón (`Ficha de concepto` + prerrequisito, ejercicios paso a paso, micro-recordatorio de lectura/descarte, o `Práctica` de ritmo con cronómetro).
  - Cierre automático a *Resuelto* tras 1–2 `Prácticas` recientes con ≥75–80% sin atascos.

---

## 4. Estrategia de contenido, precisión académica y MaIA

Ver [ADR 0001](../../docs/adr/0001-contenido-hibrido-y-material-personal-aislado.md) y [ADR 0002](../../docs/adr/0002-motor-deterministico-y-maia-contextual.md).

- **Banco global 100% propio verificado *offline***:
  - `Reactivos` base + 2–3 variaciones equivalentes por concepto clave, explicaciones específicas por inciso y `Fichas de concepto` (~200–350 palabras por `Tema`).
  - Fórmulas en **LaTeX (KaTeX)**, gráficas/geometría en **SVG determinístico** e imágenes curadas manualmente para Historia del Arte y percepción espacial 3D (UAM CAD), nunca generadas al vuelo por IA.
  - **Pipeline de verificación en 3 capas**: (1) verificación programática Python/SymPy en ciencias exactas, (2) doble pase con auditor IA independiente (distinta familia de modelo), (3) muestreo humano del desarrollador + botón *"Reportar error"* en vivo que envía el `Reactivo` a cuarentena.
- **Entrega de contenido en 2 olas (Seed del piloto)**:
  - **Ola 1 (arranque con Mafer)**: estructura completa de las 4 `Instituciones` en catálogo, poblando primero `Reactivos` verificados y `Fichas de concepto` para las `Materias` y `Temas` de los 4 `Objetivos de admisión` de Mafer (UNAM Área 4, UAM CAD, IPN Área 1, INBAL Artes Visuales). Prioridad inicial: `Diagnóstico` + `Temas` de `Cimientos` (~15–20 `Reactivos` por `Tema` troncal con variaciones), completando bancos de `Simulacro` antes del primer simulacro de pulso (semanas 6–8).
  - **Ola 2 (post-piloto)**: expansión al resto de áreas/divisiones de UNAM, IPN y UAM.
- **`Material personal` privado**:
  - Subida de PDFs propios del `Aspirante` (guías adquiridas o apuntes) a Storage privado con RLS estricto y borrado total disponible; usado solo para consulta personal con `MaIA`, jamás compartido ni mezclado con el banco global o `Simulacros`.
- **Guía de voz y alcance de `MaIA`**:
  - Prohibido: openings aduladores, motivación vacía, relleno introductorio, listas infladas y emojis decorativos.
  - Obligatorio: español de México directo y respetuoso, ir al grano desde la primera oración, límites estrictos (2–4 líneas por explicación de inciso; ≤1 párrafo + acción concreta en síntesis de `Patrones de fallo`). Validado con *golden set* (~15–20 ejemplos) y calibración con Mafer en semana 1.
  - `MaIA` opera solo como **mini-hilo contextual acotado (3–5 turnos)** anclado a la vista actual: cierre abierto de `Entrevista inicial`, síntesis de `Patrones de fallo` / `Puntos de control`, dudas puntuales en `Reactivos` o `Tema`/`Ficha de concepto`, consultas sobre `Material personal` y ayuda breve sobre la pantalla actual. Prohibido chat libre global o burbuja flotante.

---

## 5. Diseño visual, UX y checklist pre-piloto

- **Identidad y Design System**: **Ruta 02 · Cuenta («El cuaderno de taller») + MaIA**, documentada en [DESIGN.md](../../DESIGN.md) con tokens en `docs/design/design-tokens.css`, SVG maestros y maqueta [docs/design/preview.html](../../docs/design/preview.html).
- **Arquitectura de pantallas**: maestro-detalle (rail lateral + lista + área de detalle con ancho de lectura controlado) adaptado a desktop y Galaxy Tab S9+, con **modo foco** limpio durante `Práctica` y `Simulacro`.
- **Regla visual obligatoria de implementación**: **evitar bordes de acento o sombreados en el lado izquierdo de las tarjetas** (corrigiendo el `border-left: 3px solid` presente en el preview para tarjetas de `MaIA`, bloques de feedback y avisos durante la pasada de pulido con `/impeccable`).

### Checklist de validación pre-piloto

- [ ] Validar flujos reales con Mafer en la **Galaxy Tab S9+** física y en celular (huecos cortos de ~25 min).
- [ ] Ejecutar pasada de pulido UI con `/impeccable` (eliminando bordes de acento izquierdos en tarjetas y verificando densidad/jerarquía).
- [ ] Instalar y servir correctamente las tipografías definitivas (`Newsreader`, `Inter`, `Noto Serif Medium`).
- [ ] Correr auditoría integral de accesibilidad (contraste claro/oscuro, navegación por teclado, foco visible, lectores de pantalla).
- [ ] Revisar disponibilidad marcaria básica de **Cuenta** / **estudIAmx** antes de cualquier apertura pública post-piloto.

---

## 6. Arquitectura técnica y stack

Ver [ADR 0003](../../docs/adr/0003-arquitectura-piloto-pwa-fastapi-silver-moose-supabase.md) y [aws-hosting-y-llm-local.md](research/aws-hosting-y-llm-local.md).

- **Frontend**: PWA en **React + TypeScript + Vite** (`vite-plugin-pwa`), **KaTeX**, **SVG determinístico** y tokens de `docs/design/design-tokens.css`, desplegada en **Cloudflare Pages** (\$0/mes).
- **Resiliencia en cliente**: tolerancia a micro-cortes (persistencia local en navegador de la `Práctica` o `Simulacro` en curso con sincronización de `Intentos` al recuperar señal).
- **Backend**: **Python (FastAPI)** en contenedor **Docker** con todo el motor determinístico, verificación simbólica (`SymPy`), ingesta asíncrona de PDFs y capa IA.
- **Datos, Auth y Storage**: **Supabase** (PostgreSQL con RLS por `Aspirante`, Auth restringida a **lista blanca de correos** en el piloto y Storage privado para `Material personal`).
- **Infraestructura del piloto (\$0/mes)**: FastAPI + microservicio LLM local corriendo en **`silver-moose`** (RTX A4000 16 GB VRAM, 31 GB RAM), expuestos vía **Cloudflare Tunnel + Cloudflare Access** con validación de JWT de Supabase en FastAPI. Ruta de escalado: mover el contenedor Docker de FastAPI a nube ligera (Fly.io / Railway / Lightsail) dejando todo el estado en Supabase.
- **Capa de IA**: adaptador multimodelo (interfaz OpenAI / LiteLLM) con streaming **SSE** (respetando límite de 100 s de Cloudflare Tunnel) y **fallback automático a Google Gemini API** (con tope mensual en servidor) si un PDF excede la VRAM local o el servicio local falla.

---

## 7. Hoja de ruta de implementación (4 hitos verticales)

1. **Hito 0 — Cimientos técnicos y Design System**: monorepo/estructura base (React+TS+Vite PWA + FastAPI/Docker), esquema inicial en Supabase con RLS y catálogo configurable de las 4 `Instituciones`, Auth con lista blanca, túnel en `silver-moose` y componentes base de `Cuenta` pulidos con `/impeccable` (sin bordes izquierdos en tarjetas).
2. **Hito 1 — Entrevista inicial, Plan de estudio y Calendario semanal**: flujo de `Entrevista inicial`, generación determinística del `Plan de estudio` (4 `Fases`, reparto 75/25, topes por horizonte), `Calendario semanal` con `Componentes prácticos` protegidos, flexibilidad de 1 toque, política anti-deuda y registro manual de sesiones prácticas.
3. **Hito 2 — Diagnóstico, Práctica, Cuaderno de errores y Banco Ola 1**: pipeline *offline* en Python (3 capas + *golden set*) poblando Ola 1 (`Diagnóstico` + `Cimientos`), mini-bloques de `Diagnóstico` con reporte honesto y `Puntos de control`, modo foco de `Práctica` con tolerancia a micro-cortes y medición silenciosa de *atasco de tiempo*, y `Cuaderno de errores` (5 razones, cola inteligente y vista filtrable). *→ Punto de entrada temprano de Mafer al piloto.*
4. **Hito 3 — Simulacros, Patrones de fallo, MaIA contextual y Material personal**: `Simulacros` completos por `Institución` (incluyendo ponderación 70/30 UAM, frescura y revisión desacoplada), detección de `Patrones de fallo` + intervenciones + micro-ajuste semanal completo, mini-hilos SSE de `MaIA` con fallback a Gemini API, y subida/consulta privada de `Material personal` en PDF. *→ Listo antes del primer simulacro de pulso (semanas 6–8).*

---

## 8. Métricas del piloto con Mafer y criterios de iteración

Durante las primeras 4–6 semanas de uso real con Mafer se observarán **4 señales concretas** (consultables en Postgres + revisión semanal breve con ella):

1. **Adherencia real al `Calendario semanal`**: porcentaje de `Bloques de estudio` completados vs. omitidos, diferenciando huecos cortos (~25 min) y protección efectiva de `Componentes prácticos`.
2. **Eficacia del `Cuaderno de errores`**: tasa de etiquetado de razones, tasa de superación diferida (≥24h) y resolución de `Patrones de fallo` activos.
3. **Calidad de contenido y tono de `MaIA`**: calibración en semana 1 sobre ~10 explicaciones reales + conteo de `Reactivos` enviados a cuarentena vía *"Reportar error"*.
4. **Estabilidad técnica y UX**: incidencias de micro-cortes/sincronización, tiempos de respuesta SSE de `MaIA` y ergonomía en la Galaxy Tab S9+ y celular.

### Regla de despliegue seguro durante el piloto

Todo cambio desplegado mientras Mafer usa la plataforma debe aplicarse mediante **migraciones aditivas** (y *feature flags* cuando cambie comportamiento), garantizando que **nunca se resetee su `Calendario semanal` ni se pierdan sus `Intentos`, `Entradas de error` o `Material personal`**.
