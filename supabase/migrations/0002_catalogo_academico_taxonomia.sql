-- 0002_catalogo_academico_taxonomia.sql
-- Migración aditiva: catálogo académico configurable (Institución -> Área/División ->
-- Carrera -> Examen de admisión -> Secciones teóricas / Componentes prácticos)
-- y taxonomía canónica compartida (Materias, Temas y prerrequisitos acíclicos).

-- ---------------------------------------------------------------------------
-- 1. Catálogo institucional configurable
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.instituciones (
    id uuid PRIMARY KEY,
    slug text UNIQUE NOT NULL,
    nombre text NOT NULL,
    nombre_corto text NOT NULL,
    descripcion text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.areas_divisiones (
    id uuid PRIMARY KEY,
    institucion_id uuid NOT NULL REFERENCES public.instituciones(id) ON DELETE CASCADE,
    slug text NOT NULL,
    nombre text NOT NULL,
    descripcion text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (institucion_id, slug)
);

CREATE TABLE IF NOT EXISTS public.examenes_admision (
    id uuid PRIMARY KEY,
    institucion_id uuid NOT NULL REFERENCES public.instituciones(id) ON DELETE CASCADE,
    area_id uuid REFERENCES public.areas_divisiones(id) ON DELETE SET NULL,
    slug text UNIQUE NOT NULL,
    nombre text NOT NULL,
    num_incisos smallint NOT NULL CHECK (num_incisos BETWEEN 2 AND 10),
    duracion_minutos integer NOT NULL CHECK (duracion_minutos > 0),
    total_reactivos integer NOT NULL CHECK (total_reactivos >= 0),
    reglas_ponderacion jsonb NOT NULL DEFAULT '{"tipo": "aciertos_directos", "peso_examen": 1.0}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.carreras (
    id uuid PRIMARY KEY,
    area_id uuid NOT NULL REFERENCES public.areas_divisiones(id) ON DELETE CASCADE,
    examen_id uuid NOT NULL REFERENCES public.examenes_admision(id) ON DELETE RESTRICT,
    slug text NOT NULL,
    nombre text NOT NULL,
    nota_admision text,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (area_id, slug)
);

CREATE TABLE IF NOT EXISTS public.secciones_teoricas (
    id uuid PRIMARY KEY,
    examen_id uuid NOT NULL REFERENCES public.examenes_admision(id) ON DELETE CASCADE,
    nombre text NOT NULL,
    orden smallint NOT NULL CHECK (orden > 0),
    UNIQUE (examen_id, orden)
);

CREATE TABLE IF NOT EXISTS public.componentes_practicos (
    id uuid PRIMARY KEY,
    examen_id uuid NOT NULL REFERENCES public.examenes_admision(id) ON DELETE CASCADE,
    nombre text NOT NULL,
    descripcion text NOT NULL DEFAULT '',
    obligatorio boolean NOT NULL DEFAULT true,
    orden smallint NOT NULL DEFAULT 1 CHECK (orden > 0),
    UNIQUE (examen_id, nombre)
);

-- ---------------------------------------------------------------------------
-- 2. Taxonomía canónica compartida (Materias, Temas y prerrequisitos acíclicos)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.materias (
    id uuid PRIMARY KEY,
    slug text UNIQUE NOT NULL,
    nombre text NOT NULL,
    descripcion text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.temas (
    id uuid PRIMARY KEY,
    materia_id uuid NOT NULL REFERENCES public.materias(id) ON DELETE CASCADE,
    slug text NOT NULL,
    nombre text NOT NULL,
    orden smallint NOT NULL DEFAULT 1 CHECK (orden > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (materia_id, slug)
);

CREATE TABLE IF NOT EXISTS public.tema_prerrequisitos (
    tema_id uuid NOT NULL REFERENCES public.temas(id) ON DELETE CASCADE,
    prerrequisito_id uuid NOT NULL REFERENCES public.temas(id) ON DELETE CASCADE,
    PRIMARY KEY (tema_id, prerrequisito_id),
    CHECK (tema_id <> prerrequisito_id)
);

CREATE TABLE IF NOT EXISTS public.seccion_materias (
    seccion_id uuid NOT NULL REFERENCES public.secciones_teoricas(id) ON DELETE CASCADE,
    materia_id uuid NOT NULL REFERENCES public.materias(id) ON DELETE RESTRICT,
    num_reactivos integer NOT NULL CHECK (num_reactivos >= 0),
    peso_porcentaje numeric(5, 2) NOT NULL CHECK (peso_porcentaje >= 0 AND peso_porcentaje <= 100),
    PRIMARY KEY (seccion_id, materia_id)
);

-- Índices para consultas frecuentes del catálogo
CREATE INDEX IF NOT EXISTS idx_areas_institucion ON public.areas_divisiones (institucion_id);
CREATE INDEX IF NOT EXISTS idx_carreras_area ON public.carreras (area_id);
CREATE INDEX IF NOT EXISTS idx_secciones_examen ON public.secciones_teoricas (examen_id, orden);
CREATE INDEX IF NOT EXISTS idx_practicos_examen ON public.componentes_practicos (examen_id, orden);
CREATE INDEX IF NOT EXISTS idx_temas_materia ON public.temas (materia_id, orden);
CREATE INDEX IF NOT EXISTS idx_seccion_materias_materia ON public.seccion_materias (materia_id);

-- ---------------------------------------------------------------------------
-- 3. Trigger anti-ciclos y misma Materia para tema_prerrequisitos
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.validar_tema_prerrequisito()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    tema_materia uuid;
    prereq_materia uuid;
    hay_ciclo boolean;
BEGIN
    IF NEW.tema_id = NEW.prerrequisito_id THEN
        RAISE EXCEPTION 'Un tema no puede ser prerrequisito de sí mismo.'
            USING ERRCODE = 'check_violation';
    END IF;

    SELECT materia_id INTO tema_materia FROM public.temas WHERE id = NEW.tema_id;
    SELECT materia_id INTO prereq_materia FROM public.temas WHERE id = NEW.prerrequisito_id;

    IF tema_materia IS DISTINCT FROM prereq_materia THEN
        RAISE EXCEPTION 'El prerrequisito debe pertenecer a la misma Materia que el Tema.'
            USING ERRCODE = 'check_violation';
    END IF;

    WITH RECURSIVE cadena(nodo_id) AS (
        SELECT tp.prerrequisito_id
        FROM public.tema_prerrequisitos tp
        WHERE tp.tema_id = NEW.prerrequisito_id
        UNION
        SELECT tp.prerrequisito_id
        FROM public.tema_prerrequisitos tp
        INNER JOIN cadena c ON tp.tema_id = c.nodo_id
    )
    SELECT EXISTS (
        SELECT 1 FROM cadena WHERE nodo_id = NEW.tema_id
    ) INTO hay_ciclo;

    IF hay_ciclo THEN
        RAISE EXCEPTION 'Ciclo detectado en prerrequisitos de temas.'
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validar_tema_prerrequisito ON public.tema_prerrequisitos;
CREATE TRIGGER trg_validar_tema_prerrequisito
    BEFORE INSERT OR UPDATE ON public.tema_prerrequisitos
    FOR EACH ROW
    EXECUTE FUNCTION public.validar_tema_prerrequisito();

-- ---------------------------------------------------------------------------
-- 4. RLS de solo lectura para Aspirantes autenticados en lista blanca
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    tbl text;
    catalogo_tables text[] := ARRAY[
        'instituciones',
        'areas_divisiones',
        'examenes_admision',
        'carreras',
        'secciones_teoricas',
        'componentes_practicos',
        'materias',
        'temas',
        'tema_prerrequisitos',
        'seccion_materias'
    ];
BEGIN
    FOREACH tbl IN ARRAY catalogo_tables LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', tbl);
        EXECUTE format('ALTER TABLE public.%I FORCE ROW LEVEL SECURITY', tbl);
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC', tbl);

        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon', tbl);
        END IF;

        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM authenticated', tbl);
            EXECUTE format('GRANT SELECT ON TABLE public.%I TO authenticated', tbl);
            EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', tbl || '_select_authenticated', tbl);
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR SELECT TO authenticated USING (public.is_email_whitelisted(auth.jwt() ->> ''email''))',
                tbl || '_select_authenticated',
                tbl
            );
        END IF;
    END LOOP;
END $$;
