-- 0012_simulacros_patrones_reajuste.sql
-- Migración aditiva: Simulacros completos por Institución, Patrones de fallo
-- y Reajustes dinámicos del Plan de estudio en dos velocidades, con RLS estricto.

CREATE TABLE IF NOT EXISTS public.simulacros (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    objetivo_id uuid REFERENCES public.objetivos_admision(id) ON DELETE SET NULL,
    examen_id uuid NOT NULL REFERENCES public.examenes_admision(id),
    estado text NOT NULL DEFAULT 'en_curso'
        CHECK (estado IN ('en_curso', 'finalizado', 'corte_automatico')),
    duracion_oficial_min integer NOT NULL CHECK (duracion_oficial_min > 0),
    total_reactivos integer NOT NULL CHECK (total_reactivos > 0),
    reactivo_ids jsonb NOT NULL DEFAULT '[]'::jsonb,
    respuestas_guardadas jsonb NOT NULL DEFAULT '{}'::jsonb,
    banderas_revision jsonb NOT NULL DEFAULT '[]'::jsonb,
    pausas_emergencia jsonb NOT NULL DEFAULT '[]'::jsonb,
    frescura_resumen jsonb NOT NULL DEFAULT '{}'::jsonb,
    aciertos integer,
    porcentaje_aciertos numeric(5, 2),
    puntaje_ponderado numeric(6, 2),
    detalle_ponderacion jsonb,
    desglose_materias jsonb,
    iniciado_at timestamptz NOT NULL DEFAULT now(),
    expira_at timestamptz NOT NULL,
    finalizado_at timestamptz
);

CREATE TABLE IF NOT EXISTS public.patrones_fallo (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    tema_id uuid REFERENCES public.temas(id) ON DELETE CASCADE,
    materia_id uuid NOT NULL REFERENCES public.materias(id) ON DELETE CASCADE,
    razon text NOT NULL CHECK (
        razon IN (
            'no_sabia_concepto',
            'error_procedimiento',
            'error_lectura',
            'confusion_opciones',
            'falta_tiempo_atasco'
        )
    ),
    alcance text NOT NULL CHECK (alcance IN ('tema_razon', 'materia_razon')),
    estado text NOT NULL DEFAULT 'activo' CHECK (estado IN ('activo', 'resuelto')),
    conteo_errores integer NOT NULL DEFAULT 0 CHECK (conteo_errores >= 0),
    intervencion_tipo text NOT NULL,
    intervencion_texto text NOT NULL,
    practicas_exitosas_consecutivas integer NOT NULL DEFAULT 0 CHECK (practicas_exitosas_consecutivas >= 0),
    detectado_at timestamptz NOT NULL DEFAULT now(),
    resuelto_at timestamptz,
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.reajustes_plan (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    plan_id uuid REFERENCES public.planes_estudio(id) ON DELETE SET NULL,
    tipo text NOT NULL CHECK (tipo IN ('micro_semanal', 'revision_estructural')),
    estado text NOT NULL CHECK (
        estado IN ('aplicado', 'pendiente_confirmacion', 'confirmado', 'descartado')
    ),
    resumen_lineas text NOT NULL,
    cambios_propuestos jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    resuelto_at timestamptz
);

CREATE INDEX IF NOT EXISTS idx_simulacros_aspirante_fecha
    ON public.simulacros (aspirante_id, iniciado_at DESC);
CREATE INDEX IF NOT EXISTS idx_patrones_fallo_aspirante_estado
    ON public.patrones_fallo (aspirante_id, estado, detectado_at DESC);
CREATE INDEX IF NOT EXISTS idx_reajustes_plan_aspirante
    ON public.reajustes_plan (aspirante_id, tipo, created_at DESC);

DROP TRIGGER IF EXISTS trg_patrones_fallo_updated_at ON public.patrones_fallo;
CREATE TRIGGER trg_patrones_fallo_updated_at
    BEFORE UPDATE ON public.patrones_fallo
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- ---------------------------------------------------------------------------
-- RLS estricto por Aspirante en las 3 tablas
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    tbl text;
    wave8_tables text[] := ARRAY[
        'simulacros',
        'patrones_fallo',
        'reajustes_plan'
    ];
BEGIN
    FOREACH tbl IN ARRAY wave8_tables LOOP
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
