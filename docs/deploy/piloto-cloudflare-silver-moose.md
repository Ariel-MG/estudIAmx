# Runbook de despliegue piloto: Cloudflare Pages + silver-moose (Tunnel + Access)

Este documento describe el procedimiento operativo para desplegar y mantener el piloto de **estudIAmx** a costo **$0/mes** con la PWA en **Cloudflare Pages**, la API FastAPI en **`silver-moose`** detrás de **Cloudflare Tunnel + Cloudflare Access**, y **Supabase** como base de datos y autenticación.

---

## 1. Despliegue de la PWA en Cloudflare Pages

1. Conecta el repositorio en **Cloudflare Dashboard → Workers & Pages → Create → Pages**.
2. Configura los parámetros de compilación para `apps/web`:
   - **Root directory:** `apps/web`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
3. Define las variables de entorno en **Settings → Environment variables** (Production y Preview):
   - `VITE_SUPABASE_URL`: URL pública del proyecto Supabase.
   - `VITE_SUPABASE_ANON_KEY`: llave pública `anon` de Supabase.
   - `VITE_API_BASE_URL`: URL pública del túnel en `silver-moose` (ej. `https://api-piloto.tudominio.com`).
4. Verifica que `apps/web/public/_headers` y `apps/web/public/_redirects` estén presentes en el build:
   - `_redirects`: `/* /index.html 200` para soportar navegación SPA.
   - `_headers`: `Cache-Control: no-cache` para `index.html` y `sw.js`, y caché inmutable para assets con hash.
5. Comprueba tras el despliegue que la PWA es instalable (DevTools → Application → Manifest y Service Worker activos sin errores).

---

## 2. Cloudflare Tunnel y Cloudflare Access en `silver-moose`

### 2.1 Creación del túnel y token
1. En **Cloudflare Zero Trust → Networks → Tunnels**, crea un túnel llamado `silver-moose-estudiamx`.
2. Copia el token generado (`CLOUDFLARE_TUNNEL_TOKEN`).
3. Agrega un **Public Hostname** apuntando a `http://api:8000` (nombre del servicio Docker en `docker-compose.pilot.yml`).
4. Toma como referencia [infra/cloudflare/cloudflared-config.example.yml](../../infra/cloudflare/cloudflared-config.example.yml) para los parámetros de origen compatibles con **streaming SSE**:
   - `disableChunkedEncoding: false` (evita buffering en respuestas SSE).
   - `keepAliveTimeout: 120s` y `tcpKeepAlive: 30s` (sin cierres prematuros `<100s`).
   - En endpoints SSE de FastAPI, emite comentarios `: keepalive\n\n` cada ~20s para no alcanzar el límite de lectura inactiva de 100s del proxy edge de Cloudflare.

### 2.2 Protección con Cloudflare Access
1. En **Zero Trust → Access → Applications**, crea una aplicación **Self-hosted** para el hostname público de la API.
2. Configura la política de acceso (ej. correos de prueba del piloto o Service Token si aplica).
3. Asegúrate de permitir solicitudes `OPTIONS` (preflight CORS) hacia la API o de alinear el dominio de la PWA con la sesión de Access para que el navegador envíe `CF-Access-Jwt-Assertion` junto con `Authorization`.

### 2.3 Arranque en `silver-moose`
En `silver-moose`, configura el archivo `.env` (sin subirlo a git) con las variables de producción del piloto (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_JWT_SECRET`, `SUPABASE_JWT_AUD`, `CORS_ORIGINS`, `CLOUDFLARE_TUNNEL_TOKEN`) y levanta el stack:

```bash
docker compose -f docker-compose.pilot.yml up -d --build
```

El contenedor `api` solo publica el puerto en `127.0.0.1:8000` dentro de `silver-moose`; todo el tráfico externo entra exclusivamente por `cloudflared` sobre la red interna `pilot_net`.

---

## 3. CORS y validación JWT de Supabase de extremo a extremo

1. En `silver-moose`, define `CORS_ORIGINS` con la URL exacta de Cloudflare Pages (sin barra final), por ejemplo:
   ```env
   CORS_ORIGINS=https://estudiamx.pages.dev
   ```
2. El backend FastAPI debe permitir los encabezados `Authorization`, `Content-Type` y `CF-Access-Jwt-Assertion`.
3. Flujo de autenticación de un `Aspirante`:
   - El `Aspirante` inicia sesión en la PWA contra Supabase Auth.
   - La PWA envía el JWT en `Authorization: Bearer <token>` hacia `VITE_API_BASE_URL`.
   - FastAPI valida la firma JWT (`SUPABASE_JWT_SECRET`, `SUPABASE_JWT_AUD=authenticated`) y verifica que el correo esté activo en `public.pilot_whitelist`.

---

## 4. Verificación del endpoint `/health`

Comprueba localmente en `silver-moose` y a través del túnel público:

```bash
# Local en silver-moose
curl -fsS http://127.0.0.1:8000/health

# Vía Cloudflare Tunnel
curl -fsS https://api-piloto.tudominio.com/health
```

Respuesta esperada cuando `DATABASE_URL` está configurada y la conexión con PostgreSQL/Supabase es exitosa:

```json
{"status":"ok","database":"ok"}
```

Si la base de datos no responde, `/health` devuelve HTTP `503` con `{"status":"degraded","database":"error"}` sin exponer credenciales, DSN ni trazas internas.

---

## 5. Migraciones aditivas seguras durante el piloto

Durante el piloto **está prohibido** ejecutar resets destructivos (`supabase db reset`, `DROP TABLE`, `DROP SCHEMA`, `TRUNCATE`, `ALTER TABLE ... DROP COLUMN`).

### 5.1 Prueba previa en local con Docker
Antes de aplicar cualquier migración nueva en producción, ejecuta la suite automatizada contra `postgres:16-alpine`:

```bash
bash scripts/test_migrations.sh
```

Este script verifica que las migraciones se aplican en orden, preservan registros existentes en `pilot_whitelist` y `aspirantes`, son 100% idempotentes y rechazan sentencias destructivas.

### 5.2 Aplicación en producción (Supabase)
Con `DATABASE_URL` apuntando a la base de datos del piloto:

```bash
export DATABASE_URL="postgresql://..."
bash scripts/migrate.sh
```

`scripts/migrate.sh` crea (si no existe) la tabla `public.schema_migrations`, valida que ninguna migración contenga operaciones destructivas, verifica el checksum SHA-256 de las ya aplicadas y ejecuta únicamente los archivos `.sql` nuevos en orden lexicográfico.
