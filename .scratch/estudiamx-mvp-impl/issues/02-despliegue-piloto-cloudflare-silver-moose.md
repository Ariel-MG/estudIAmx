# 02: Despliegue piloto en Cloudflare Pages y silver-moose (Tunnel + Access)

**What to build:** El entorno real del piloto operando a costo \$0/mes: la PWA desplegada en Cloudflare Pages comunicándose de forma segura con el contenedor Docker de FastAPI en `silver-moose` a través de Cloudflare Tunnel y Cloudflare Access, con validación JWT de Supabase de extremo a extremo y flujo de migraciones aditivas para no perder nunca datos durante el piloto.

**Blocked by:** 01: Base del monorepo, Auth con lista blanca y shell de Cuenta

**Status:** resolved

- [ ] La PWA se despliega en Cloudflare Pages y es instalable como aplicación web (manifest y service worker activos).
- [ ] El contenedor Docker de FastAPI en `silver-moose` responde vía Cloudflare Tunnel detrás de Cloudflare Access y acepta solicitudes autenticadas desde el dominio de Cloudflare Pages (CORS y encabezados correctamente configurados).
- [ ] Un `Aspirante` autorizado puede iniciar sesión desde la URL pública del piloto y recibir respuesta autenticada del backend.
- [ ] Existe un flujo documentado y probado de migraciones aditivas de base de datos que permite desplegar cambios sin reiniciar ni borrar datos existentes.
- [ ] El endpoint de salud del backend verifica conectividad con Supabase sin exponer secretos ni información sensible.

## Comments

- 2026-12-13: Resolved on integration branch `feat/mvp-impl`. Commits: 9e1751d.
- 2026-12-13: Piloto desplegado. Cambió respecto al plan original:
  - La PWA corre como Cloudflare Worker con assets (`apps/web/cloudflare.config.ts`, CLI `cf`), no como Cloudflare Pages.
  - El Worker reenvía `/api` y `/health` a la API en su mismo origen, así que no hay CORS.
  - La API usa un túnel rápido `trycloudflare.com` sin Access (`docker-compose.quicktunnel.yml`), mientras no haya dominio propio.
  - Supabase: proyecto `wnoiwjbnsrmjrnaidmmi`, con las migraciones 0001–0016 aplicadas.
  - Runbook y pendientes (subdominio `amg-dev`, deploy key de GitHub para silver-moose, dominio + Access): `docs/deploy/piloto-cloudflare-silver-moose.md`.
