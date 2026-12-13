-- 0013_maia_uso_llm.sql
-- Migración aditiva: registro de gasto del proveedor LLM de respaldo (Gemini API) para
-- aplicar en servidor el tope mensual de MaIA. Sin datos del Aspirante ni contenido de
-- mensajes: solo proveedor, monto y fecha. Tabla exclusiva del backend (sin acceso anon/authenticated).

CREATE TABLE IF NOT EXISTS public.maia_uso_llm (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    proveedor text NOT NULL CHECK (length(proveedor) BETWEEN 1 AND 40),
    monto_usd numeric(12, 6) NOT NULL CHECK (monto_usd >= 0),
    liquidado boolean NOT NULL DEFAULT false,
    creado_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS maia_uso_llm_creado_at_idx ON public.maia_uso_llm (creado_at);

-- RLS sin políticas: solo el dueño de la tabla (backend) puede leer/escribir.
ALTER TABLE public.maia_uso_llm ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.maia_uso_llm FROM PUBLIC;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON TABLE public.maia_uso_llm FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON TABLE public.maia_uso_llm FROM authenticated;
    END IF;
END $$;
