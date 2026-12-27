# Motor determinístico separado de MaIA en mini-hilos contextuales

Toda la lógica crítica de planeación y evaluación (`Dominio de tema`, distribución de `Fases`, generación y micro-ajuste del `Calendario semanal`, política anti-deuda, medición de *atasco de tiempo*, captura en `Cuaderno de errores` y detección de `Patrones de fallo`) se implementa como código 100% determinístico en el backend. `MaIA` se restringe a mini-hilos contextuales acotados (3–5 turnos) anclados a la vista actual —interpretación del cierre abierto de la `Entrevista inicial`, síntesis de `Patrones de fallo` y `Puntos de control`, dudas puntuales en un `Reactivo` o explicación del por qué y asociación tras un acierto en `Práctica`, dudas sobre un `Tema`/`Ficha de concepto`, explicación activa de un `Tema` en *Enseñar a MaIA*, consultas sobre `Material personal` y ayuda breve sobre la pantalla actual—, prohibiendo explícitamente un chat libre global o una burbuja flotante. Ninguno de estos mini-hilos muta el `Dominio de tema` ni el `Cuaderno de errores`.

## Considered Options

- **Asistente conversacional global tipo tutor/chatbot que además arma el calendario**: descartado porque genera inconsistencias en fechas y prioridades, introduce relleno motivacional contrario al tono del producto y vuelve difícil depurar por qué cambió el `Plan de estudio`.
- **Eliminar toda interacción conversacional y dejar solo textos pre-generados**: descartado porque no resuelve dudas puntuales sobre un paso de un `Reactivo`, una `Ficha de concepto` o el `Material personal` del `Aspirante`.

## Consequences

- El comportamiento del `Plan de estudio` y del `Cuaderno de errores` es predecible, auditable y testeable con pruebas unitarias determinísticas.
- Si el servicio LLM sufre una interrupción o se alcanza el tope de gasto, el `Aspirante` sigue pudiendo estudiar, practicar y hacer `Simulacros` sin bloqueo.
