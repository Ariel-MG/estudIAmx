-- 0009_practica_intentos_cuarentena.sql
-- Migración aditiva: sesiones de Práctica en modo foco, Intentos idempotentes
-- con detección de atasco de tiempo y reportes de cuarentena de Reactivos.

CREATE TABLE IF NOT EXISTS public.practica_sesiones (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    bloque_id uuid REFERENCES public.bloques_estudio(id) ON DELETE SET NULL,
    tema_id uuid NOT NULL REFERENCES public.temas(id),
    estado text NOT NULL DEFAULT 'en_curso'
        CHECK (estado IN ('en_curso', 'completada', 'cerrada_parcial')),
    reactivo_ids jsonb NOT NULL DEFAULT '[]'::jsonb,
    iniciada_at timestamptz NOT NULL DEFAULT now(),
    cerrada_at timestamptz
);

CREATE TABLE IF NOT EXISTS public.intentos (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    client_intento_id uuid NOT NULL,
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    practica_sesion_id uuid REFERENCES public.practica_sesiones(id) ON DELETE SET NULL,
    reactivo_id uuid NOT NULL REFERENCES public.reactivos(id),
    tema_id uuid NOT NULL REFERENCES public.temas(id),
    origen_sesion text NOT NULL DEFAULT 'practica'
        CHECK (origen_sesion IN ('practica', 'repaso_errores', 'simulacro')),
    opcion_elegida text,
    es_correcto boolean NOT NULL DEFAULT false,
    tiempo_activo_seg integer NOT NULL DEFAULT 0 CHECK (tiempo_activo_seg >= 0),
    atasco_tiempo boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (aspirante_id, client_intento_id)
);

CREATE TABLE IF NOT EXISTS public.reportes_reactivo (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    reactivo_id uuid NOT NULL REFERENCES public.reactivos(id) ON DELETE CASCADE,
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    motivo text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_practica_sesiones_aspirante
    ON public.practica_sesiones (aspirante_id, iniciada_at DESC);
CREATE INDEX IF NOT EXISTS idx_intentos_aspirante_tema
    ON public.intentos (aspirante_id, tema_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_intentos_sesion
    ON public.intentos (practica_sesion_id);
CREATE INDEX IF NOT EXISTS idx_reportes_reactivo
    ON public.reportes_reactivo (reactivo_id, created_at DESC);

-- ---------------------------------------------------------------------------
-- RLS estricto por Aspirante en las 3 tablas
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    tbl text;
    practica_tables text[] := ARRAY[
        'practica_sesiones',
        'intentos',
        'reportes_reactivo'
    ];
BEGIN
    FOREACH tbl IN ARRAY practica_tables LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', tbl);
        EXECUTE format('ALTER TABLE public.%I FORCE ROW LEVEL SECURITY', tbl);
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC', tbl);

        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon', tbl);
        END IF;

        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM authenticated', tbl);
            EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.%I TO authenticated', tbl);

            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tbl || '_select_own', tbl);
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR SELECT TO authenticated USING (auth.uid() = aspirante_id AND public.is_email_whitelisted(auth.jwt() ->> ''email''))',
                tbl || '_select_own',
                tbl
            );

            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tbl || '_insert_own', tbl);
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR INSERT TO authenticated WITH CHECK (auth.uid() = aspirante_id AND public.is_email_whitelisted(auth.jwt() ->> ''email''))',
                tbl || '_insert_own',
                tbl
            );

            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tbl || '_update_own', tbl);
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR UPDATE TO authenticated USING (auth.uid() = aspirante_id AND public.is_email_whitelisted(auth.jwt() ->> ''email'')) WITH CHECK (auth.uid() = aspirante_id AND public.is_email_whitelisted(auth.jwt() ->> ''email''))',
                tbl || '_update_own',
                tbl
            );

            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tbl || '_delete_own', tbl);
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR DELETE TO authenticated USING (auth.uid() = aspirante_id AND public.is_email_whitelisted(auth.jwt() ->> ''email''))',
                tbl || '_delete_own',
                tbl
            );
        END IF;
    END LOOP;
END $$;
