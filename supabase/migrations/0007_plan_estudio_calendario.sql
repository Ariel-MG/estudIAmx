-- 0007_plan_estudio_calendario.sql
-- Migración aditiva: Plan de estudio en Fases, Calendario semanal y Bloques de estudio
-- con RLS estricto por Aspirante.

CREATE TABLE IF NOT EXISTS public.planes_estudio (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    estado text NOT NULL DEFAULT 'preliminar'
        CHECK (estado IN ('preliminar', 'calibrado', 'archivado')),
    fecha_inicio date NOT NULL,
    fecha_primer_examen date NOT NULL,
    horizonte_tipo text NOT NULL CHECK (horizonte_tipo IN ('largo', 'estandar', 'corto')),
    fases jsonb NOT NULL,
    reparto_objetivos jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.calendarios_semanales (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id uuid NOT NULL REFERENCES public.planes_estudio(id) ON DELETE CASCADE,
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    semana_inicio date NOT NULL,
    resumen_ajuste text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (aspirante_id, semana_inicio)
);

CREATE TABLE IF NOT EXISTS public.bloques_estudio (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    calendario_id uuid NOT NULL REFERENCES public.calendarios_semanales(id) ON DELETE CASCADE,
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    fecha date NOT NULL,
    dia_semana smallint NOT NULL CHECK (dia_semana BETWEEN 0 AND 6),
    orden integer NOT NULL DEFAULT 0,
    tipo text NOT NULL CHECK (
        tipo IN (
            'componente_practico',
            'practica_tema',
            'repaso_errores',
            'tema_nuevo',
            'simulacro'
        )
    ),
    protegido boolean NOT NULL DEFAULT false,
    duracion_minutos integer NOT NULL CHECK (duracion_minutos > 0),
    estado text NOT NULL DEFAULT 'planeado'
        CHECK (estado IN ('planeado', 'completado', 'omitido')),
    objetivo_id uuid REFERENCES public.objetivos_admision(id) ON DELETE SET NULL,
    materia_id uuid REFERENCES public.materias(id) ON DELETE SET NULL,
    tema_id uuid REFERENCES public.temas(id) ON DELETE SET NULL,
    componente_practico_id uuid REFERENCES public.componentes_practicos(id) ON DELETE SET NULL,
    titulo text NOT NULL,
    subtitulo text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_planes_aspirante_estado
    ON public.planes_estudio (aspirante_id, estado, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_calendarios_aspirante_semana
    ON public.calendarios_semanales (aspirante_id, semana_inicio DESC);
CREATE INDEX IF NOT EXISTS idx_bloques_calendario_fecha
    ON public.bloques_estudio (calendario_id, fecha, orden);

DROP TRIGGER IF EXISTS trg_planes_estudio_updated_at ON public.planes_estudio;
CREATE TRIGGER trg_planes_estudio_updated_at
    BEFORE UPDATE ON public.planes_estudio
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_calendarios_semanales_updated_at ON public.calendarios_semanales;
CREATE TRIGGER trg_calendarios_semanales_updated_at
    BEFORE UPDATE ON public.calendarios_semanales
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_bloques_estudio_updated_at ON public.bloques_estudio;
CREATE TRIGGER trg_bloques_estudio_updated_at
    BEFORE UPDATE ON public.bloques_estudio
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- ---------------------------------------------------------------------------
-- RLS estricto por Aspirante en las 3 tablas
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    tbl text;
    plan_tables text[] := ARRAY[
        'planes_estudio',
        'calendarios_semanales',
        'bloques_estudio'
    ];
BEGIN
    FOREACH tbl IN ARRAY plan_tables LOOP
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
