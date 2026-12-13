-- 0015_revision_simulacros_maia_rls.sql
-- Migración aditiva e idempotente (revisión de código de tickets 12–15).
--   1. simulacros.errores_enviados_cuaderno: el resultado de un Simulacro cerrado se devuelve
--      tal cual al reenviarlo (finalizar es idempotente).

ALTER TABLE public.simulacros
    ADD COLUMN IF NOT EXISTS errores_enviados_cuaderno integer NOT NULL DEFAULT 0
        CHECK (errores_enviados_cuaderno >= 0);
