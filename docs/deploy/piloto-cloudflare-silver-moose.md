# Runbook de despliegue del piloto

Cómo está desplegado el piloto de **estudIAmx** a costo $0/mes y cómo operarlo:

- **Web:** la PWA corre como **Cloudflare Worker** con assets estáticos (`estudiamx-web`).
- **API:** FastAPI en Docker en **`silver-moose`**, expuesta por un **túnel rápido de Cloudflare** (`*.trycloudflare.com`).
- **Datos y autenticación:** **Supabase** (PostgreSQL con RLS, Auth y Storage).
- **MaIA:** el modelo local corre en **Ollama** en `silver-moose`.

La arquitectura de fondo está en [ADR 0003](../adr/0003-arquitectura-piloto-pwa-fastapi-silver-moose-supabase.md).

> Ningún secreto va en este documento ni en git. Los valores secretos viven solo en el `.env` de `silver-moose` y en el panel de Supabase.

---

## 0. Estado actual (2026-12-13)

| Pieza | Dónde | Estado |
| --- | --- | --- |
| Web (Worker) | `https://estudiamx-web.tensoquimia-web.workers.dev` | Desplegada. Pendiente renombrar el subdominio de la cuenta a `amg-dev` (ver §6.1). |
| API | `silver-moose`, `127.0.0.1:8010`, contenedor `estudiamx-api-1` | Arriba, `/health` → `{"status":"ok","database":"ok"}` |
| Túnel | contenedor `estudiamx-cloudflared-1` (túnel rápido) | Arriba; la URL cambia en cada reinicio (ver §4) |
| Supabase | proyecto `estudIAmx`, ref `wnoiwjbnsrmjrnaidmmi`, `us-east-2` | Migraciones `0001`–`0016` aplicadas |
| Lista blanca | `public.pilot_whitelist` | Mafer y Ariel activos |
| MaIA local | Ollama `gemma4:latest` en `silver-moose` | Configurado; respaldo Gemini sin llave todavía |
| Git en `silver-moose` | `~/Proyectos/personales/estudIAmx` | Pendiente registrar la llave SSH en GitHub (ver §6.2) |

---

## 1. Arquitectura del tráfico

```
Navegador ──► Worker estudiamx-web (workers.dev)
               ├─ /, /plan, ...      → assets de la PWA (fallback SPA)
               └─ /api/*, /health    → API_ORIGIN (túnel rápido)
                                          └─► cloudflared (silver-moose, red del host)
                                                └─► uvicorn 127.0.0.1:8010 (contenedor api)
                                                      ├─► Supabase (DATABASE_URL, Storage)
                                                      └─► Ollama 127.0.0.1:11434 (MaIA)
```

- **Llamadas a la API:** la PWA llama a `/api` en **su mismo origen** (`VITE_API_BASE_URL=/`) y el Worker las reenvía a `API_ORIGIN`. Así no hay CORS.
- **Si cambia la URL del túnel:** basta volver a desplegar el Worker con el nuevo `API_ORIGIN`, sin reconstruir nada en `silver-moose`.
- **Red del host:** la API y `cloudflared` usan `network_mode: host`. Así la API llega a Ollama en `127.0.0.1` sin exponerlo fuera de la máquina.
- **Puerto 8010:** la API escucha solo en `127.0.0.1:8010`, porque el `8000` lo usa otro proyecto (dev-codi).

---

## 2. Supabase

- **Proyecto:** `estudIAmx`, en la organización "AMG's Org", región `us-east-2`.
- **URL:** `https://wnoiwjbnsrmjrnaidmmi.supabase.co`
- **Llave pública (publishable):** `sb_publishable_k6EA9bDc9k7NtaxcPVFS-w_p-btBWhN`. Es pública; va en la web.
- **Validación de tokens:** el backend los valida por **JWKS** a partir de `SUPABASE_URL`, así que no necesita `SUPABASE_JWT_SECRET`.
- **Rol del backend:** se conecta como `postgres`, que tiene `BYPASSRLS`. Por eso puede escribir en las tablas del motor aunque el RLS las deje de solo lectura para `authenticated`.

### 2.1 Migraciones (solo aditivas)

Están prohibidos los resets destructivos (`supabase db reset`, `DROP TABLE`, `DROP SCHEMA`, `TRUNCATE`, `ALTER TABLE ... DROP COLUMN`).

1. **Prueba local** de las migraciones contra Postgres en Docker:
   ```bash
   bash scripts/test_migrations.sh
   ```
