# 11: Pulido UI (Cuenta), accesibilidad y validación de entrada al piloto en Tab S9+ y móvil

**What to build:** La puesta a punto integral de la interfaz y ergonomía antes de abrir el piloto temprano a Mafer (cierre del Hito 2): pasada sistemática de pulido visual con `/impeccable` alineada a `DESIGN.md` (confirmando la ausencia total de bordes de acento izquierdos en tarjetas, jerarquía tipográfica y densidad adecuada), auditoría de accesibilidad (contraste en modo claro y oscuro, navegación completa por teclado, foco visible y compatibilidad con lectores de pantalla) y verificación de todos los flujos del Hito 0 al Hito 2 en escritorio, Galaxy Tab S9+ (12.4" 16:10) y móvil en huecos cortos (~25 min).

**Blocked by:** 02: Despliegue piloto en Cloudflare Pages y silver-moose (Tunnel + Access); 08: Diagnóstico fraccionado, reporte honesto y Puntos de control; 10: Cuaderno de errores: captura automática, 5 razones y repaso diferido

**Status:** ready-for-agent

- [ ] Pasada de pulido UI completada sobre todas las pantallas implementadas (`Entrevista inicial`, `Plan de estudio`, `Calendario semanal`, `Diagnóstico`, `Práctica`, `Ficha de concepto`, `Cuaderno de errores`): cero bordes de acento o sombreados izquierdos en tarjetas, tipografías `Newsreader`/`Inter`/`Noto Serif Medium` servidas correctamente y consistencia con `DESIGN.md`.
- [ ] Auditoría de accesibilidad aprobada en modo claro y modo oscuro: contraste AA/AAA verificado, navegación por teclado sin trampas de foco, indicadores de foco visibles y etiquetas semánticas/ARIA correctas para lectores de pantalla.
- [ ] Diseño responsivo verificado en viewport de desktop, Galaxy Tab S9+ horizontal (12.4" 16:10) y celular (sin desbordes horizontales, objetivos táctiles cómodos y modo foco limpio).
- [ ] Flujo completo de entrada al piloto probado de extremo a extremo sobre el despliegue real (Cloudflare Pages + `silver-moose` + Supabase), listo para validación en dispositivo físico con Mafer.
