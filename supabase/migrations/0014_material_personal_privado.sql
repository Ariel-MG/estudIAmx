-- 0014_material_personal_privado.sql
-- Migración aditiva (ticket 15, ADR 0001): Material personal privado en PDF.
--   * public.material_personal: metadatos y estado de la ingesta asíncrona por Aspirante.
--   * public.material_personal_fragmentos: texto fragmentado + índice léxico (GIN) para MaIA.
--   * Bucket privado `material-personal` en Supabase Storage con RLS por carpeta = auth.uid().
-- Aislamiento estricto: RLS forzado, sin vínculo alguno con el banco global (reactivos,
-- fichas) ni con Simulacros. El rol `authenticated` solo puede LEER y BORRAR lo propio; las
-- escrituras de ingesta las hace el backend. Borrar el material borra en cascada sus fragmentos.

CREATE TABLE IF NOT EXISTS public.material_personal (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    nombre_archivo text NOT NULL CHECK (length(nombre_archivo) BETWEEN 1 AND 160),
    ruta_storage text NOT NULL UNIQUE,
    tamano_bytes bigint NOT NULL CHECK (tamano_bytes > 0),
    estado text NOT NULL DEFAULT 'procesando'
        CHECK (estado IN ('procesando', 'listo', 'error')),
    paginas integer CHECK (paginas IS NULL OR paginas >= 0),
    fragmentos integer NOT NULL DEFAULT 0 CHECK (fragmentos >= 0),
    tokens_estimados integer NOT NULL DEFAULT 0 CHECK (tokens_estimados >= 0),
    error text,
    creado_at timestamptz NOT NULL DEFAULT now(),
    procesado_at timestamptz,
    -- La ruta siempre vive bajo la carpeta del propio Aspirante.
    CONSTRAINT material_personal_ruta_propia
        CHECK (ruta_storage LIKE aspirante_id::text || '/%')
);

CREATE INDEX IF NOT EXISTS material_personal_aspirante_idx
    ON public.material_personal (aspirante_id, creado_at DESC);

CREATE TABLE IF NOT EXISTS public.material_personal_fragmentos (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    material_id uuid NOT NULL REFERENCES public.material_personal(id) ON DELETE CASCADE,
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    orden integer NOT NULL CHECK (orden >= 0),
    pagina integer NOT NULL CHECK (pagina >= 1),
    texto text NOT NULL,
    texto_normalizado text NOT NULL DEFAULT '',
    tokens_estimados integer NOT NULL CHECK (tokens_estimados >= 0),
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple', texto_normalizado)) STORED,
    UNIQUE (material_id, orden)
);

CREATE INDEX IF NOT EXISTS material_personal_fragmentos_material_idx
    ON public.material_personal_fragmentos (aspirante_id, material_id, orden);
CREATE INDEX IF NOT EXISTS material_personal_fragmentos_tsv_idx
    ON public.material_personal_fragmentos USING gin (tsv);

ALTER TABLE public.material_personal ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.material_personal FORCE ROW LEVEL SECURITY;
ALTER TABLE public.material_personal_fragmentos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.material_personal_fragmentos FORCE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.material_personal FROM PUBLIC;
REVOKE ALL ON TABLE public.material_personal_fragmentos FROM PUBLIC;

DO $$
DECLARE
    tabla text;
BEGIN
    FOREACH tabla IN ARRAY ARRAY['material_personal', 'material_personal_fragmentos'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon', tabla);
        END IF;
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM authenticated', tabla);
            EXECUTE format('GRANT SELECT, DELETE ON TABLE public.%I TO authenticated', tabla);

            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tabla || '_select_own', tabla);
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR SELECT TO authenticated USING ('
                || 'auth.uid() = aspirante_id '
                || 'AND public.is_email_whitelisted(auth.jwt() ->> ''email''))',
                tabla || '_select_own', tabla
            );

            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tabla || '_delete_own', tabla);
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR DELETE TO authenticated USING ('
                || 'auth.uid() = aspirante_id '
                || 'AND public.is_email_whitelisted(auth.jwt() ->> ''email''))',
                tabla || '_delete_own', tabla
            );
        END IF;
    END LOOP;
END $$;

-- ---------------------------------------------------------------------------
-- Supabase Storage: bucket privado y políticas por carpeta del Aspirante.
-- Solo aplica donde existe el esquema `storage` (Supabase); en Postgres puro se omite.
-- ---------------------------------------------------------------------------
DO $$
BEGIN
    IF to_regclass('storage.buckets') IS NULL OR to_regclass('storage.objects') IS NULL THEN
        RAISE NOTICE 'Esquema storage no disponible: se omite el bucket material-personal';
        RETURN;
    END IF;

    INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
    VALUES ('material-personal', 'material-personal', false, 20971520, ARRAY['application/pdf'])
    ON CONFLICT (id) DO UPDATE SET public = false;

    DROP POLICY IF EXISTS material_personal_storage_select_own ON storage.objects;
    CREATE POLICY material_personal_storage_select_own
        ON storage.objects
        FOR SELECT
        TO authenticated
        USING (
            bucket_id = 'material-personal'
            AND (storage.foldername(name))[1] = auth.uid()::text
            AND public.is_email_whitelisted(auth.jwt() ->> 'email')
        );

    DROP POLICY IF EXISTS material_personal_storage_delete_own ON storage.objects;
    CREATE POLICY material_personal_storage_delete_own
        ON storage.objects
        FOR DELETE
        TO authenticated
        USING (
            bucket_id = 'material-personal'
            AND (storage.foldername(name))[1] = auth.uid()::text
            AND public.is_email_whitelisted(auth.jwt() ->> 'email')
        );
END $$;
