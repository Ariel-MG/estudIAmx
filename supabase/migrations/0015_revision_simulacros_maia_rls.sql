-- 0015_revision_simulacros_maia_rls.sql
-- Migración aditiva e idempotente (revisión de código de tickets 12–15).
--   1. simulacros.errores_enviados_cuaderno: el resultado de un Simulacro cerrado se devuelve
--      tal cual al reenviarlo (finalizar es idempotente).

ALTER TABLE public.simulacros
    ADD COLUMN IF NOT EXISTS errores_enviados_cuaderno integer NOT NULL DEFAULT 0
        CHECK (errores_enviados_cuaderno >= 0);

-- ---------------------------------------------------------------------------
-- 2. ADR 0002 (motor determinístico): Simulacros, Patrones de fallo y Reajustes los escribe
--    solo el backend. El rol `authenticated` (PostgREST) queda en SOLO LECTURA de lo propio,
--    igual que Material personal. El backend conecta con el rol dueño/servicio (DATABASE_URL),
--    que no depende de estos GRANT.
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    tbl text;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        RETURN;
    END IF;
    FOREACH tbl IN ARRAY ARRAY['simulacros', 'patrones_fallo', 'reajustes_plan'] LOOP
        EXECUTE format('REVOKE INSERT, UPDATE, DELETE ON TABLE public.%I FROM authenticated', tbl);
        EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tbl || '_insert_own', tbl);
        EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tbl || '_update_own', tbl);
        EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tbl || '_delete_own', tbl);
    END LOOP;
END $$;

-- ---------------------------------------------------------------------------
-- 3. Material personal: el borrado pasa SIEMPRE por el backend, que borra también el PDF en
--    Storage (un DELETE por PostgREST dejaría el objeto huérfano). Y cada fragmento pertenece
--    por FK compuesta al mismo Aspirante dueño de su material.
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    tabla text;
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        FOREACH tabla IN ARRAY ARRAY['material_personal', 'material_personal_fragmentos'] LOOP
            EXECUTE format('REVOKE DELETE ON TABLE public.%I FROM authenticated', tabla);
            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tabla || '_delete_own', tabla);
        END LOOP;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'material_personal_id_aspirante_key'
    ) THEN
        ALTER TABLE public.material_personal
            ADD CONSTRAINT material_personal_id_aspirante_key UNIQUE (id, aspirante_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'material_personal_fragmentos_material_dueno_fkey'
    ) THEN
        ALTER TABLE public.material_personal_fragmentos
            ADD CONSTRAINT material_personal_fragmentos_material_dueno_fkey
            FOREIGN KEY (material_id, aspirante_id)
            REFERENCES public.material_personal (id, aspirante_id)
            ON DELETE CASCADE;
    END IF;

    IF to_regclass('storage.objects') IS NOT NULL THEN
        DROP POLICY IF EXISTS material_personal_storage_delete_own ON storage.objects;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 4. Mini-hilos de MaIA en servidor: el conteo de turnos (3–5) y el historial que llega al
--    modelo salen de aquí, no del cliente. Solo el backend escribe; el Aspirante lee lo suyo.
--    Los hilos sobre un Material personal se borran junto con ese PDF (lo hace el backend).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.maia_hilos (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    aspirante_id uuid NOT NULL REFERENCES public.aspirantes(id) ON DELETE CASCADE,
    tipo text NOT NULL CHECK (
        tipo IN (
            'entrevista_cierre', 'patron_fallo', 'punto_control', 'reactivo', 'tema',
            'ayuda_pantalla', 'material_personal'
        )
    ),
    referencia_id text CHECK (referencia_id IS NULL OR length(referencia_id) <= 80),
    turnos jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(turnos) = 'array'),
    creado_at timestamptz NOT NULL DEFAULT now(),
    actualizado_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS maia_hilos_aspirante_idx
    ON public.maia_hilos (aspirante_id, tipo, referencia_id);

ALTER TABLE public.maia_hilos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.maia_hilos FORCE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.maia_hilos FROM PUBLIC;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON TABLE public.maia_hilos FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON TABLE public.maia_hilos FROM authenticated;
        GRANT SELECT ON TABLE public.maia_hilos TO authenticated;
        DROP POLICY IF EXISTS maia_hilos_select_own ON public.maia_hilos;
        CREATE POLICY maia_hilos_select_own ON public.maia_hilos
            FOR SELECT TO authenticated
            USING (auth.uid() = aspirante_id AND public.is_email_whitelisted(auth.jwt() ->> 'email'));
    END IF;
END $$;
