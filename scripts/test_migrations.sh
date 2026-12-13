#!/usr/bin/env bash
set -euo pipefail

# Prueba automatizada de migraciones aditivas con postgres:16-alpine en Docker:
# 1) Aplica supabase/migrations/0001_initial_aspirantes_whitelist_rls.sql
# 2) Inserta registros reales en pilot_whitelist y aspirantes
# 3) Aplica una segunda migración aditiva de prueba
# 4) Verifica que la fila existente de aspirantes sigue intacta, que la
#    re-ejecución de scripts/migrate.sh es 100% idempotente y que los resets
#    destructivos son rechazados.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MIGRATE_SH="$ROOT_DIR/scripts/migrate.sh"
BASE_MIGRATION="$ROOT_DIR/supabase/migrations/0001_initial_aspirantes_whitelist_rls.sql"

if [[ ! -f "$BASE_MIGRATION" ]]; then
  echo "Error: no existe $BASE_MIGRATION" >&2
  exit 1
fi

CONTAINER_NAME="estudiamx-migrate-test-$$"
TMP_DIR="$(mktemp -d)"
PG_PORT="${TEST_PG_PORT:-55432}"
PG_USER="postgres"
PG_PASS="postgres"
PG_DB="estudiamx_test"

cleanup() {
  docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

echo "1) Iniciando contenedor postgres:16-alpine ($CONTAINER_NAME) en puerto $PG_PORT..."
docker run -d --rm \
  --name "$CONTAINER_NAME" \
  -e "POSTGRES_USER=$PG_USER" \
  -e "POSTGRES_PASSWORD=$PG_PASS" \
  -e "POSTGRES_DB=$PG_DB" \
  -p "127.0.0.1:${PG_PORT}:5432" \
  postgres:16-alpine >/dev/null

for _ in $(seq 1 30); do
  if docker exec "$CONTAINER_NAME" pg_isready -U "$PG_USER" -d "$PG_DB" >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

if ! docker exec "$CONTAINER_NAME" pg_isready -U "$PG_USER" -d "$PG_DB" >/dev/null 2>&1; then
  echo "Error: PostgreSQL no respondió a tiempo." >&2
  exit 1
fi

export DATABASE_URL="postgresql://${PG_USER}:${PG_PASS}@127.0.0.1:${PG_PORT}/${PG_DB}"

# Stub mínimo de roles y esquema auth de Supabase para validar políticas RLS en postgres:16-alpine.
psql "$DATABASE_URL" -X -v ON_ERROR_STOP=1 -q <<'SQL'
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        CREATE ROLE anon NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        CREATE ROLE authenticated NOLOGIN;
    END IF;
END $$;

CREATE SCHEMA IF NOT EXISTS auth;
CREATE OR REPLACE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid; $$;
CREATE OR REPLACE FUNCTION auth.jwt() RETURNS jsonb LANGUAGE sql STABLE AS $$ SELECT '{}'::jsonb; $$;
SQL

mkdir -p "$TMP_DIR/migrations"
cp "$BASE_MIGRATION" "$TMP_DIR/migrations/0001_initial_aspirantes_whitelist_rls.sql"

echo "2) Aplicando migración inicial 0001 vía scripts/migrate.sh..."
bash "$MIGRATE_SH" --dir "$TMP_DIR/migrations"

echo "3) Insertando registros reales en pilot_whitelist y aspirantes..."
psql "$DATABASE_URL" -X -v ON_ERROR_STOP=1 -q <<'SQL'
INSERT INTO public.pilot_whitelist (email, active)
VALUES ('aspirante.piloto@estudiamx.test', true);

INSERT INTO public.aspirantes (id, email, nombre, tema_preferido)
VALUES (
    '11111111-1111-1111-1111-111111111111',
    'aspirante.piloto@estudiamx.test',
    'Ana Piloto',
    'oscuro'
);
SQL

echo "4) Agregando segunda migración aditiva de prueba y ejecutando scripts/migrate.sh..."
cat > "$TMP_DIR/migrations/0002_test_additive_cohorte.sql" <<'SQL'
ALTER TABLE public.aspirantes
    ADD COLUMN IF NOT EXISTS piloto_cohorte text NOT NULL DEFAULT 'piloto-1';
SQL

bash "$MIGRATE_SH" --dir "$TMP_DIR/migrations"

echo "5) Verificando que la fila existente de aspirantes sigue intacta..."
row_check="$(
  psql "$DATABASE_URL" -X -t -A -v ON_ERROR_STOP=1 \
    -c "SELECT id || '|' || email::text || '|' || nombre || '|' || tema_preferido || '|' || piloto_cohorte FROM public.aspirantes WHERE id = '11111111-1111-1111-1111-111111111111';"
)"

