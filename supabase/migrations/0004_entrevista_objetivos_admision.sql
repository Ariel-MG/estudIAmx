-- 0004_entrevista_objetivos_admision.sql
-- Migración aditiva: Entrevista inicial, Objetivos de admisión, Disponibilidad semanal
-- y Autopercepción por Materia canónica, con RLS estricto por Aspirante.

CREATE TABLE IF NOT EXISTS public.entrevista_inicial (
    aspirante_id uuid PRIMARY KEY REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    completada boolean NOT NULL DEFAULT false,
    cuota_practica_semanal_min integer NOT NULL DEFAULT 0
        CHECK (cuota_practica_semanal_min >= 0),
    promedio_bachillerato numeric(4, 2)
        CHECK (
            promedio_bachillerato IS NULL
            OR (promedio_bachillerato >= 6.0 AND promedio_bachillerato <= 10.0)
        ),
    contexto_abierto text,
    completada_at timestamptz,
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.objetivos_admision (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    carrera_id uuid NOT NULL REFERENCES public.carreras(id),
    prioridad text NOT NULL CHECK (prioridad IN ('principal', 'secundario')),
    estado text NOT NULL DEFAULT 'activo'
        CHECK (estado IN ('activo', 'pausado', 'presentado', 'retirado')),
    ventana_inicio date,
    ventana_fin date,
    fecha_examen_estimada date,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (aspirante_id, carrera_id)
);

CREATE TABLE IF NOT EXISTS public.disponibilidad_semanal (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    dia_semana smallint NOT NULL CHECK (dia_semana BETWEEN 0 AND 6),
    tipo_ranura text NOT NULL CHECK (tipo_ranura IN ('corta', 'larga')),
    duracion_minutos integer NOT NULL CHECK (
        (tipo_ranura = 'corta' AND duracion_minutos BETWEEN 20 AND 30)
        OR (tipo_ranura = 'larga' AND duracion_minutos BETWEEN 45 AND 90)
    ),
    cantidad_ranuras integer NOT NULL DEFAULT 1 CHECK (cantidad_ranuras >= 0),
    UNIQUE (aspirante_id, dia_semana, tipo_ranura)
);

CREATE TABLE IF NOT EXISTS public.autopercepcion_materias (
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    materia_id uuid NOT NULL REFERENCES public.materias(id),
    nivel text NOT NULL CHECK (nivel IN ('fuerte', 'regular', 'en_cero')),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (aspirante_id, materia_id)
);

CREATE INDEX IF NOT EXISTS idx_objetivos_aspirante ON public.objetivos_admision (aspirante_id, estado);
CREATE INDEX IF NOT EXISTS idx_disponibilidad_aspirante ON public.disponibilidad_semanal (aspirante_id, dia_semana);
CREATE INDEX IF NOT EXISTS idx_autopercepcion_aspirante ON public.autopercepcion_materias (aspirante_id);

-- Triggers updated_at
DROP TRIGGER IF EXISTS trg_entrevista_inicial_updated_at ON public.entrevista_inicial;
CREATE TRIGGER trg_entrevista_inicial_updated_at
    BEFORE UPDATE ON public.entrevista_inicial
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_objetivos_admision_updated_at ON public.objetivos_admision;
CREATE TRIGGER trg_objetivos_admision_updated_at
    BEFORE UPDATE ON public.objetivos_admision
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_autopercepcion_materias_updated_at ON public.autopercepcion_materias;
CREATE TRIGGER trg_autopercepcion_materias_updated_at
    BEFORE UPDATE ON public.autopercepcion_materias
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- ---------------------------------------------------------------------------
-- RLS estricto por Aspirante en las 4 tablas
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    tbl text;
    entrevista_tables text[] := ARRAY[
        'entrevista_inicial',
        'objetivos_admision',
        'disponibilidad_semanal',
        'autopercepcion_materias'
    ];
BEGIN
    FOREACH tbl IN ARRAY entrevista_tables LOOP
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
