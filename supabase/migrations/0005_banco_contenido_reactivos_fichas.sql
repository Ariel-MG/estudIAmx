-- 0005_banco_contenido_reactivos_fichas.sql
-- Migración aditiva: banco global de contenido 100% propio verificado offline
-- (Fichas de concepto, grupos de variaciones equivalentes y Reactivos) con
-- validación estructural por examen de referencia y RLS de solo lectura.

-- ---------------------------------------------------------------------------
-- 1. Fichas de concepto por Tema canónico
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.fichas_concepto (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tema_id uuid UNIQUE NOT NULL REFERENCES public.temas(id) ON DELETE CASCADE,
    titulo text NOT NULL,
    idea_central text NOT NULL,
    desarrollo_md text NOT NULL,
    formula_latex text,
    ejemplo_resuelto_md text NOT NULL,
    error_tipico text NOT NULL,
    palabras_aprox integer NOT NULL CHECK (palabras_aprox > 0),
    estado text NOT NULL DEFAULT 'publicada'
        CHECK (estado IN ('borrador', 'publicada', 'cuarentena')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

DROP TRIGGER IF EXISTS trg_fichas_concepto_set_updated_at ON public.fichas_concepto;
CREATE TRIGGER trg_fichas_concepto_set_updated_at
    BEFORE UPDATE ON public.fichas_concepto
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- ---------------------------------------------------------------------------
-- 2. Grupos de variaciones equivalentes por concepto clave
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.grupos_variacion (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tema_id uuid NOT NULL REFERENCES public.temas(id) ON DELETE CASCADE,
    concepto_clave text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (tema_id, concepto_clave)
);

-- ---------------------------------------------------------------------------
-- 3. Banco global de Reactivos (estrictamente origen = 'propio_verificado')
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.reactivos (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text UNIQUE NOT NULL,
    tema_id uuid NOT NULL REFERENCES public.temas(id) ON DELETE CASCADE,
    examen_referencia_id uuid NOT NULL REFERENCES public.examenes_admision(id) ON DELETE RESTRICT,
    grupo_variacion_id uuid REFERENCES public.grupos_variacion(id) ON DELETE SET NULL,
    es_variacion boolean NOT NULL DEFAULT false,
    enunciado_md text NOT NULL,
    estimulo_tipo text NOT NULL DEFAULT 'ninguno'
        CHECK (estimulo_tipo IN ('ninguno', 'latex', 'svg', 'imagen_curada')),
    estimulo_contenido text,
    opciones jsonb NOT NULL
        CHECK (
            jsonb_typeof(opciones) = 'array'
            AND jsonb_array_length(opciones) BETWEEN 4 AND 5
        ),
    respuesta_correcta text NOT NULL
        CHECK (respuesta_correcta IN ('A', 'B', 'C', 'D', 'E')),
    desarrollo_paso_a_paso_md text NOT NULL,
    tiempo_objetivo_seg integer NOT NULL CHECK (tiempo_objetivo_seg > 0),
    origen text NOT NULL DEFAULT 'propio_verificado'
        CHECK (origen = 'propio_verificado'),
    estado text NOT NULL DEFAULT 'publicado'
        CHECK (estado IN ('borrador', 'publicado', 'cuarentena')),
    verificacion_metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (
        (estimulo_tipo = 'ninguno' AND (estimulo_contenido IS NULL OR btrim(estimulo_contenido) = ''))
        OR (estimulo_tipo <> 'ninguno' AND estimulo_contenido IS NOT NULL AND btrim(estimulo_contenido) <> '')
    )
);

DROP TRIGGER IF EXISTS trg_reactivos_set_updated_at ON public.reactivos;
CREATE TRIGGER trg_reactivos_set_updated_at
    BEFORE UPDATE ON public.reactivos
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- ---------------------------------------------------------------------------
-- 4. Validación estructural de Reactivos contra Examen de admisión y grupo
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.validar_reactivo_integridad()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    expected_incisos smallint;
    actual_incisos integer;
    grupo_tema uuid;
    claves_unicas integer;
    claves_invalidas integer;
    tiene_correcta boolean;
BEGIN
    SELECT num_incisos INTO expected_incisos
    FROM public.examenes_admision
    WHERE id = NEW.examen_referencia_id;

    actual_incisos := jsonb_array_length(NEW.opciones);
    IF expected_incisos IS NOT NULL AND actual_incisos <> expected_incisos THEN
        RAISE EXCEPTION 'El Reactivo (%) tiene % incisos pero el examen de referencia exige %.',
            NEW.slug, actual_incisos, expected_incisos
            USING ERRCODE = 'check_violation';
    END IF;

    SELECT
        count(DISTINCT elem ->> 'clave'),
        count(*) FILTER (
            WHERE COALESCE(btrim(elem ->> 'clave'), '') NOT IN ('A', 'B', 'C', 'D', 'E')
               OR COALESCE(btrim(elem ->> 'texto_md'), '') = ''
               OR COALESCE(btrim(elem ->> 'explicacion_md'), '') = ''
        ),
        bool_or((elem ->> 'clave') = NEW.respuesta_correcta)
    INTO claves_unicas, claves_invalidas, tiene_correcta
    FROM jsonb_array_elements(NEW.opciones) AS elem;

    IF claves_invalidas > 0 OR claves_unicas <> actual_incisos THEN
        RAISE EXCEPTION 'Cada inciso de opciones debe tener clave única (A-E), texto_md y explicacion_md no vacíos.'
            USING ERRCODE = 'check_violation';
    END IF;

    IF NOT COALESCE(tiene_correcta, false) THEN
        RAISE EXCEPTION 'La respuesta_correcta (%) no coincide con ninguna clave de opciones.',
            NEW.respuesta_correcta
            USING ERRCODE = 'check_violation';
    END IF;

    IF NEW.grupo_variacion_id IS NOT NULL THEN
        SELECT tema_id INTO grupo_tema
        FROM public.grupos_variacion
        WHERE id = NEW.grupo_variacion_id;

        IF grupo_tema IS DISTINCT FROM NEW.tema_id THEN
            RAISE EXCEPTION 'El grupo_variacion_id debe pertenecer al mismo Tema que el Reactivo.'
                USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validar_reactivo_integridad ON public.reactivos;
CREATE TRIGGER trg_validar_reactivo_integridad
    BEFORE INSERT OR UPDATE ON public.reactivos
    FOR EACH ROW
    EXECUTE FUNCTION public.validar_reactivo_integridad();

-- Índices para consultas frecuentes de Diagnóstico, Práctica y Simulacros
CREATE INDEX IF NOT EXISTS idx_fichas_concepto_estado
    ON public.fichas_concepto (estado);
CREATE INDEX IF NOT EXISTS idx_grupos_variacion_tema
    ON public.grupos_variacion (tema_id);
CREATE INDEX IF NOT EXISTS idx_reactivos_tema_estado
    ON public.reactivos (tema_id, estado);
CREATE INDEX IF NOT EXISTS idx_reactivos_examen_estado
    ON public.reactivos (examen_referencia_id, estado);
CREATE INDEX IF NOT EXISTS idx_reactivos_grupo_variacion
    ON public.reactivos (grupo_variacion_id);

-- ---------------------------------------------------------------------------
-- 5. RLS de solo lectura para Aspirantes autenticados en lista blanca
--    (solo filas publicadas; aislamiento estricto de origen = 'propio_verificado')
-- ---------------------------------------------------------------------------
ALTER TABLE public.fichas_concepto ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.fichas_concepto FORCE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.fichas_concepto FROM PUBLIC;

ALTER TABLE public.grupos_variacion ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.grupos_variacion FORCE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.grupos_variacion FROM PUBLIC;

ALTER TABLE public.reactivos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reactivos FORCE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.reactivos FROM PUBLIC;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON TABLE public.fichas_concepto FROM anon;
        REVOKE ALL ON TABLE public.grupos_variacion FROM anon;
        REVOKE ALL ON TABLE public.reactivos FROM anon;
    END IF;

    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON TABLE public.fichas_concepto FROM authenticated;
        REVOKE ALL ON TABLE public.grupos_variacion FROM authenticated;
        REVOKE ALL ON TABLE public.reactivos FROM authenticated;

        GRANT SELECT ON TABLE public.fichas_concepto TO authenticated;
        GRANT SELECT ON TABLE public.grupos_variacion TO authenticated;
        GRANT SELECT ON TABLE public.reactivos TO authenticated;

        DROP POLICY IF EXISTS fichas_concepto_select_publicadas ON public.fichas_concepto;
        CREATE POLICY fichas_concepto_select_publicadas
            ON public.fichas_concepto
            FOR SELECT
            TO authenticated
            USING (
                estado = 'publicada'
                AND public.is_email_whitelisted(auth.jwt() ->> 'email')
            );

        DROP POLICY IF EXISTS grupos_variacion_select_whitelisted ON public.grupos_variacion;
        CREATE POLICY grupos_variacion_select_whitelisted
            ON public.grupos_variacion
            FOR SELECT
            TO authenticated
            USING (
                public.is_email_whitelisted(auth.jwt() ->> 'email')
            );

        DROP POLICY IF EXISTS reactivos_select_publicados ON public.reactivos;
        CREATE POLICY reactivos_select_publicados
            ON public.reactivos
            FOR SELECT
            TO authenticated
            USING (
                estado = 'publicado'
                AND origen = 'propio_verificado'
                AND public.is_email_whitelisted(auth.jwt() ->> 'email')
            );
    END IF;
END $$;
