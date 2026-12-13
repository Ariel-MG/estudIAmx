# estudIAmx · Cuenta · Design System 1.0

Ruta 02 — Cuenta, seleccionada como identidad principal. No incluye variantes de otras rutas.

- `preview.html`: manual visual y maqueta navegable. Abrir directamente en navegador, sin servidor ni conexión. Alternar tema con el botón del encabezado; usar rail para navegar, incisos y mapa, marcar para revisar, pedir una explicación contextual y entrar a Foco. Los datos de desempeño son ejemplos.
- `DESIGN.md`: especificación normativa para colocar en la raíz del repositorio. Incluye reglas de identidad, voz, vocabulario, layout, accesibilidad, contratos y límites de producto.
- `design-tokens.json` / `design-tokens.css`: valores y alias de diseño con pares de contraste calculados.
- `components.css`: CSS de referencia de la maqueta, no paquete de componentes de producción; importar después de `design-tokens.css`.
- `logos/claro/` y `logos/oscuro/`: firmas, wordmarks, marcas cuadradas y ópticas de 16 px (16 SVG). Textos convertidos a contornos, sin archivos de fuente.
- `icons/`: 23 íconos funcionales SVG de trazo uniforme, independientes de la marca.
- `QA.md`: verificaciones realizadas y limitaciones.

Uso en repositorio: copiar `DESIGN.md` a la raíz; colocar tokens y SVG en el directorio de diseño/recursos del stack elegido. Pedir que las nuevas pantallas consuman tokens y respeten los contratos. No implementar el HTML como aplicación de producción sin adaptar accesibilidad y estado a la arquitectura real.

La tipografía de UI objetivo es Newsreader + Inter. La maqueta funciona sin conexión mediante fallbacks locales; no se incluyen fuentes. Los SVG de marca conservan exactamente los contornos tipográficos de Cuenta. Identidad visual definida; queda por validar con Mafer, tablet física, disponibilidad marcaria y auditoría de accesibilidad integral.
