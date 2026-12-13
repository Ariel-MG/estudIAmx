#!/usr/bin/env bash
set -euo pipefail

# Despliega la PWA (Worker estudiamx-web) apuntando /api al túnel rápido de silver-moose.
# Úsalo después de cada reinicio de cloudflared, porque la URL *.trycloudflare.com cambia.
#
#   scripts/deploy-web.sh                 # lee la URL del túnel en silver-moose por SSH
#   API_ORIGIN=https://... scripts/deploy-web.sh
#
# Requiere: cf (~/.local/bin/cf) con sesión iniciada y un Node con soporte de TypeScript
# (por defecto ~/.local/opt/node24).

SSH_HOST="${SSH_HOST:-silver-moose-1}"
REMOTE_DIR="${REMOTE_DIR:-Proyectos/personales/estudIAmx}"
NODE_DIR="${NODE_DIR:-$HOME/.local/opt/node24/bin}"
CF_BIN="${CF_BIN:-$HOME/.local/bin/cf}"

SUPABASE_URL_PUBLICA="https://wnoiwjbnsrmjrnaidmmi.supabase.co"
SUPABASE_LLAVE_PUBLICA="sb_publishable_k6EA9bDc9k7NtaxcPVFS-w_p-btBWhN"

if [[ -z "${API_ORIGIN:-}" ]]; then
  API_ORIGIN="$(
    ssh -o BatchMode=yes "$SSH_HOST" \
      "bash -lc 'cd ~/$REMOTE_DIR && docker compose -f docker-compose.pilot.yml -f docker-compose.quicktunnel.yml logs cloudflared 2>&1'" \
      | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' | tail -1
  )"
fi

if [[ -z "$API_ORIGIN" ]]; then
  echo "Error: no se encontró la URL del túnel. ¿Está corriendo cloudflared en $SSH_HOST?" >&2
  exit 1
fi

echo "API_ORIGIN=$API_ORIGIN"
curl -fsS -m 20 "$API_ORIGIN/health" >/dev/null \
  || echo "Aviso: el túnel aún no responde /health (puede tardar unos segundos en propagarse)." >&2

cd "$(dirname "$0")/../apps/web"
PATH="$NODE_DIR:$PATH" \
VITE_SUPABASE_URL="$SUPABASE_URL_PUBLICA" \
VITE_SUPABASE_ANON_KEY="$SUPABASE_LLAVE_PUBLICA" \
VITE_API_BASE_URL=/ \
API_ORIGIN="$API_ORIGIN" \
  "$CF_BIN" deploy --message "API via $API_ORIGIN"
