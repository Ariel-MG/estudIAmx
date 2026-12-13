# 12: Simulacros completos por Institución y revisión desacoplada

**What to build:** La experiencia completa de `Simulacros` cronometrados por `Institución` (incluyendo la ampliación del banco Ola 1 para cubrir `Simulacros` completos de los 4 `Objetivos de admisión` del piloto antes del primer simulacro de pulso en semanas 6–8). Cada `Simulacro` replica fielmente la extensión, número de incisos, distribución oficial de `Materias`/`Temas` y duración de un único `Examen de admisión` (UNAM 120/3h, IPN 140/3h, UAM CAD 80/2h, INBAL según estructura vigente), ofrece navegación libre, bandera "marcar para revisar", mapa de respuestas, corte automático al agotarse el reloj, pausa de emergencia registrada, tolerancia a micro-cortes, política de frescura de `Reactivos`, resumen inmediato (con ponderación 70/30 en UAM si hay promedio de bachillerato) y pase automático de todos los fallos y atascos como *Pendientes* al `Cuaderno de errores` sin bloquear el cierre.

**Blocked by:** 09: Modo foco de Práctica, Ficha de concepto y resiliencia a micro-cortes; 10: Cuaderno de errores: captura automática, 5 razones y repaso diferido

**Status:** resolved

- [ ] El banco global verificado (vía pipeline *offline* de 3 capas) cuenta con suficientes `Reactivos` propios para armar `Simulacros` completos de UNAM Área 4, UAM CAD, IPN Área 1 e INBAL Artes Visuales.
- [ ] El ensamblador de `Simulacro` respeta exactamente la configuración del `Examen de admisión` desde el catálogo (número de `Reactivos`, incisos, distribución por `Sección teórica`/`Materia` y duración oficial) y aplica la política de frescura: (1) nunca vistos → (2) variaciones equivalentes → (3) reutilización antigua solo como último recurso.
- [ ] Durante el `Simulacro` en modo foco, el `Aspirante` cuenta con reloj oficial, navegación libre entre reactivos, bandera "marcar para revisar", mapa visual de respuestas, pausa de emergencia registrada (queda constancia en el resumen), corte automático al llegar a 0 y persistencia local en navegador contra micro-cortes.
- [ ] Al finalizar, se muestra un resumen inmediato con desglose por `Materia` y resultado ponderado (incluyendo regla 70/30 con promedio de bachillerato en UAM cuando está capturado), sin obligar a revisar pregunta por pregunta para cerrar.
- [ ] Todos los fallos, blancos por reloj y *atascos de tiempo* pasan automáticamente como `Entradas de error` (*Pendientes*) al `Cuaderno de errores`, y los `Intentos` actualizan el `Dominio de tema`.
- [ ] Pruebas automatizadas verifican el ensamblaje con frescura, corte automático, ponderación 70/30 de UAM, persistencia ante micro-cortes y envío al `Cuaderno de errores`.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: f6f5e04 (+ review fixes b5c3772, 6dd2b1e).
