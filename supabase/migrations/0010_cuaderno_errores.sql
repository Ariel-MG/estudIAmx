-- 0010_cuaderno_errores.sql
-- Migración aditiva: Cuaderno de errores (captura automática desde Práctica/Simulacro,
-- 5 razones cerradas, nota breve y repaso diferido >=24h) con RLS estricto por Aspirante.

CREATE TABLE IF NOT EXISTS public.entradas_error (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    reactivo_id uuid NOT NULL REFERENCES public.reactivos(id),
    tema_id uuid NOT NULL REFERENCES public.temas(id),
    materia_id uuid NOT NULL REFERENCES public.materias(id),
    institucion_id uuid REFERENCES public.instituciones(id),
    ultimo_intento_id uuid REFERENCES public.intentos(id) ON DELETE SET NULL,
    origen text NOT NULL DEFAULT 'practica'
        CHECK (origen IN ('practica', 'simulacro')),
    estado text NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'superada')),
    razon text CHECK (
        razon IS NULL
        OR razon IN (
            'no_sabia_concepto',
            'error_procedimiento',
            'error_lectura',
            'confusion_opciones',
            'falta_tiempo_atasco'
        )
    ),
    nota_breve text,
    veces_fallado integer NOT NULL DEFAULT 1 CHECK (veces_fallado >= 1),
    ultimo_fallo_at timestamptz NOT NULL DEFAULT now(),
    elegible_repaso_at timestamptz NOT NULL DEFAULT (now() + interval '24 hours'),
    superada_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (aspirante_id, reactivo_id)
);

CREATE INDEX IF NOT EXISTS idx_entradas_error_aspirante_estado
    ON public.entradas_error (aspirante_id, estado, elegible_repaso_at ASC);
CREATE INDEX IF NOT EXISTS idx_entradas_error_filtros
    ON public.entradas_error (aspirante_id, materia_id, tema_id, razon);

DROP TRIGGER IF EXISTS trg_entradas_error_updated_at ON public.entradas_error;
CREATE TRIGGER trg_entradas_error_updated_at
    BEFORE UPDATE ON public.entradas_error
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.entradas_error ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.entradas_error FORCE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.entradas_error FROM PUBLIC;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON TABLE public.entradas_error FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON TABLE public.entradas_error FROM authenticated;
        GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.entradas_error TO authenticated;

        DROP POLICY IF EXISTS entradas_error_select_own ON public.entradas_error;
        CREATE POLICY entradas_error_select_own
            ON public.entradas_error
            FOR SELECT
            TO authenticated
            USING (
                auth.uid() = aspirante_id
                AND public.is_email_whitelisted(auth.jwt() ->> 'email')
            );

        DROP POLICY IF EXISTS entradas_error_insert_own ON public.entradas_error;
        CREATE POLICY entradas_error_insert_own
            ON public.entradas_error
            FOR INSERT
            TO authenticated
            WITH CHECK (
                auth.uid() = aspirante_id
                AND public.is_email_whitelisted(auth.jwt() ->> 'email')
            );

        DROP POLICY IF EXISTS entradas_error_update_own ON public.entradas_error;
        CREATE POLICY entradas_error_update_own
            ON public.entradas_error
            FOR UPDATE
            TO authenticated
            USING (
                auth.uid() = aspirante_id
                AND public.is_email_whitelisted(auth.jwt() ->> 'email')
            )
            WITH CHECK (
                auth.uid() = aspirante_id
                AND public.is_email_whitelisted(auth.jwt() ->> 'email')
            );

        DROP POLICY IF EXISTS entradas_error_delete_own ON public.entradas_error;
        CREATE POLICY entradas_error_delete_own
            ON public.entradas_error
            FOR DELETE
            TO authenticated
            USING (
                auth.uid() = aspirante_id
                AND public.is_email_whitelisted(auth.jwt() ->> 'email')
            );
    END IF;
END $$;
