# Mapa: Especificación del MVP de estudIAmx

## Destination

Llegar a una especificación (`spec.md`) completa y validada del MVP de `estudIAmx` — una plataforma para aspirantes de preparatoria en México que preparan sus exámenes de admisión universitaria (iniciando con UNAM, IPN, UAM e INBA, con Mafer como primera usuaria piloto para junio–julio 2027) — con su modelo de dominio, experiencia principal, estrategia de contenido/IA y stack técnico cerrados, lista para pasar a implementación por un solo desarrollador.

## Notes

- **Dominio**: Preparación personalizada para exámenes de admisión a licenciatura en México (nivel medio-superior → universidad).
- **Usuaria piloto real**: Mafer (perfil artístico, exámenes en junio–julio 2027: UNAM Área 4 Diseño Industrial / Artes Visuales, UAM Diseño Industrial, IPN Área 1 Ing. Bioquímica, INBA Artes Visuales; tiene cafetería y aprovecha huecos cortos de ~25 min).
- **Alcance institucional MVP**: UNAM, IPN, UAM e INBA.
- **Pruebas prácticas vs. teóricas**: El plan y calendario respetan e incluyen bloques de práctica manual/dibujo como prioridad, pero el motor de ejercicios, simulacros cronometrados y diagnóstico automático se limita en el MVP a materias teóricas / opción múltiple.
- **Contenido e IA**: Enfoque híbrido (temarios y guías oficiales como columna vertebral + IA controlada para adaptación, análisis de errores, variaciones de ejercicios y explicaciones).
- **Tono y estilo**: Directo, sin relleno, sin motivación vacía; materiales que se sientan escritos por una persona, no por IA genérica.
- **Diseño visual, prototipos y marca**: Identidad definitiva **Ruta 02 · Cuenta** («El cuaderno de taller») + asistente **MaIA** (ocho en numeración maya) cerrados en [DESIGN.md](../../DESIGN.md) y [docs/design/](../../docs/design/) (Design System v1.0, tokens JSON/CSS, 16 SVG de marca, 23 íconos y maqueta navegable `preview.html`).
- **Dispositivo prioritario del piloto**: Desktop y tablet horizontal (**Galaxy Tab S9+**, 12.4" 16:10), con buen soporte responsivo para huecos cortos.
- **Restricciones de ejecución**: 1 solo desarrollador; stack aún no definido (se decide al final tras aterrizar producto, dominio y UX); prioridad en salir rápido para el piloto de Mafer pero con base limpia para escalar.
- **Idioma**: Español.
- **Skills a consultar**: `grilling` y `domain-modeling` (actualizar `GLOSSARY.md` en la raíz del repo conforme se cierren términos del dominio).

## Decisions so far

<!-- Índice de tickets resueltos: una línea por decisión cerrada con enlace al ticket -->
- [Investigación de estructura de exámenes oficiales (UNAM, IPN, UAM, INBA)](issues/01-investigacion-examenes-oficiales.md): Verificados formatos vigentes (UNAM 120/3h/4 incisos, IPN 140/3h/4 incisos, UAM CAD 80/2h/5 incisos en línea + 70/30 promedio, INBAL multietapa con EXANI-II/carpeta/dibujo/entrevista) y disponibilidad de guías oficiales en [examenes-oficiales.md](research/examenes-oficiales.md).
- [Modelo de dominio y glosario canónico de estudIAmx](issues/02-modelo-de-dominio-y-glosario.md): Cerrados 25 términos canónicos en [GLOSSARY.md](../../GLOSSARY.md) (`Institución` → `Área / División` → `Carrera` → `Examen de admisión` con `Secciones teóricas` y `Componentes prácticos`; taxonomía compartida `Materia`/`Tema` con `Dominio de tema`; `Plan de estudio` unificado por prioridad; `Reactivo` con examen de referencia y origen; `Simulacro` separado por institución; `Intento` con tiempo invertido → `Entrada de error` por fallo o atasco de tiempo → `Patrón de fallo`).
- [Entrevista inicial y diagnóstico de aptitudes](issues/03-entrevista-inicial-y-diagnostico.md): Flujo estructurado (~5 min) + cierre abierto con autopercepción en 3 niveles y ranuras semanales (huecos cortos/largos) que entrega un `Plan de estudio` preliminar inmediato; `Diagnóstico` fraccionado por `Materia` canónica (~10–15 min, con "No la sé", sin cronómetro visible, sin bloquear el estudio y excluido del `Cuaderno de errores`); reporte honesto de brecha con `Puntos de control` fechados (4–6 semanas) siempre a decisión del `Aspirante`.
- [Ruta por fases, calendario semanal y reajuste dinámico](issues/04-rutas-calendario-y-adaptacion.md): 4 `Fases` canónicas (`Cimientos`, `Refuerzo dirigido`, `Simulacros por Institución`, `Afinación final`) con topes para horizontes extremos y simulacros de pulso; reparto ~75/25 entre objetivos *Principales*/*Secundarios* + sesgo de cercanía y cierre al marcar *Presentado*; `Calendario semanal` día a día flexible con `Componentes prácticos` protegidos, ranuras cortas solo para `Práctica`/errores y soporte a sesiones libres; política anti-deuda (`Omitido` sin acumulación), reinicio limpio tras pausas largas, reajuste en dos velocidades (semanal automático + revisión estructural confirmada) y estancamiento resuelto con rotación espaciada + candado de prerrequisitos.
- [Práctica por materia, simulacros y cuaderno de errores](issues/05-practica-simulacros-y-cuaderno-de-errores.md): `Práctica` con feedback inmediato, guardado progresivo, medición silenciosa de *atasco de tiempo* (~2× con detección de inactividad) y formato nativo por `Institución`; `Simulacro` siempre en extensión oficial con navegación libre, pausa de emergencia registrada, rotación ponderada/frescura de `Reactivos` y revisión post-simulacro desacoplada; `Cuaderno de errores` con captura automática, 5 razones de 1 toque, superación con 1 acierto ágil diferido (≥24h) y cola inteligente + vista filtrable; `Patrones de fallo` con detección determinística (≥3 tema+razón o ≥4 materia+razón) + síntesis IA e intervenciones concretas por tipo de razón.
- [Estrategia híbrida de contenido y tono natural de la IA](issues/06-estrategia-de-contenido-y-tono-ia.md): Banco global 100% de `Reactivos` propios pre-generados y verificados *offline* (calibrados con guías/temarios oficiales, LaTeX/SVG + imágenes curadas para arte/CAD, explicaciones por inciso y `Fichas de concepto`), más `Material personal` privado por cuenta (PDFs aislados tipo NotebookLM solo para consulta); lógica de planeación/errores 100% determinística e IA acotada a generación *offline*, síntesis y dudas puntuales; verificación en 3 capas (Python/SymPy + auditor IA + muestreo humano/cuarentena) y Guía de voz estricta con *golden set* + calibración con Mafer en semana 1.

- [Identidad de marca y Design System v1.0 (Ruta 02 · Cuenta + MaIA)](../../DESIGN.md): Identidad «El cuaderno de taller» cerrada con paleta editorial claro/oscuro (56/56 pares de contraste verificados), tipografía Newsreader + Inter + Noto Serif Medium, arquitectura maestro-detalle, **MaIA** registrada en [GLOSSARY.md](../../GLOSSARY.md) con presencia estrictamente contextual, y paquete de 51 archivos integrado en [DESIGN.md](../../DESIGN.md) y [docs/design/](../../docs/design/).
- [Prototipo desechable del flujo principal para validar con Mafer](issues/07-prototipo-de-flujo-principal.md): Flujo principal y arquitectura maestro-detalle + modo foco validados sobre la maqueta [preview.html](../../docs/design/preview.html) (evolución de [prototype-flujo-principal.html](prototype-flujo-principal.html)), con la restricción explícita de evitar bordes de acento/sombreado en el lado izquierdo de las tarjetas (a pulir en implementación con `/impeccable`).
- [Plataforma cliente, arquitectura y stack técnico](issues/08-plataforma-arquitectura-y-stack.md): Web responsiva/PWA (**React + TypeScript + Vite + KaTeX**) en Cloudflare Pages (\$0), backend **Python (FastAPI)** en Docker junto al microservicio LLM local en `silver-moose` (RTX A4000 16 GB) vía **Cloudflare Tunnel + Access** (\$0 en piloto, migrable a nube), **Supabase** (Postgres + Auth con lista blanca + Storage privado RLS), tolerancia a micro-cortes sin push, adaptador multimodelo con **fallback automático a Google Gemini API** y `MaIA` como mini-hilo contextual acotado (3–5 turnos, ampliado a dudas de `Tema` y ayuda de uso); respaldo en [aws-hosting-y-llm-local.md](research/aws-hosting-y-llm-local.md).
- [Consolidación de la especificación final del MVP](issues/09-especificacion-mvp.md): Cerrada [spec.md](spec.md) integrando todas las decisiones del mapa (con seed en 2 olas para Mafer, 4 señales del piloto + despliegue seguro, checklist pre-piloto, extensibilidad por catálogo configurable y 4 hitos verticales) y registrados 3 ADRs en `docs/adr/` (`0001`–`0003`).

## Not yet specified

<!-- Vacío: toda la niebla se graduó a spec.md; mapa completado y listo para pasar a implementación. -->

## Out of scope

- **Trámites, convocatorias y requisitos administrativos**: Explícitamente fuera del producto; la plataforma es solo para estudiar.
- **Universidades fuera del paquete inicial**: EXANI-II/CENEVAL, universidades estatales (UDG, BUAP, UANL, etc.) y privadas quedan fuera del MVP.
- **Evaluación automática con IA de dibujo o pruebas prácticas**: Las sesiones de dibujo se agendan y registran como prioridad en el calendario, pero no se evalúan automáticamente con IA en el MVP.
- **Monetización, pagos y suscripciones**: Fuera del MVP; primero se valida utilidad real con el piloto.
- **Comunidad / funciones sociales**: Foros, rankings o grupos quedan fuera del MVP.
- **Rol separado de tutor / acompañante**: No habrá panel o flujo separado para un tercero (hermano, padre o maestro) en el MVP.
