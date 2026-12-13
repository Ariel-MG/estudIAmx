#!/usr/bin/env bash
set -euo pipefail

# Corredor idempotente de migraciones SQL aditivas para estudIAmx.
# Registra cada archivo aplicado en public.schema_migrations y rechaza
# sentencias destructivas o cambios en migraciones ya aplicadas.

MIGRATIONS_DIR="${MIGRATIONS_DIR:-supabase/migrations}"

usage() {
  cat <<'EOF'
Uso: scripts/migrate.sh [--dir <ruta_migraciones>]

Variables de entorno:
  DATABASE_URL     URL de conexión PostgreSQL/Supabase (requerida)
  MIGRATIONS_DIR   Directorio de migraciones SQL (por defecto: supabase/migrations)
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir)
      MIGRATIONS_DIR="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: argumento desconocido '$1'" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "Error: DATABASE_URL no está definida." >&2
  exit 1
fi

if [[ ! -d "$MIGRATIONS_DIR" ]]; then
  echo "Error: el directorio de migraciones '$MIGRATIONS_DIR' no existe." >&2
  exit 1
fi

if ! command -v psql >/dev/null 2>&1; then
  echo "Error: 'psql' no está instalado en el sistema." >&2
  exit 1
fi

sha256_file() {
  local file="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$file" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$file" | awk '{print $1}'
  else
    echo "Error: se requiere sha256sum o shasum." >&2
    exit 1
  fi
}

check_additive_only() {
  local file="$1"
  # Elimina comentarios de línea (-- ...) antes de buscar patrones destructivos.
  local stripped
  stripped="$(sed -E 's/--.*$//' "$file")"

  # Prohibido en migraciones aditivas del piloto:
  # - DROP TABLE / DROP SCHEMA / DROP DATABASE
  # - TRUNCATE
  # - supabase db reset
  # - ALTER TABLE ... DROP COLUMN
  if echo "$stripped" | grep -qiE '\b(DROP[[:space:]]+(TABLE|SCHEMA|DATABASE)|TRUNCATE([[:space:]]+TABLE)?|supabase[[:space:]]+db[[:space:]]+reset)\b'; then
    echo "Error: migración destructiva detectada en '$file' (DROP TABLE/SCHEMA/DATABASE, TRUNCATE o reset). Abortando." >&2
    return 1
  fi

  if echo "$stripped" | grep -qiE '\bALTER[[:space:]]+TABLE[[:space:]]+[^;]+\bDROP[[:space:]]+COLUMN\b'; then
    echo "Error: migración destructiva detectada en '$file' (ALTER TABLE ... DROP COLUMN). Abortando." >&2
    return 1
  fi

  return 0
}

psql_exec() {
  psql "$DATABASE_URL" -X -v ON_ERROR_STOP=1 -q "$@"
}

# Crea la tabla de control de migraciones si no existe.
psql_exec <<'SQL'
CREATE TABLE IF NOT EXISTS public.schema_migrations (
    filename text PRIMARY KEY,
    checksum text NOT NULL,
    applied_at timestamptz NOT NULL DEFAULT now()
);
SQL

shopt -s nullglob
migration_files=("$MIGRATIONS_DIR"/*.sql)
shopt -u nullglob

if [[ ${#migration_files[@]} -eq 0 ]]; then
  echo "No se encontraron archivos .sql en '$MIGRATIONS_DIR'."
  exit 0
fi

# Orden lexicográfico determinista.
IFS=$'\n' migration_files=($(printf '%s\n' "${migration_files[@]}" | sort))
unset IFS

applied_count=0
skipped_count=0

for file in "${migration_files[@]}"; do
  filename="$(basename "$file")"
  checksum="$(sha256_file "$file")"

  check_additive_only "$file"

  existing_checksum="$(
    psql "$DATABASE_URL" -X -t -A -v ON_ERROR_STOP=1 \
      -c "SELECT checksum FROM public.schema_migrations WHERE filename = '${filename//\'/\'\'}';"
  )"

  if [[ -n "$existing_checksum" ]]; then
    if [[ "$existing_checksum" != "$checksum" ]]; then
      echo "Error: la migración ya aplicada '$filename' fue modificada (checksum distinto). Las migraciones aplicadas son inmutables." >&2
      exit 1
    fi
    echo "[omitida] $filename (ya aplicada)"
    skipped_count=$((skipped_count + 1))
    continue
  fi

  echo "[aplicando] $filename ..."
  psql_exec -f "$file"

  psql_exec -c "INSERT INTO public.schema_migrations (filename, checksum) VALUES ('${filename//\'/\'\'}', '${checksum}');"
  echo "[aplicada] $filename"
  applied_count=$((applied_count + 1))
done

echo "Resumen de migraciones: aplicadas=${applied_count}, omitidas=${skipped_count}."