2. **Aplicación en Supabase:** usa la URI del **Session pooler** (Panel → Connect). Al escribirla inline, la contraseña no queda en el historial del shell exportado:
   ```bash
   DATABASE_URL='postgresql://postgres.wnoiwjbnsrmjrnaidmmi:<PASSWORD>@aws-0-us-east-2.pooler.supabase.com:5432/postgres' scripts/migrate.sh
   ```

**Cómo trabaja `scripts/migrate.sh`:**
- Registra cada archivo en `public.schema_migrations` con su checksum SHA-256.
- Omite los ya aplicados.
- Falla si una migración ya aplicada cambió.
- Rechaza sentencias destructivas.

> La `0016` se aplicó desde el conector de Supabase y se registró a mano en `schema_migrations` con su checksum, así que `migrate.sh` la reconoce como aplicada.

### 2.2 Usuarios del piloto

Entrar requiere dos cosas: estar en la **lista blanca** y tener **usuario en Supabase Auth**.

1. **Lista blanca**, en el SQL editor de Supabase:
   ```sql
   insert into public.pilot_whitelist (email) values ('correo@ejemplo.com')
   on conflict (email) do update set active = true;
   ```
2. **Usuario:** en Authentication → Users → **Add user → Create new user**, con una contraseña temporal y marcando **Auto Confirm User**.
3. **Primer acceso:** la app pide crear una contraseña propia, de mínimo 8 caracteres. Al guardarla marca `user_metadata.password_definida = true` y no vuelve a pedirla. Cualquier usuario sin esa marca verá la pantalla "Crea tu contraseña".
4. **Registros públicos:** deben estar apagados (Authentication → Sign In / Providers → *Allow new users to sign up*).

Para quitar acceso a alguien: `update public.pilot_whitelist set active = false where email = '...';`.

---

## 3. API en `silver-moose`

### 3.1 Código

El repo vive en `~/Proyectos/personales/estudIAmx`. Usa SHA-256 como formato de objetos de git, igual que el repo principal.

Mientras `silver-moose` no tenga acceso a GitHub (§6.2), el código se lleva desde la máquina de desarrollo por Tailscale con el remoto `silver`:

```bash
git remote add silver silver-moose-1:Proyectos/personales/estudIAmx   # una sola vez
git push silver main
```

El repo remoto tiene `receive.denyCurrentBranch=updateInstead`, así que el push actualiza los archivos de allá.

### 3.2 Variables (`.env`, no se versiona, permisos 600)

| Variable | Valor / origen |
| --- | --- |
| `DATABASE_URL` | **Secreto.** URI del Session pooler de Supabase |
| `SUPABASE_URL` | `https://wnoiwjbnsrmjrnaidmmi.supabase.co` |
| `SUPABASE_JWT_AUD` | `authenticated` |
| `SUPABASE_SERVICE_ROLE_KEY` | **Secreto.** Panel → Project Settings → API Keys → **Legacy API keys → `service_role`** (`eyJ...`). No uses la nueva `sb_secret_...`: el backend la manda en `Authorization: Bearer` |
| `API_PORT` | `8010` |
| `CORS_ORIGINS` | URL del Worker (no se usa en el flujo normal, que es del mismo origen) |
| `MAIA_LOCAL_BASE_URL` | `http://127.0.0.1:11434/v1` (Ollama) |
| `MAIA_LOCAL_MODEL` | `gemma4:latest` |
| `MAIA_LOCAL_API_KEY` | `ollama` (Ollama la ignora) |
| `MAIA_LOCAL_REASONING_EFFORT` | `none`. gemma4 es un modelo que razona antes de responder; sin esto gasta el tope de tokens pensando y responde vacío |
| `MAIA_FALLBACK_API_KEY` | **Secreto, opcional.** Llave de Google Gemini para el respaldo |
| `MAIA_TOPE_MENSUAL_USD` | `5`. Tope de gasto del respaldo; las tarifas en `.env.example` son provisionales |

La lista completa de variables y sus valores por defecto está en [`.env.example`](../../.env.example).

### 3.3 Levantar, actualizar y revisar

Todos los comandos se corren en `silver-moose`, dentro del repo:

```bash
# Levantar o actualizar (reconstruye la imagen si cambió el código)
docker compose -f docker-compose.pilot.yml -f docker-compose.quicktunnel.yml up -d --build

# Estado y logs
docker compose -f docker-compose.pilot.yml -f docker-compose.quicktunnel.yml ps
docker compose -f docker-compose.pilot.yml -f docker-compose.quicktunnel.yml logs -f api

# Salud local
curl -fsS http://127.0.0.1:8010/health
```

