# Prototipo desechable del flujo principal para validar con Mafer

Type: prototype
Status: resolved
Blocked by: 03, 04, 05

## Question

¿Cómo se siente en pantalla el flujo completo desde la entrevista inicial hasta el calendario semanal, una sesión corta de práctica/simulacro y el cuaderno de errores — y qué ajustes surgen al revisarlo pensando en el uso real de Mafer?

El objetivo es construir un prototipo desechable (throwaway) centrado en validar la experiencia, densidad de información, tono directo y claridad de la ruta antes de cerrar arquitectura e implementación.

## Answer

### Veredicto

Dirección visual y flujo principal **validados** sobre la identidad definitiva **Ruta 02 · Cuenta («El cuaderno de taller») + MaIA**, consolidada en [DESIGN.md](../../DESIGN.md) y navegable en [docs/design/preview.html](../../docs/design/preview.html) (evolución del prototipo desechable previo de 3 variantes en [prototype-flujo-principal.html](../prototype-flujo-principal.html)).

### Decisiones y hallazgos confirmados

1. **Arquitectura de pantallas validada**: esquema maestro-detalle (rail lateral + lista + área de detalle con ancho de lectura controlado) adaptado a desktop y Galaxy Tab S9+, con **modo foco** limpio durante `Práctica` y `Simulacro`.
2. **Tono y presencia de IA**: paleta editorial claro/oscuro de alto contraste, estados semánticos sobrios (sin gamificación ni ruido visual) y **MaIA** estrictamente contextual (sin chat flotante invasivo).
3. **Ajuste visual obligatorio para implementación / pulido**: **evitar el borde de acento/sombreado en el lado izquierdo de las tarjetas** (p. ej. el `border-left: 3px solid` usado en tarjetas de `MaIA`, bloques de feedback y etiquetas de aviso en el preview actual). Se corregirá en la pasada de diseño/implementación con `/impeccable`, y queda como regla explícita para `spec.md`.
4. **Activos de referencia**:
   - Maqueta oficial del sistema de diseño y flujo: [docs/design/preview.html](../../docs/design/preview.html) y [DESIGN.md](../../DESIGN.md).
   - Prototipo desechable inicial (3 variantes A/B/C): [prototype-flujo-principal.html](../prototype-flujo-principal.html).
   - La prueba física con Mafer en la Galaxy Tab S9+ permanece registrada en la sección `Not yet specified` del mapa.
