-- 0008_sesiones_diagnostico_puntos_control.sql
-- Migración aditiva: Sesiones de estudio, Dominio de tema, Diagnóstico fraccionado
-- (bloques e intentos excluidos del Cuaderno de errores) y Puntos de control.

CREATE TABLE IF NOT EXISTS public.sesiones_estudio (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    bloque_id uuid REFERENCES public.bloques_estudio(id) ON DELETE SET NULL,
    tema_id uuid REFERENCES public.temas(id) ON DELETE SET NULL,
    componente_practico_id uuid REFERENCES public.componentes_practicos(id) ON DELETE SET NULL,
    tipo text NOT NULL CHECK (tipo IN ('practica', 'componente_practico', 'repaso_errores', 'libre')),
    duracion_real_minutos integer NOT NULL CHECK (duracion_real_minutos > 0),
    notas text,
    completada_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.dominio_temas (
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    tema_id uuid NOT NULL REFERENCES public.temas(id) ON DELETE CASCADE,
    nivel_dominio numeric(4, 3) NOT NULL DEFAULT 0.000
        CHECK (nivel_dominio >= 0 AND nivel_dominio <= 1),
    intentos_totales integer NOT NULL DEFAULT 0 CHECK (intentos_totales >= 0),
    aciertos_totales integer NOT NULL DEFAULT 0 CHECK (aciertos_totales >= 0),
    ultimo_intento_at timestamptz,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (aspirante_id, tema_id)
);

CREATE TABLE IF NOT EXISTS public.diagnostico_bloques (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    materia_id uuid NOT NULL REFERENCES public.materias(id),
    estado text NOT NULL DEFAULT 'en_curso' CHECK (estado IN ('en_curso', 'completado')),
    reactivo_ids jsonb NOT NULL DEFAULT '[]'::jsonb,
    aciertos integer NOT NULL DEFAULT 0 CHECK (aciertos >= 0),
    saltados integer NOT NULL DEFAULT 0 CHECK (saltados >= 0),
    total integer NOT NULL DEFAULT 0 CHECK (total >= 0),
    iniciado_at timestamptz NOT NULL DEFAULT now(),
    completado_at timestamptz
);

CREATE TABLE IF NOT EXISTS public.diagnostico_intentos (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    diagnostico_bloque_id uuid NOT NULL REFERENCES public.diagnostico_bloques(id) ON DELETE CASCADE,
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    reactivo_id uuid NOT NULL REFERENCES public.reactivos(id),
    tema_id uuid NOT NULL REFERENCES public.temas(id),
    opcion_elegida text,
    es_correcta boolean NOT NULL DEFAULT false,
    saltado boolean NOT NULL DEFAULT false,
    tiempo_seg integer NOT NULL DEFAULT 0 CHECK (tiempo_seg >= 0),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.puntos_control (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    objetivo_id uuid NOT NULL REFERENCES public.objetivos_admision(id) ON DELETE CASCADE,
    fecha_programada date NOT NULL,
    estado text NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'resuelto')),
    decision text CHECK (
        decision IS NULL
        OR decision IN ('mantener_igual', 'reasignar_horas', 'bajar_a_secundario', 'pausar_o_retirar')
    ),
    resumen_evidencia jsonb NOT NULL DEFAULT '{}'::jsonb,
    resuelto_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_sesiones_aspirante_fecha
    ON public.sesiones_estudio (aspirante_id, completada_at DESC);
CREATE INDEX IF NOT EXISTS idx_diagnostico_bloques_aspirante
    ON public.diagnostico_bloques (aspirante_id, materia_id, iniciado_at DESC);
CREATE INDEX IF NOT EXISTS idx_diagnostico_intentos_bloque
    ON public.diagnostico_intentos (diagnostico_bloque_id);
CREATE INDEX IF NOT EXISTS idx_puntos_control_aspirante
    ON public.puntos_control (aspirante_id, estado, fecha_programada ASC);

DROP TRIGGER IF EXISTS trg_dominio_temas_updated_at ON public.dominio_temas;
CREATE TRIGGER trg_dominio_temas_updated_at
    BEFORE UPDATE ON public.dominio_temas
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- ---------------------------------------------------------------------------
-- RLS estricto por Aspirante en las 5 tablas
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    tbl text;
    study_tables text[] := ARRAY[
        'sesiones_estudio',
        'dominio_temas',
        'diagnostico_bloques',
        'diagnostico_intentos',
        'puntos_control'
    ];
BEGIN
    FOREACH tbl IN ARRAY study_tables LOOP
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