`silver-moose` usa **fish** como shell. Para comandos con `&&`, `$VAR` o redirecciones, envuélvelos en `bash -lc '...'`.

`/health` responde `{"status":"ok","database":"ok"}`. Si la base no responde, devuelve 503 con `{"status":"degraded","database":"error"}`, sin exponer credenciales.

### 3.4 MaIA local (Ollama)

- **Dónde corre:** Ollama está instalado en el host y escucha en `127.0.0.1:11434`. Hoy tiene los modelos `gemma4:latest` (6.6 GB) y `qwen3:0.6b`. La GPU es una RTX A4000 de 16 GB.
- **Probar el endpoint compatible con OpenAI:**
  ```bash
  curl -s http://127.0.0.1:11434/v1/chat/completions -H 'Content-Type: application/json' \
    -d '{"model":"gemma4:latest","reasoning_effort":"none","messages":[{"role":"user","content":"Responde solo: hola"}],"max_tokens":40}'
  ```
- **Si MaIA no responde:** la app lo muestra como "no disponible" y el resto sigue funcionando.
- **Golden set en vivo:** cuando haya modelo y llaves, córrelo desde `apps/api`:
  ```bash
  MAIA_GOLDEN_LIVE=1 .venv/bin/python -m pytest tests/test_maia_golden.py
  ```

---

## 4. Túnel rápido (`trycloudflare.com`)

El override [`docker-compose.quicktunnel.yml`](../../docker-compose.quicktunnel.yml) reemplaza el túnel con nombre (`CLOUDFLARE_TUNNEL_TOKEN`) por `cloudflared tunnel --url http://127.0.0.1:8010`.

- **La URL cambia cada vez que se reinicia el contenedor `cloudflared`.** Eso pasa al reiniciar `silver-moose`, Docker, o al hacer `up` con cambios en ese servicio.
- **Sin Cloudflare Access:** la API queda protegida por la lista blanca y el JWT de Supabase. Es suficiente para el piloto; para algo más formal, ver §7.
- **Propagación:** el túnel tarda unos segundos en responder después de arrancar, y el Worker unos 15 segundos en tomar una versión nueva.

Para ver la URL actual (en `silver-moose`):

```bash
docker compose -f docker-compose.pilot.yml -f docker-compose.quicktunnel.yml logs cloudflared | grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' | tail -1
```

**Cuando cambie la URL**, vuelve a desplegar el Worker desde la máquina de desarrollo:

```bash
scripts/deploy-web.sh
```

El script lee la URL del túnel por SSH, prueba `/health` y despliega el Worker con ese `API_ORIGIN`. También acepta la URL a mano: `API_ORIGIN=https://... scripts/deploy-web.sh`.

---

## 5. Web en Cloudflare Workers

- **Configuración:** [`apps/web/cloudflare.config.ts`](../../apps/web/cloudflare.config.ts). Define:
  - el Worker `estudiamx-web`;
  - assets con fallback SPA;
  - `runWorkerFirst` para `/api/*` y `/health`;
  - `previewUrls: false` (serían públicas);
  - la variable `API_ORIGIN`.
- **Código del Worker:** [`apps/web/worker/index.ts`](../../apps/web/worker/index.ts). Reenvía `/api/*` y `/health` a `API_ORIGIN`, en streaming para el SSE de MaIA. Si `API_ORIGIN` está vacío, responde 503.
- **Herramientas:**
  - **CLI:** se despliega con la **CLI `cf`** de Cloudflare, instalada en `~/.local/bin/cf` (sesión con `cf auth login`).
  - **Node:** `cf` necesita un Node **con soporte de TypeScript**. El Node de Ubuntu (`/usr/bin/node`) viene compilado sin él, así que se usa el Node 24 LTS oficial instalado en `~/.local/opt/node24`; el script lo pone en el `PATH`.
  - **Vite:** el proyecto usa **Vite 7** con `@cloudflare/vite-plugin`. El plugin se desactiva en Vitest.
- **Archivos de Pages:**
  - `public/_redirects` ya no existe: Workers lo rechaza y el fallback SPA lo hace `notFoundHandling`.
  - `public/_headers` sigue aplicando: no-cache para `index.html`, `sw.js` y manifest, e inmutable para `/assets/*`.
- **Variables de build:** `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` (la publishable) y `VITE_API_BASE_URL=/`. Las pasa `scripts/deploy-web.sh`.

Despliegue manual equivalente (desde `apps/web`):

