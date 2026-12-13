-- 0001_initial_aspirantes_whitelist_rls.sql
-- Migración aditiva inicial: lista blanca del piloto (pilot_whitelist),
-- perfil de Aspirante (aspirantes) y aislamiento estricto mediante PostgreSQL RLS.

CREATE EXTENSION IF NOT EXISTS citext;

-- ---------------------------------------------------------------------------
-- 1. Lista blanca del piloto (sin acceso directo para anon/authenticated)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.pilot_whitelist (
    email citext PRIMARY KEY,
    active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.pilot_whitelist ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pilot_whitelist FORCE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.pilot_whitelist FROM PUBLIC;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON TABLE public.pilot_whitelist FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON TABLE public.pilot_whitelist FROM authenticated;
    END IF;
END $$;

CREATE OR REPLACE FUNCTION public.is_email_whitelisted(target_email text)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT CASE
        WHEN target_email IS NULL OR btrim(target_email) = '' THEN false
        ELSE EXISTS (
            SELECT 1
            FROM public.pilot_whitelist pw
            WHERE pw.email = btrim(target_email)::citext
              AND pw.active = true
        )
    END;
$$;

REVOKE ALL ON FUNCTION public.is_email_whitelisted(text) FROM PUBLIC;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON FUNCTION public.is_email_whitelisted(text) FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        GRANT EXECUTE ON FUNCTION public.is_email_whitelisted(text) TO authenticated;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 2. Tabla de Aspirantes con RLS estricto por auth.uid() + lista blanca
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.aspirantes (
    id uuid PRIMARY KEY,
    email citext UNIQUE NOT NULL,
    nombre text,
    tema_preferido text NOT NULL DEFAULT 'claro'
        CHECK (tema_preferido IN ('claro', 'oscuro')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_aspirantes_set_updated_at ON public.aspirantes;
CREATE TRIGGER trg_aspirantes_set_updated_at
    BEFORE UPDATE ON public.aspirantes
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.aspirantes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.aspirantes FORCE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.aspirantes FROM PUBLIC;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON TABLE public.aspirantes FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON TABLE public.aspirantes FROM authenticated;
        GRANT SELECT, INSERT, UPDATE ON TABLE public.aspirantes TO authenticated;
    END IF;
END $$;

DROP POLICY IF EXISTS aspirantes_select_own_whitelisted ON public.aspirantes;
CREATE POLICY aspirantes_select_own_whitelisted
    ON public.aspirantes
    FOR SELECT
    TO authenticated
    USING (
        auth.uid() = id
        AND public.is_email_whitelisted(auth.jwt() ->> 'email')
    );

DROP POLICY IF EXISTS aspirantes_insert_own_whitelisted ON public.aspirantes;
CREATE POLICY aspirantes_insert_own_whitelisted
    ON public.aspirantes
    FOR INSERT
    TO authenticated
    WITH CHECK (
        auth.uid() = id
        AND public.is_email_whitelisted(auth.jwt() ->> 'email')
        AND email = (auth.jwt() ->> 'email')::citext
    );

DROP POLICY IF EXISTS aspirantes_update_own_whitelisted ON public.aspirantes;
CREATE POLICY aspirantes_update_own_whitelisted
    ON public.aspirantes
    FOR UPDATE
    TO authenticated
    USING (
        auth.uid() = id
        AND public.is_email_whitelisted(auth.jwt() ->> 'email')
    )
    WITH CHECK (
        auth.uid() = id
        AND public.is_email_whitelisted(auth.jwt() ->> 'email')
        AND email = (auth.jwt() ->> 'email')::citext
    );
