#!/usr/bin/env bash
set -euo pipefail

# Compara únicamente los nombres de variables entre .env.example y .env
# sin leer ni imprimir jamás ningún valor secreto.
#
# Uso:
#   scripts/check-env.sh                      # compara .env.example vs .env
#   scripts/check-env.sh .env.example /ruta/.env

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXAMPLE_FILE="${1:-$ROOT_DIR/.env.example}"
ENV_FILE="${2:-$ROOT_DIR/.env}"

if [[ ! -f "$EXAMPLE_FILE" ]]; then
  echo "Error: no existe $EXAMPLE_FILE" >&2
  exit 1
fi

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Error: no existe $ENV_FILE" >&2
  exit 1
fi

extract_keys() {
  grep -E '^[A-Za-z_][A-Za-z0-9_]*=' "$1" | cut -d= -f1 | sort -u
}

example_keys="$(extract_keys "$EXAMPLE_FILE")"
env_keys="$(extract_keys "$ENV_FILE")"

missing="$(comm -23 <(printf '%s\n' "$example_keys") <(printf '%s\n' "$env_keys"))"
extra="$(comm -13 <(printf '%s\n' "$example_keys") <(printf '%s\n' "$env_keys"))"

status=0

if [[ -n "$missing" ]]; then
  echo "Variables en $(basename "$EXAMPLE_FILE") ausentes en $(basename "$ENV_FILE"):"
  printf '  - %s\n' $missing
  status=1
fi

if [[ -n "$extra" ]]; then
  echo "Variables en $(basename "$ENV_FILE") no declaradas en $(basename "$EXAMPLE_FILE") (posibles obsoletas):"
  printf '  - %s\n' $extra
  status=1
fi

if [[ "$status" -eq 0 ]]; then
  echo "OK: $(basename "$ENV_FILE") coincide en nombres de variables con $(basename "$EXAMPLE_FILE")."
fi

exit "$status"
