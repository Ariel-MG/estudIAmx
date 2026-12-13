# 01: Base del monorepo, Auth con lista blanca y shell de Cuenta

**What to build:** La base ejecutable de `estudIAmx` de punta a punta: una PWA responsiva construida con el sistema visual **Cuenta** (tipografías `Newsreader`, `Inter` y `Noto Serif Medium`, paleta claro/oscuro, layout maestro-detalle sin bordes de acento izquierdos en tarjetas), conectada a un backend FastAPI en Docker y a Supabase con aislamiento por `Aspirante` (RLS). Un `Aspirante` cuyo correo esté en la lista blanca del piloto puede iniciar sesión, mantener su sesión activa y entrar al shell autenticado de la aplicación; cualquier correo fuera de la lista blanca es rechazado de forma clara.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [ ] La PWA carga en desktop, tablet horizontal (Galaxy Tab S9+) y móvil con las tipografías definitivas (`Newsreader`, `Inter`, `Noto Serif Medium`), soporte claro/oscuro y sin bordes de acento ni sombreados en el lado izquierdo de las tarjetas.
- [ ] Un correo presente en la lista blanca de Supabase Auth puede iniciar y cerrar sesión y acceder al shell maestro-detalle de `Cuenta`.
- [ ] Un correo fuera de la lista blanca no puede acceder a la aplicación ni a los endpoints protegidos.
- [ ] FastAPI valida el JWT de Supabase en todas las rutas protegidas y rechaza solicitudes sin token válido.
- [ ] Las tablas iniciales por `Aspirante` en PostgreSQL tienen políticas RLS activas verificadas con pruebas automatizadas (un `Aspirante` no puede leer ni modificar datos de otro).
- [ ] El backend corre en Docker de forma reproducible con pruebas unitarias/integración básicas pasando.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: bd4a75d.
