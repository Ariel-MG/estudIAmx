-- 0018_maia_contextos_acierto_y_ensenar.sql
-- Migración aditiva e idempotente (retro piloto #1: issues 04 y 05).
-- Amplía los tipos permitidos en `public.maia_hilos` para soportar dos nuevos
-- mini-hilos contextuales acotados de MaIA:
--   - `reactivo_acierto`: explicación del por qué y asociación tras un Intento correcto en Práctica (4 turnos).
--   - `ensenar_tema`: explicación activa (técnica Feynman) sobre un Tema con corrección guiada (5 turnos).

ALTER TABLE public.maia_hilos
    DROP CONSTRAINT IF EXISTS maia_hilos_tipo_check;

ALTER TABLE public.maia_hilos
    ADD CONSTRAINT maia_hilos_tipo_check CHECK (
        tipo IN (
            'entrevista_cierre',
            'patron_fallo',
            'punto_control',
            'reactivo',
            'reactivo_acierto',
            'tema',
            'ensenar_tema',
            'ayuda_pantalla',
            'material_personal'
        )
    );
