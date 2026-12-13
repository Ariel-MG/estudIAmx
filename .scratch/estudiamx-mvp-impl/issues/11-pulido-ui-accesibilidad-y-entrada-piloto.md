# 11: Pulido UI (Cuenta), accesibilidad y validación de entrada al piloto en Tab S9+ y móvil

**What to build:** La puesta a punto integral de la interfaz y ergonomía antes de abrir el piloto temprano a Mafer (cierre del Hito 2): pasada sistemática de pulido visual con `/impeccable` alineada a `DESIGN.md` (confirmando la ausencia total de bordes de acento izquierdos en tarjetas, jerarquía tipográfica y densidad adecuada), auditoría de accesibilidad (contraste en modo claro y oscuro, navegación completa por teclado, foco visible y compatibilidad con lectores de pantalla) y verificación de todos los flujos del Hito 0 al Hito 2 en escritorio, Galaxy Tab S9+ (12.4" 16:10) y móvil en huecos cortos (~25 min).

**Blocked by:** 02: Despliegue piloto en Cloudflare Pages y silver-moose (Tunnel + Access); 08: Diagnóstico fraccionado, reporte honesto y Puntos de control; 10: Cuaderno de errores: captura automática, 5 razones y repaso diferido

**Status:** resolved

- [ ] Pasada de pulido UI completada sobre todas las pantallas implementadas (`Entrevista inicial`, `Plan de estudio`, `Calendario semanal`, `Diagnóstico`, `Práctica`, `Ficha de concepto`, `Cuaderno de errores`): cero bordes de acento o sombreados izquierdos en tarjetas, tipografías `Newsreader`/`Inter`/`Noto Serif Medium` servidas correctamente y consistencia con `DESIGN.md`.
- [ ] Auditoría de accesibilidad aprobada en modo claro y modo oscuro: contraste AA/AAA verificado, navegación por teclado sin trampas de foco, indicadores de foco visibles y etiquetas semánticas/ARIA correctas para lectores de pantalla.
- [ ] Diseño responsivo verificado en viewport de desktop, Galaxy Tab S9+ horizontal (12.4" 16:10) y celular (sin desbordes horizontales, objetivos táctiles cómodos y modo foco limpio).
- [ ] Flujo completo de entrada al piloto probado de extremo a extremo sobre el despliegue real (Cloudflare Pages + `silver-moose` + Supabase), listo para validación en dispositivo físico con Mafer.

## Comments

**Agente (pulido UI/a11y, automatizado):** hecho en código y vitest (`apps/web/src/a11y-design.test.ts`, `App.test.tsx`):
- Contraste AA de todos los pares de tokens en claro y oscuro (texto >= 4.5:1, bordes/foco >= 3:1); sin bordes/sombras laterales de acento; fuentes Newsreader/Inter/Noto Serif cargadas; sin outline eliminado; zoom permitido; reduced-motion.
- Auditoría semántica por pantalla (Plan, Calendario, Catálogo, Entrevista, Diagnóstico, Práctica, Ficha, Cuaderno, Simulacro, Patrones): nombres accesibles, ids únicos, un solo h1, aria-current, enlace de salto, flechas en incisos.
- Cambios: `document.title` por vista; foco al contenido principal tras elegir fila en vista compacta; rail con scroll y sin `min-height: 600px` (landscape corto); reflujo a 320 px; padding en Foco móvil; `forced-colors`.
- NO verificado visualmente (no hay navegador en el entorno del agente): revisar a mano los tres viewports.

**Checklist para la persona (despliegue real + dispositivo físico):**
- [ ] Abrir la URL de Cloudflare Pages en la Tab S9+ (landscape ~1280x800); login con Access/Supabase de Mafer; confirmar tunnel `silver-moose` responde (`/api/v1/me` 200) y whitelist rechaza un correo ajeno.
- [ ] Recorrer: Entrevista inicial -> Plan -> Calendario -> Diagnóstico -> Práctica (Foco, Escape) -> Ficha -> Cuaderno de errores -> Simulacro -> Patrones. Sin desbordes horizontales ni cortes de KaTeX/SVG.
- [ ] Repetir en móvil (portrait y landscape) y con zoom del navegador al 200 %; barra superior sin scroll horizontal a 320-360 px; objetivos táctiles cómodos.
- [ ] Alternar tema claro/oscuro en dispositivo; revisar foco visible con teclado (Tab) y TalkBack en una sesión corta.
- [ ] Verificar que la marca de 16 px (favicon/rail) es reconocible en la tablet y que las fuentes se sirven (sin FOUT largo) offline tras instalar la PWA.
- [ ] Sesión real de ~25 min con Mafer: iniciar, retomar bloque, revisar una Entrada de error, salir de Foco.

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: 743e272 (+ review fixes 9947afb). Real-deploy and physical-device validation is left to the human: see checklist above.