expected_row="11111111-1111-1111-1111-111111111111|aspirante.piloto@estudiamx.test|Ana Piloto|oscuro|piloto-1"
if [[ "$row_check" != "$expected_row" ]]; then
  echo "Error: fila de aspirantes alterada o ausente. Esperado='$expected_row', Obtenido='$row_check'" >&2
  exit 1
fi

migrations_count="$(
  psql "$DATABASE_URL" -X -t -A -v ON_ERROR_STOP=1 \
    -c "SELECT count(*) FROM public.schema_migrations;"
)"
if [[ "$migrations_count" != "2" ]]; then
  echo "Error: se esperaban 2 migraciones registradas en schema_migrations, se encontraron '$migrations_count'." >&2
  exit 1
fi

echo "6) Re-ejecutando scripts/migrate.sh para comprobar idempotencia 100%..."
idempotent_output="$(bash "$MIGRATE_SH" --dir "$TMP_DIR/migrations")"
echo "$idempotent_output"
if ! echo "$idempotent_output" | grep -q "aplicadas=0, omitidas=2"; then
  echo "Error: la re-ejecución no reportó aplicadas=0, omitidas=2." >&2
  exit 1
fi

row_check_after="$(
  psql "$DATABASE_URL" -X -t -A -v ON_ERROR_STOP=1 \
    -c "SELECT id || '|' || email::text || '|' || nombre || '|' || tema_preferido || '|' || piloto_cohorte FROM public.aspirantes WHERE id = '11111111-1111-1111-1111-111111111111';"
)"
if [[ "$row_check_after" != "$expected_row" ]]; then
  echo "Error: la fila cambió tras la re-ejecución idempotente." >&2
  exit 1
fi

echo "7) Verificando rechazo de migración destructiva..."
cat > "$TMP_DIR/migrations/0003_bad_drop.sql" <<'SQL'
DROP TABLE public.aspirantes;
SQL

if bash "$MIGRATE_SH" --dir "$TMP_DIR/migrations" >/dev/null 2>&1; then
  echo "Error: scripts/migrate.sh debió rechazar DROP TABLE." >&2
  exit 1
fi

echo "8) Aplicando todas las migraciones reales de supabase/migrations/ y validando RLS y search_path..."
FULL_DB="estudiamx_full_test"
psql "$DATABASE_URL" -X -v ON_ERROR_STOP=1 -q -c "CREATE DATABASE $FULL_DB;"
FULL_DATABASE_URL="postgresql://${PG_USER}:${PG_PASS}@127.0.0.1:${PG_PORT}/${FULL_DB}"

psql "$FULL_DATABASE_URL" -X -v ON_ERROR_STOP=1 -q <<'SQL'
CREATE SCHEMA IF NOT EXISTS auth;
CREATE OR REPLACE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid; $$;
CREATE OR REPLACE FUNCTION auth.jwt() RETURNS jsonb LANGUAGE sql STABLE AS $$ SELECT '{}'::jsonb; $$;
SQL

DATABASE_URL="$FULL_DATABASE_URL" bash "$MIGRATE_SH" --dir "$ROOT_DIR/supabase/migrations"

tables_without_rls="$(
  psql "$FULL_DATABASE_URL" -X -t -A -v ON_ERROR_STOP=1 -c "
    SELECT c.relname
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND c.relkind = 'r'
      AND NOT c.relrowsecurity
    ORDER BY c.relname;
  "
)"
if [[ -n "$tables_without_rls" ]]; then
  echo "Error: tablas en public sin RLS habilitado:" >&2
  echo "$tables_without_rls" >&2
  exit 1
fi

funcs_without_search_path="$(
  psql "$FULL_DATABASE_URL" -X -t -A -v ON_ERROR_STOP=1 -c "
    SELECT p.proname || '(' || pg_get_function_identity_arguments(p.oid) || ')'
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.prokind = 'f'
      AND NOT EXISTS (
        SELECT 1 FROM pg_depend d
        WHERE d.objid = p.oid AND d.deptype = 'e'
      )
      AND NOT EXISTS (
        SELECT 1
        FROM unnest(coalesce(p.proconfig, ARRAY[]::text[])) cfg
        WHERE cfg LIKE 'search_path=%'
      )
    ORDER BY 1;
  "
)"
if [[ -n "$funcs_without_search_path" ]]; then
  echo "Error: funciones en public sin SET search_path:" >&2
  echo "$funcs_without_search_path" >&2
  exit 1
fi

echo "OK: todas las pruebas de migraciones aditivas, idempotencia, RLS y search_path pasaron."
