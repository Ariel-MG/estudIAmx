#!/usr/bin/env bash
set -euo pipefail

# Guardrail único del repositorio:
# 1) Verifica que no haya archivos .env* rastreados salvo .env.example.
# 2) API: ruff check + pytest.
# 3) Content pipeline: ruff check + pytest.
# 4) Web: tsc -b && vite build + vitest run.
# 5) Migraciones SQL: scripts/test_migrations.sh (opcional con --skip-migrations).
# Con --web-only ejecuta solo la revisión .env y Web (build + vitest) con Node 24.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKIP_MIGRATIONS=0
WEB_ONLY=0

for arg in "$@"; do
  case "$arg" in
    --skip-migrations) SKIP_MIGRATIONS=1 ;;
    --web-only) WEB_ONLY=1 ;;
    *)
      echo "Uso: $0 [--skip-migrations] [--web-only]" >&2
      exit 2
      ;;
  esac
done

echo "==> 1/5 Revisión de archivos .env rastreados en git"
tracked_envs="$(git -C "$ROOT_DIR" ls-files | grep -E '(^|/)\.env($|\.)' | grep -vE '(^|/)\.env\.example$' || true)"
if [[ -n "$tracked_envs" ]]; then
  echo "Error: hay archivos .env rastreados en git:" >&2
  echo "$tracked_envs" >&2
  exit 1
fi
echo "OK: sin archivos .env con secretos en git."

if [[ "$WEB_ONLY" -eq 0 ]]; then
  echo "==> 2/5 API (ruff + pytest)"
  API_DIR="$ROOT_DIR/apps/api"
  if [[ -x "$API_DIR/.venv/bin/ruff" && -x "$API_DIR/.venv/bin/pytest" ]]; then
    RUFF_BIN="$API_DIR/.venv/bin/ruff"
    PYTEST_BIN="$API_DIR/.venv/bin/pytest"
  else
    RUFF_BIN="ruff"
    PYTEST_BIN="pytest"
  fi
  (cd "$API_DIR" && "$RUFF_BIN" check src tests && "$PYTEST_BIN")

  echo "==> 3/5 Content pipeline (ruff + pytest)"
  CONTENT_DIR="$ROOT_DIR/packages/content-pipeline"
  if [[ -x "$CONTENT_DIR/.venv/bin/ruff" && -x "$CONTENT_DIR/.venv/bin/pytest" ]]; then
    CONTENT_RUFF_BIN="$CONTENT_DIR/.venv/bin/ruff"
    CONTENT_PYTEST_BIN="$CONTENT_DIR/.venv/bin/pytest"
  else
    CONTENT_RUFF_BIN="ruff"
    CONTENT_PYTEST_BIN="pytest"
  fi
  (cd "$CONTENT_DIR" && "$CONTENT_RUFF_BIN" check src tests && "$CONTENT_PYTEST_BIN")
else
  echo "==> 2/5 API omitido (--web-only)"
  echo "==> 3/5 Content pipeline omitido (--web-only)"
fi

echo "==> 4/5 Web (build + vitest)"
if [[ -d "$HOME/.local/opt/node24/bin" ]]; then
  export PATH="$HOME/.local/opt/node24/bin:$PATH"
fi
(cd "$ROOT_DIR/apps/web" && npm run build && npm test)

if [[ "$WEB_ONLY" -eq 0 && "$SKIP_MIGRATIONS" -eq 0 ]]; then
  echo "==> 5/5 Migraciones SQL (aditivas, RLS y search_path)"
  bash "$ROOT_DIR/scripts/test_migrations.sh"
else
  echo "==> 5/5 Migraciones SQL omitidas"
fi

echo "OK: todos los checks pasaron."