```bash
PATH=$HOME/.local/opt/node24/bin:$PATH \
VITE_SUPABASE_URL=https://wnoiwjbnsrmjrnaidmmi.supabase.co \
VITE_SUPABASE_ANON_KEY=sb_publishable_k6EA9bDc9k7NtaxcPVFS-w_p-btBWhN \
VITE_API_BASE_URL=/ API_ORIGIN=https://<túnel>.trycloudflare.com \
~/.local/bin/cf deploy
```

Antes de desplegar en serio, `cf deploy --dry-run` construye y valida sin subir nada.

---

## 6. Pendientes operativos

### 6.1 Quitar "tensoquimia" de la URL

`tensoquimia-web` es el **subdominio `workers.dev` de toda la cuenta** de Cloudflare, no de este proyecto. Lo comparten los tres Workers de la cuenta: `estudiamx-web`, `tensoquimia-web` y `sabor-a-tierra-web`. `cf` aún no tiene comando para cambiarlo, así que se hace en el panel:

1. Entra a **Workers & Pages** → columna derecha **Subdomain** → **Change**.
2. Escribe `amg-dev`.

Resultado:
- **estudIAmx:** `https://estudiamx-web.amg-dev.workers.dev`
- **Los otros dos Workers:** cambian igual de URL. Sus URLs viejas dejan de funcionar.

No hace falta volver a desplegar: el Worker es el mismo y la web no depende de su propia URL. Después del cambio, actualiza §0 y, si se usa, la Site URL de Supabase Auth.

### 6.2 Conectar `silver-moose` con GitHub

El repo de `silver-moose` tiene `origin` = `git@github.com:Ariel-MG/estudIAmx.git`, pero:

- **La llave SSH no está en GitHub.** `~/.ssh/id_ed25519` de `silver-moose` no está registrada, y GitHub responde `Permission denied (publickey)`.
- **`main` no sigue a `origin/main`.** El repo se creó con push, no con clone.

**Pasos:**

1. En GitHub → **Ariel-MG/estudIAmx → Settings → Deploy keys → Add deploy key**:
   - Título: `silver-moose`. Deja **sin** "Allow write access".
   - Llave pública:
     ```
     ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINw0DpNztsMb6kkyG7rszarQyq3scWSIKSxsdRPja49q amg@silver-moose
     ```
2. En `silver-moose`:
   ```bash
   bash -lc 'cd ~/Proyectos/personales/estudIAmx && git fetch origin && git branch -u origin/main main && git status -sb'
   ```
3. Desde ahí, para actualizar: `git pull`, y luego `docker compose ... up -d --build` (§3.3). El remoto `silver` de la máquina de desarrollo deja de ser necesario.

### 6.3 Otros

- **Revisión visual:** falta revisar la app en escritorio, Galaxy Tab S9+ y celular, en modo claro y oscuro. Hay una lista en el ticket 11.
- **Respaldo Gemini:** poner `MAIA_FALLBACK_API_KEY`, confirmar `MAIA_FALLBACK_MODEL` y ajustar las tarifas y el tope.
- **Golden set y tono:** correr el golden set de MaIA en vivo y calibrar el tono con Mafer.
- **Retención de datos:** decidir cuánto tiempo se guardan las conversaciones de `maia_hilos` que no son de Material personal.
- **Request body:** si algún día se pone Cloudflare Access o un proxy delante, permitir peticiones de 20 MB en `/api/v1/material-personal`.

---

## 7. Paso futuro: dominio propio, túnel con nombre y Access

Para URLs fijas y una capa extra de acceso:

1. **Dominio:** registra o mueve un dominio a Cloudflare.
2. **Túnel con nombre:** en **Zero Trust → Networks → Tunnels**, crea un túnel. Pon su token en `CLOUDFLARE_TUNNEL_TOKEN` y levanta `docker-compose.pilot.yml` **sin** el override de túnel rápido. Usa como referencia de SSE [`infra/cloudflare/cloudflared-config.example.yml`](../../infra/cloudflare/cloudflared-config.example.yml): `disableChunkedEncoding: false`, keepalive de 120 s y límite de 100 s en el edge.
   - El `docker-compose.pilot.yml` base no usa la red del host. Para llegar a Ollama desde el contenedor, Ollama tendría que escuchar en una interfaz accesible para Docker (por ejemplo `OLLAMA_HOST=0.0.0.0` con firewall), o conservar `network_mode: host`.
3. **Access:** crea una aplicación **Self-hosted** en **Zero Trust → Access → Applications** para el hostname de la API, con una política para los correos del piloto.
4. **Worker:** asígnale un Custom Domain y apunta `API_ORIGIN` al hostname fijo de la API.
