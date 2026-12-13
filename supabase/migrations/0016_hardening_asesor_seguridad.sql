-- 0016: Endurecimiento según el asesor de seguridad de Supabase.
-- Aditiva: no elimina tablas ni columnas.

-- 1. La bitácora de migraciones no debe ser accesible vía PostgREST.
--    (La crea scripts/migrate.sh; en bases de prueba puede no existir.)
DO $$
BEGIN
    IF to_regclass('public.schema_migrations') IS NOT NULL THEN
        ALTER TABLE public.schema_migrations ENABLE ROW LEVEL SECURITY;
        REVOKE ALL ON TABLE public.schema_migrations FROM PUBLIC;
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
            REVOKE ALL ON TABLE public.schema_migrations FROM anon;
        END IF;
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
            REVOKE ALL ON TABLE public.schema_migrations FROM authenticated;
        END IF;
    END IF;
END $$;

-- 2. search_path fijo en funciones de trigger.
ALTER FUNCTION public.set_updated_at() SET search_path = public, pg_temp;
ALTER FUNCTION public.validar_tema_prerrequisito() SET search_path = public, pg_temp;
ALTER FUNCTION public.validar_reactivo_integridad() SET search_path = public, pg_temp;
