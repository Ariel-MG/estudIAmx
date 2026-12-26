-- 0017_guias_componentes_practicos_inbal.sql
-- Migración aditiva e idempotente: guía estructurada opcional para Componentes prácticos
-- y descripción opcional para Secciones teóricas, con contenido accionable para INBAL.

ALTER TABLE public.componentes_practicos
    ADD COLUMN IF NOT EXISTS guia_practica jsonb;

ALTER TABLE public.secciones_teoricas
    ADD COLUMN IF NOT EXISTS descripcion text;

-- ---------------------------------------------------------------------------
-- Seed idempotente de guías prácticas para los 3 Componentes prácticos de INBAL
-- ---------------------------------------------------------------------------
UPDATE public.componentes_practicos
SET guia_practica = jsonb_build_object(
    'entregable',
    'Carpeta con alrededor de 10 obras recientes (dibujo, pintura, escultura, grabado, fotografía o medios mixtos), ficha técnica por pieza, memoria descriptiva breve y semblanza personal.',
    'acciones_bloque',
    jsonb_build_array(
        'Revisa y selecciona 2 o 3 obras recientes que muestren variedad técnica y un hilo de interés propio.',
        'Fotografía o documenta cada obra con luz pareja y redacta su ficha técnica (título, año, técnica y medidas).',
        'Escribe o ajusta un párrafo de tu semblanza personal o memoria descriptiva explicando qué exploras en tu trabajo.'
    ),
    'criterios_basicos',
    jsonb_build_array(
        'Cada pieza incluye imagen nítida, ficha técnica completa y relación clara con tu proceso.',
        'Tu semblanza es concreta y personal: explica qué te interesa producir y por qué postulas a Artes Visuales.',
        'El conjunto tiene coherencia sin repetir el mismo ejercicio en todas las obras.'
    ),
    'nota_convocatoria',
    'Confirma en la convocatoria anual vigente del INBAL / ENPEG el número exacto de obras, formato de entrega (PDF o físico) y extensión de la semblanza.'
)
WHERE id = '60000000-0000-4000-8000-000000000001';

UPDATE public.componentes_practicos
SET guia_practica = jsonb_build_object(
    'entregable',
    'Ejercicios de taller en papel que demuestren observación del natural, proporción, claroscuro, estructura espacial y resolución plástica de una consigna.',
    'acciones_bloque',
    jsonb_build_array(
        'Calienta 5 minutos con trazos sueltos de contorno y líneas de dirección sobre papel.',
        'Haz un estudio del natural (objetos cotidianos, mano o rincón con luz dirigida) cuidando encaje, proporciones y ejes.',
        'Trabaja al menos 3 valores tonales claros (luz, medio tono y sombra proyectada) para construir volumen y composición.',
        'Al terminar, aléjate dos metros del dibujo y anota un ajuste concreto de proporción o contraste para la siguiente sesión.'
    ),
    'criterios_basicos',
    jsonb_build_array(
        'La composición ocupa bien el formato sin quedar recortada ni flotando sin intención.',
        'Las proporciones y la perspectiva son consistentes respecto al modelo observado.',
        'Se distinguen luces, sombras propias y sombras proyectadas con variedad de trazo.'
    ),
    'nota_convocatoria',
    'Verifica en la convocatoria anual vigente los materiales permitidos, formato de papel y duración de la prueba de taller práctico.'
)
WHERE id = '60000000-0000-4000-8000-000000000002';

UPDATE public.componentes_practicos
SET guia_practica = jsonb_build_object(
    'entregable',
    'Presentación oral de tu carpeta de trabajos, defensa de tus decisiones estéticas y comentario crítico sobre lecturas o referentes artísticos de la guía anual.',
    'acciones_bloque',
    jsonb_build_array(
        'Elige 2 obras de tu portafolio y practica en voz alta (2 minutos cada una) qué problema plástico resolviste y por qué elegiste esa técnica.',
        'Lee un texto o referente de teoría o historia del arte y anota su tesis principal junto con un vínculo a tu propia obra.',
        'Ensaya respuestas directas a preguntas frecuentes del comité: referentes que estudias, procesos que quieres aprender y cómo se conecta tu carpeta.'
    ),
    'criterios_basicos',
    jsonb_build_array(
        'Explicas tus decisiones formales y conceptuales con vocabulario preciso, sin recitar un guion de memoria.',
        'Conectas tus referentes y lecturas críticas con ejemplos concretos de tu portafolio.',
        'Escuchas la pregunta del comité y respondes de forma breve, honesta y fundamentada.'
    ),
    'nota_convocatoria',
    'Revisa en la convocatoria anual vigente la bibliografía sugerida, la modalidad (presencial o en línea) y la duración de la entrevista.'
)
WHERE id = '60000000-0000-4000-8000-000000000003';

-- ---------------------------------------------------------------------------
-- Nota aclaratoria para Etapa III (Teórica): Historia y Teoría del Arte (INBAL)
-- ---------------------------------------------------------------------------
UPDATE public.secciones_teoricas
SET descripcion = 'Evalúa análisis crítico, historia del arte y lecturas específicas de la convocatoria anual vigente; por eso no tiene un banco fijo de reactivos de opción múltiple. Prepárala leyendo la bibliografía oficial, tomando notas comparativas y relacionando los textos con tu portafolio.'
WHERE id = '50000000-0000-4000-8000-000000000011';
