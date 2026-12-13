-- 0003_seed_catalogo_oficial_mvp.sql
-- Seed idempotente del catálogo oficial MVP verificado (UNAM, IPN, UAM, INBAL)
-- y taxonomía canónica compartida de Materias y Temas con prerrequisitos acíclicos.

-- ---------------------------------------------------------------------------
-- 1. Instituciones
-- ---------------------------------------------------------------------------
INSERT INTO public.instituciones (id, slug, nombre, nombre_corto, descripcion)
VALUES
    ('10000000-0000-4000-8000-000000000001', 'unam', 'Universidad Nacional Autónoma de México', 'UNAM', 'Concurso de Selección a Licenciatura (DGAE): 120 reactivos, 4 incisos, 3 horas.'),
    ('10000000-0000-4000-8000-000000000002', 'ipn', 'Instituto Politécnico Nacional', 'IPN', 'Admisión Nivel Superior (DES): 140 reactivos, 4 incisos, 3 horas.'),
    ('10000000-0000-4000-8000-000000000003', 'uam', 'Universidad Autónoma Metropolitana', 'UAM', 'Examen de Selección a Licenciatura: 80 reactivos en línea, 5 incisos, 2 horas, ponderación 70/30.'),
    ('10000000-0000-4000-8000-000000000004', 'inbal', 'Instituto Nacional de Bellas Artes y Literatura', 'INBAL', 'Proceso multietapa de ingreso artístico (ENPEG "La Esmeralda"): etapa teórica + portafolio, taller práctico y entrevista.')
ON CONFLICT (id) DO UPDATE SET
    slug = EXCLUDED.slug,
    nombre = EXCLUDED.nombre,
    nombre_corto = EXCLUDED.nombre_corto,
    descripcion = EXCLUDED.descripcion;

-- ---------------------------------------------------------------------------
-- 2. Áreas / Divisiones
-- ---------------------------------------------------------------------------
INSERT INTO public.areas_divisiones (id, institucion_id, slug, nombre, descripcion)
VALUES
    -- UNAM (4 áreas)
    ('20000000-0000-4000-8000-000000000001', '10000000-0000-4000-8000-000000000001', 'area-1', 'Área 1: Ciencias Físico-Matemáticas y de las Ingenierías', 'Ingenierías, Arquitectura y Diseño Industrial en UNAM (9 materias, 120 reactivos).'),
    ('20000000-0000-4000-8000-000000000002', '10000000-0000-4000-8000-000000000001', 'area-2', 'Área 2: Ciencias Biológicas, Químicas y de la Salud', 'Medicina, Biología, Química y Ciencias de la Salud (9 materias, 120 reactivos).'),
    ('20000000-0000-4000-8000-000000000003', '10000000-0000-4000-8000-000000000001', 'area-3', 'Área 3: Ciencias Sociales', 'Derecho, Economía, Ciencias Políticas y Administración (9 materias, 120 reactivos).'),
    ('20000000-0000-4000-8000-000000000004', '10000000-0000-4000-8000-000000000001', 'area-4', 'Área 4: Humanidades y de las Artes', 'Artes Visuales, Diseño y Comunicación Visual y Humanidades (10 materias incluyendo Filosofía, 120 reactivos).'),
    -- IPN (3 áreas)
    ('20000000-0000-4000-8000-000000000005', '10000000-0000-4000-8000-000000000002', 'area-1-iycfm', 'Área 1: Ingeniería y Ciencias Físico-Matemáticas (IyCFM)', 'Ingenierías del IPN incluyendo Ingeniería Bioquímica en ENCB (8 asignaturas, 140 reactivos).'),
    ('20000000-0000-4000-8000-000000000006', '10000000-0000-4000-8000-000000000002', 'area-2-cmb', 'Área 2: Ciencias Médico-Biológicas (CMB)', 'Carreras de salud y biológicas del IPN (8 asignaturas, 140 reactivos).'),
    ('20000000-0000-4000-8000-000000000007', '10000000-0000-4000-8000-000000000002', 'area-3-csa', 'Área 3: Ciencias Sociales y Administrativas (CSA)', 'Administración, Contaduría y Relaciones Comerciales del IPN (8 asignaturas, 140 reactivos).'),
    -- UAM (División CAD)
    ('20000000-0000-4000-8000-000000000008', '10000000-0000-4000-8000-000000000003', 'division-cad', 'División de Ciencias y Artes para el Diseño (CAD)', 'Diseño Industrial, Arquitectura, Diseño de la Comunicación Gráfica y Planeación Territorial.'),
    -- INBAL (ENPEG La Esmeralda)
    ('20000000-0000-4000-8000-000000000009', '10000000-0000-4000-8000-000000000004', 'enpeg-la-esmeralda', 'ENPEG "La Esmeralda"', 'Escuela Nacional de Pintura, Escultura y Grabado (SGEIA / INBAL).')
ON CONFLICT (id) DO UPDATE SET
    slug = EXCLUDED.slug,
    nombre = EXCLUDED.nombre,
    descripcion = EXCLUDED.descripcion;

-- ---------------------------------------------------------------------------
-- 3. Exámenes de admisión (parámetros configurables + JSONB de ponderación)
-- ---------------------------------------------------------------------------
INSERT INTO public.examenes_admision
    (id, institucion_id, area_id, slug, nombre, num_incisos, duracion_minutos, total_reactivos, reglas_ponderacion)
VALUES
    ('30000000-0000-4000-8000-000000000001', '10000000-0000-4000-8000-000000000001', '20000000-0000-4000-8000-000000000001', 'unam-area-1', 'Examen de Selección UNAM — Área 1', 4, 180, 120, '{"tipo": "aciertos_directos", "peso_examen": 1.0, "penalizacion_error": 0, "navegacion": "libre"}'::jsonb),
    ('30000000-0000-4000-8000-000000000002', '10000000-0000-4000-8000-000000000001', '20000000-0000-4000-8000-000000000002', 'unam-area-2', 'Examen de Selección UNAM — Área 2', 4, 180, 120, '{"tipo": "aciertos_directos", "peso_examen": 1.0, "penalizacion_error": 0, "navegacion": "libre"}'::jsonb),
    ('30000000-0000-4000-8000-000000000003', '10000000-0000-4000-8000-000000000001', '20000000-0000-4000-8000-000000000003', 'unam-area-3', 'Examen de Selección UNAM — Área 3', 4, 180, 120, '{"tipo": "aciertos_directos", "peso_examen": 1.0, "penalizacion_error": 0, "navegacion": "libre"}'::jsonb),
    ('30000000-0000-4000-8000-000000000004', '10000000-0000-4000-8000-000000000001', '20000000-0000-4000-8000-000000000004', 'unam-area-4', 'Examen de Selección UNAM — Área 4', 4, 180, 120, '{"tipo": "aciertos_directos", "peso_examen": 1.0, "penalizacion_error": 0, "navegacion": "libre"}'::jsonb),
    ('30000000-0000-4000-8000-000000000005', '10000000-0000-4000-8000-000000000002', '20000000-0000-4000-8000-000000000005', 'ipn-area-1', 'Examen de Admisión IPN — Área 1 (IyCFM)', 4, 180, 140, '{"tipo": "aciertos_directos", "peso_examen": 1.0, "penalizacion_error": 0, "navegacion": "libre"}'::jsonb),
    ('30000000-0000-4000-8000-000000000006', '10000000-0000-4000-8000-000000000002', '20000000-0000-4000-8000-000000000006', 'ipn-area-2', 'Examen de Admisión IPN — Área 2 (CMB)', 4, 180, 140, '{"tipo": "aciertos_directos", "peso_examen": 1.0, "penalizacion_error": 0, "navegacion": "libre"}'::jsonb),
    ('30000000-0000-4000-8000-000000000007', '10000000-0000-4000-8000-000000000002', '20000000-0000-4000-8000-000000000007', 'ipn-area-3', 'Examen de Admisión IPN — Área 3 (CSA)', 4, 180, 140, '{"tipo": "aciertos_directos", "peso_examen": 1.0, "penalizacion_error": 0, "navegacion": "libre"}'::jsonb),
    ('30000000-0000-4000-8000-000000000008', '10000000-0000-4000-8000-000000000003', '20000000-0000-4000-8000-000000000008', 'uam-cad', 'Examen de Selección UAM — División CAD', 5, 120, 80, '{"tipo": "ponderado_bachillerato", "peso_examen": 0.70, "peso_promedio": 0.30, "promedio_minimo": 7.0, "navegacion": "secuencial"}'::jsonb),
    ('30000000-0000-4000-8000-000000000009', '10000000-0000-4000-8000-000000000004', '20000000-0000-4000-8000-000000000009', 'inbal-esmeralda-av', 'Concurso de Selección INBAL — ENPEG Artes Visuales', 4, 180, 90, '{"tipo": "etapas_eliminatorias", "peso_examen": 1.0, "requiere_componentes_practicos": true}'::jsonb)
ON CONFLICT (id) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    num_incisos = EXCLUDED.num_incisos,
    duracion_minutos = EXCLUDED.duracion_minutos,
    total_reactivos = EXCLUDED.total_reactivos,
    reglas_ponderacion = EXCLUDED.reglas_ponderacion;

-- ---------------------------------------------------------------------------
-- 4. Carreras
-- ---------------------------------------------------------------------------
INSERT INTO public.carreras (id, area_id, examen_id, slug, nombre, nota_admision)
VALUES
    -- UNAM Área 4
    ('40000000-0000-4000-8000-000000000001', '20000000-0000-4000-8000-000000000004', '30000000-0000-4000-8000-000000000004', 'artes-visuales', 'Artes Visuales', 'Impartida en FAD (Xochimilco / Taxco). Ingreso directo por aciertos en Área 4.'),
    ('40000000-0000-4000-8000-000000000002', '20000000-0000-4000-8000-000000000004', '30000000-0000-4000-8000-000000000004', 'diseno-y-comunicacion-visual', 'Diseño y Comunicación Visual', 'Impartida en FAD y FES Cuautitlán. Ingreso directo por aciertos en Área 4.'),
    ('40000000-0000-4000-8000-000000000003', '20000000-0000-4000-8000-000000000004', '30000000-0000-4000-8000-000000000004', 'filosofia', 'Filosofía', NULL),
    -- UNAM Área 1
    ('40000000-0000-4000-8000-000000000004', '20000000-0000-4000-8000-000000000001', '30000000-0000-4000-8000-000000000001', 'diseno-industrial', 'Diseño Industrial', 'En UNAM pertenece oficialmente a Área 1 (ingreso directo en FES Aragón; ingreso indirecto en CIDI tras cursar primer año en carrera base como Arquitectura).'),
    ('40000000-0000-4000-8000-000000000005', '20000000-0000-4000-8000-000000000001', '30000000-0000-4000-8000-000000000001', 'arquitectura', 'Arquitectura', NULL),
    -- UNAM Área 2 y Área 3
    ('40000000-0000-4000-8000-000000000006', '20000000-0000-4000-8000-000000000002', '30000000-0000-4000-8000-000000000002', 'biologia', 'Biología', NULL),
    ('40000000-0000-4000-8000-000000000007', '20000000-0000-4000-8000-000000000003', '30000000-0000-4000-8000-000000000003', 'derecho', 'Derecho', NULL),
    -- IPN Área 1, 2, 3
    ('40000000-0000-4000-8000-000000000008', '20000000-0000-4000-8000-000000000005', '30000000-0000-4000-8000-000000000005', 'ingenieria-bioquimica', 'Ingeniería Bioquímica', 'Se imparte en la ENCB pero pertenece oficialmente a Área 1 (IyCFM) en el examen de admisión del IPN.'),
    ('40000000-0000-4000-8000-000000000009', '20000000-0000-4000-8000-000000000005', '30000000-0000-4000-8000-000000000005', 'ingenieria-en-sistemas-computacionales', 'Ingeniería en Sistemas Computacionales', NULL),
    ('40000000-0000-4000-8000-000000000010', '20000000-0000-4000-8000-000000000006', '30000000-0000-4000-8000-000000000006', 'quimico-bacteriologo-parasitologo', 'Químico Bacteriólogo Parasitólogo', NULL),
    ('40000000-0000-4000-8000-000000000011', '20000000-0000-4000-8000-000000000007', '30000000-0000-4000-8000-000000000007', 'relaciones-comerciales', 'Relaciones Comerciales', NULL),
    -- UAM División CAD
    ('40000000-0000-4000-8000-000000000012', '20000000-0000-4000-8000-000000000008', '30000000-0000-4000-8000-000000000008', 'diseno-industrial', 'Diseño Industrial', 'Ponderación oficial: 70% examen de selección + 30% promedio de bachillerato (mínimo 7.0). Sin prueba práctica presencial.'),
    ('40000000-0000-4000-8000-000000000013', '20000000-0000-4000-8000-000000000008', '30000000-0000-4000-8000-000000000008', 'arquitectura', 'Arquitectura', 'Ponderación oficial: 70% examen de selección + 30% promedio de bachillerato (mínimo 7.0).'),
    ('40000000-0000-4000-8000-000000000014', '20000000-0000-4000-8000-000000000008', '30000000-0000-4000-8000-000000000008', 'diseno-de-la-comunicacion-grafica', 'Diseño de la Comunicación Gráfica', 'Ponderación oficial: 70% examen de selección + 30% promedio de bachillerato (mínimo 7.0).'),
    ('40000000-0000-4000-8000-000000000015', '20000000-0000-4000-8000-000000000008', '30000000-0000-4000-8000-000000000008', 'planeacion-territorial', 'Planeación Territorial', 'Ponderación oficial: 70% examen de selección + 30% promedio de bachillerato (mínimo 7.0).'),
    -- INBAL ENPEG La Esmeralda
    ('40000000-0000-4000-8000-000000000016', '20000000-0000-4000-8000-000000000009', '30000000-0000-4000-8000-000000000009', 'artes-visuales', 'Licenciatura en Artes Visuales', 'Proceso por etapas eliminatorias: examen teórico inicial + carpeta de trabajos, taller práctico de dibujo/composición y entrevista ante comité.')
ON CONFLICT (id) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    nota_admision = EXCLUDED.nota_admision;

-- ---------------------------------------------------------------------------
-- 5. Secciones teóricas y Componentes prácticos
-- ---------------------------------------------------------------------------
INSERT INTO public.secciones_teoricas (id, examen_id, nombre, orden)
VALUES
    ('50000000-0000-4000-8000-000000000001', '30000000-0000-4000-8000-000000000001', 'Examen General UNAM Área 1', 1),
    ('50000000-0000-4000-8000-000000000002', '30000000-0000-4000-8000-000000000002', 'Examen General UNAM Área 2', 1),
    ('50000000-0000-4000-8000-000000000003', '30000000-0000-4000-8000-000000000003', 'Examen General UNAM Área 3', 1),
    ('50000000-0000-4000-8000-000000000004', '30000000-0000-4000-8000-000000000004', 'Examen General UNAM Área 4', 1),
    ('50000000-0000-4000-8000-000000000005', '30000000-0000-4000-8000-000000000005', 'Examen General IPN Área 1 (IyCFM)', 1),
    ('50000000-0000-4000-8000-000000000006', '30000000-0000-4000-8000-000000000006', 'Examen General IPN Área 2 (CMB)', 1),
    ('50000000-0000-4000-8000-000000000007', '30000000-0000-4000-8000-000000000007', 'Examen General IPN Área 3 (CSA)', 1),
    ('50000000-0000-4000-8000-000000000008', '30000000-0000-4000-8000-000000000008', 'Prueba de Aptitudes (Común)', 1),
    ('50000000-0000-4000-8000-000000000009', '30000000-0000-4000-8000-000000000008', 'Conocimientos Específicos CAD', 2),
    ('50000000-0000-4000-8000-000000000010', '30000000-0000-4000-8000-000000000009', 'Etapa I: Conocimientos Generales', 1),
    ('50000000-0000-4000-8000-000000000011', '30000000-0000-4000-8000-000000000009', 'Etapa III (Teórica): Historia y Teoría del Arte', 2)
ON CONFLICT (id) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    orden = EXCLUDED.orden;

INSERT INTO public.componentes_practicos (id, examen_id, nombre, descripcion, obligatorio, orden)
VALUES
    ('60000000-0000-4000-8000-000000000001', '30000000-0000-4000-8000-000000000009', 'Carpeta de trabajos (Portafolio) y semblanza personal', 'Selección de ~10 obras recientes (dibujo, pintura, escultura, grabado, fotografía o medios mixtos) con ficha técnica, memoria descriptiva y semblanza.', true, 1),
    ('60000000-0000-4000-8000-000000000002', '30000000-0000-4000-8000-000000000009', 'Taller práctico de dibujo y composición', 'Prueba práctica de observación, proporción, claroscuro, estructura y resolución de problemas plásticos/conceptuales.', true, 2),
    ('60000000-0000-4000-8000-000000000003', '30000000-0000-4000-8000-000000000009', 'Entrevista y defensa conceptual ante comité', 'Defensa oral del portafolio, decisiones estéticas y discusión de lecturas críticas de la guía anual.', true, 3)
ON CONFLICT (id) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    descripcion = EXCLUDED.descripcion,
    obligatorio = EXCLUDED.obligatorio,
    orden = EXCLUDED.orden;

-- ---------------------------------------------------------------------------
-- 6. Materias canónicas compartidas entre exámenes
-- ---------------------------------------------------------------------------
INSERT INTO public.materias (id, slug, nombre, descripcion)
VALUES
    ('70000000-0000-4000-8000-000000000001', 'matematicas', 'Matemáticas', 'Aritmética, álgebra, geometría, trigonometría, geometría analítica y cálculo.'),
    ('70000000-0000-4000-8000-000000000002', 'espanol', 'Español', 'Gramática, ortografía, redacción y comprensión lectora.'),
    ('70000000-0000-4000-8000-000000000003', 'fisica', 'Física', 'Cinemática, dinámica, estática, energía, ondas y electricidad.'),
    ('70000000-0000-4000-8000-000000000004', 'quimica', 'Química', 'Estructura atómica, enlace químico, estequiometría y química orgánica.'),
    ('70000000-0000-4000-8000-000000000005', 'biologia', 'Biología', 'Célula, metabolismo, genética, evolución y ecología.'),
    ('70000000-0000-4000-8000-000000000006', 'historia-universal', 'Historia Universal', 'Procesos históricos globales de la Edad Moderna al mundo contemporáneo.'),
    ('70000000-0000-4000-8000-000000000007', 'historia-de-mexico', 'Historia de México', 'Mesoamérica, Colonia, Independencia, Reforma, Revolución y México contemporáneo.'),
    ('70000000-0000-4000-8000-000000000008', 'literatura', 'Literatura', 'Géneros literarios, corrientes y análisis de textos literarios.'),
    ('70000000-0000-4000-8000-000000000009', 'geografia', 'Geografía', 'Geografía física, humana y económica de México y el mundo.'),
    ('70000000-0000-4000-8000-000000000010', 'filosofia', 'Filosofía', 'Lógica, ética, estética y corrientes filosóficas (exclusiva de UNAM Área 4).'),
    ('70000000-0000-4000-8000-000000000011', 'competencia-escrita', 'Competencia Escrita', 'Redacción, cohesión, sintaxis y normativa del español.'),
    ('70000000-0000-4000-8000-000000000012', 'competencia-lectora', 'Competencia Lectora', 'Comprensión inferencial, análisis crítico y síntesis de textos.'),
    ('70000000-0000-4000-8000-000000000013', 'ingles', 'Inglés', 'Comprensión lectora de textos académicos en inglés.'),
    ('70000000-0000-4000-8000-000000000014', 'razonamiento-verbal', 'Razonamiento Verbal', 'Analogías, análisis semántico y comprensión verbal.'),
    ('70000000-0000-4000-8000-000000000015', 'razonamiento-matematico', 'Razonamiento Matemático', 'Series, lógica simbólica, proporciones y pensamiento abstracto-espacial.'),
    ('70000000-0000-4000-8000-000000000016', 'historia-del-arte', 'Historia del Arte y la Arquitectura', 'Arte universal, arte en México, teoría estética y análisis visual.'),
    ('70000000-0000-4000-8000-000000000017', 'dibujo-y-modelado', 'Dibujo y Modelado', 'Perspectiva, vistas ortogonales, escalas, composición y volumen.')
ON CONFLICT (id) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    descripcion = EXCLUDED.descripcion;

-- ---------------------------------------------------------------------------
-- 7. Distribución oficial de reactivos por sección (seccion_materias)
-- ---------------------------------------------------------------------------
INSERT INTO public.seccion_materias (seccion_id, materia_id, num_reactivos, peso_porcentaje)
VALUES
    -- UNAM Área 4 (10 materias, 120 reactivos)
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000001', 22, 18.33),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000002', 18, 15.00),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000010', 10, 8.33),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000003', 10, 8.33),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000004', 10, 8.33),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000005', 10, 8.33),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000006', 10, 8.33),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000007', 10, 8.34),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000008', 10, 8.34),
    ('50000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000009', 10, 8.34),
    -- UNAM Área 1 (9 materias, 120 reactivos)
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000001', 26, 21.67),
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000002', 18, 15.00),
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000003', 16, 13.33),
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000004', 10, 8.33),
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000005', 10, 8.33),
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000006', 10, 8.33),
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000007', 10, 8.33),
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000008', 10, 8.34),
    ('50000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000009', 10, 8.34),
    -- UNAM Área 2 (9 materias, 120 reactivos)
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000001', 24, 20.00),
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000002', 18, 15.00),
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000003', 12, 10.00),
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000004', 13, 10.83),
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000005', 13, 10.83),
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000006', 10, 8.33),
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000007', 10, 8.33),
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000008', 10, 8.34),
    ('50000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000009', 10, 8.34),
    -- UNAM Área 3 (9 materias, 120 reactivos)
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000001', 24, 20.00),
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000002', 18, 15.00),
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000003', 10, 8.33),
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000004', 10, 8.33),
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000005', 10, 8.33),
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000006', 14, 11.67),
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000007', 14, 11.67),
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000008', 10, 8.33),
    ('50000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000009', 10, 8.34),
    -- IPN Área 1 IyCFM (8 asignaturas, 140 reactivos)
    ('50000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000001', 37, 26.43),
    ('50000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000011', 20, 14.29),
    ('50000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000012', 20, 14.29),
    ('50000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000003', 17, 12.14),
    ('50000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000004', 17, 12.14),
    ('50000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000007', 10, 7.14),
    ('50000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000013', 10, 7.14),
    ('50000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000005', 9, 6.43),
    -- IPN Área 2 CMB (8 asignaturas, 140 reactivos)
    ('50000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000001', 33, 23.57),
    ('50000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000011', 20, 14.29),
    ('50000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000012', 20, 14.29),
    ('50000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000003', 13, 9.29),
    ('50000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000004', 17, 12.14),
    ('50000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000007', 10, 7.14),
    ('50000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000013', 10, 7.14),
    ('50000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000005', 17, 12.14),
    -- IPN Área 3 CSA (8 asignaturas, 140 reactivos)
    ('50000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000001', 35, 25.00),
    ('50000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000011', 25, 17.86),
    ('50000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000012', 20, 14.29),
    ('50000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000003', 10, 7.14),
    ('50000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000004', 10, 7.14),
    ('50000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000007', 20, 14.29),
    ('50000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000013', 10, 7.14),
    ('50000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000005', 10, 7.14),
    -- UAM CAD: Sección 1 Aptitudes (40 reactivos) + Sección 2 Conocimientos Específicos (40 reactivos) = 80
    ('50000000-0000-4000-8000-000000000008', '70000000-0000-4000-8000-000000000014', 20, 25.00),
    ('50000000-0000-4000-8000-000000000008', '70000000-0000-4000-8000-000000000015', 20, 25.00),
    ('50000000-0000-4000-8000-000000000009', '70000000-0000-4000-8000-000000000001', 12, 15.00),
    ('50000000-0000-4000-8000-000000000009', '70000000-0000-4000-8000-000000000003', 8, 10.00),
    ('50000000-0000-4000-8000-000000000009', '70000000-0000-4000-8000-000000000016', 10, 12.50),
    ('50000000-0000-4000-8000-000000000009', '70000000-0000-4000-8000-000000000017', 10, 12.50),
    -- INBAL ENPEG La Esmeralda (Etapa I teórica + Etapa III análisis crítico)
    ('50000000-0000-4000-8000-000000000010', '70000000-0000-4000-8000-000000000012', 30, 33.33),
    ('50000000-0000-4000-8000-000000000010', '70000000-0000-4000-8000-000000000011', 30, 33.33),
    ('50000000-0000-4000-8000-000000000010', '70000000-0000-4000-8000-000000000001', 30, 33.34),
    ('50000000-0000-4000-8000-000000000011', '70000000-0000-4000-8000-000000000016', 0, 0.00)
ON CONFLICT (seccion_id, materia_id) DO UPDATE SET
    num_reactivos = EXCLUDED.num_reactivos,
    peso_porcentaje = EXCLUDED.peso_porcentaje;

-- ---------------------------------------------------------------------------
-- 8. Temas canónicos y prerrequisitos acíclicos
-- ---------------------------------------------------------------------------
INSERT INTO public.temas (id, materia_id, slug, nombre, orden)
VALUES
    -- Matemáticas
    ('80000000-0000-4000-8000-000000000001', '70000000-0000-4000-8000-000000000001', 'aritmetica-algebra-basica', 'Aritmética y álgebra básica', 1),
    ('80000000-0000-4000-8000-000000000002', '70000000-0000-4000-8000-000000000001', 'ecuaciones-y-funciones', 'Ecuaciones, desigualdades y funciones', 2),
    ('80000000-0000-4000-8000-000000000003', '70000000-0000-4000-8000-000000000001', 'geometria-y-trigonometria', 'Geometría euclidiana y trigonometría', 3),
    ('80000000-0000-4000-8000-000000000004', '70000000-0000-4000-8000-000000000001', 'geometria-analitica', 'Geometría analítica (recta y cónicas)', 4),
    ('80000000-0000-4000-8000-000000000005', '70000000-0000-4000-8000-000000000001', 'calculo-diferencial-integral', 'Cálculo diferencial e integral', 5),
    -- Física
    ('80000000-0000-4000-8000-000000000006', '70000000-0000-4000-8000-000000000003', 'cinematica', 'Cinemática y vectores', 1),
    ('80000000-0000-4000-8000-000000000007', '70000000-0000-4000-8000-000000000003', 'dinamica-leyes-newton', 'Dinámica y leyes de Newton', 2),
    ('80000000-0000-4000-8000-000000000008', '70000000-0000-4000-8000-000000000003', 'trabajo-energia-estatica', 'Trabajo, energía y estática', 3),
    -- Química
    ('80000000-0000-4000-8000-000000000009', '70000000-0000-4000-8000-000000000004', 'estructura-atomica-enlace', 'Estructura atómica y enlace químico', 1),
    ('80000000-0000-4000-8000-000000000010', '70000000-0000-4000-8000-000000000004', 'estequiometria-reacciones', 'Estequiometría y reacciones químicas', 2),
    ('80000000-0000-4000-8000-000000000011', '70000000-0000-4000-8000-000000000004', 'quimica-organica', 'Química orgánica y grupos funcionales', 3),
    -- Historia del Arte y la Arquitectura
    ('80000000-0000-4000-8000-000000000012', '70000000-0000-4000-8000-000000000016', 'arte-clasico-y-prehispanico', 'Arte clásico, medieval y mesoamericano', 1),
    ('80000000-0000-4000-8000-000000000013', '70000000-0000-4000-8000-000000000016', 'renacimiento-barroco-colonial', 'Renacimiento, Barroco y arte novohispano', 2),
    ('80000000-0000-4000-8000-000000000014', '70000000-0000-4000-8000-000000000016', 'arte-moderno-contemporaneo', 'Vanguardias, arte contemporáneo y semiótica visual', 3),
    -- Dibujo y Modelado
    ('80000000-0000-4000-8000-000000000015', '70000000-0000-4000-8000-000000000017', 'geometria-plana-escalas', 'Geometría plana, tipos de línea y escalas', 1),
    ('80000000-0000-4000-8000-000000000016', '70000000-0000-4000-8000-000000000017', 'perspectiva-vistas-volumen', 'Perspectiva, vistas ortogonales y volumen', 2),
    -- Filosofía
    ('80000000-0000-4000-8000-000000000017', '70000000-0000-4000-8000-000000000010', 'logica-y-argumentacion', 'Lógica, falacias y argumentación', 1),
    ('80000000-0000-4000-8000-000000000018', '70000000-0000-4000-8000-000000000010', 'estetica-y-etica', 'Estética, ética y problemas del conocimiento', 2)
ON CONFLICT (id) DO UPDATE SET
    nombre = EXCLUDED.nombre,
    orden = EXCLUDED.orden;

INSERT INTO public.tema_prerrequisitos (tema_id, prerrequisito_id)
VALUES
    -- Matemáticas: aritmética -> ecuaciones -> geometría/trig -> analítica -> cálculo
    ('80000000-0000-4000-8000-000000000002', '80000000-0000-4000-8000-000000000001'),
    ('80000000-0000-4000-8000-000000000003', '80000000-0000-4000-8000-000000000002'),
    ('80000000-0000-4000-8000-000000000004', '80000000-0000-4000-8000-000000000003'),
    ('80000000-0000-4000-8000-000000000005', '80000000-0000-4000-8000-000000000004'),
    -- Física: cinemática -> dinámica -> trabajo/energía
    ('80000000-0000-4000-8000-000000000007', '80000000-0000-4000-8000-000000000006'),
    ('80000000-0000-4000-8000-000000000008', '80000000-0000-4000-8000-000000000007'),
    -- Química: estructura -> estequiometría -> orgánica
    ('80000000-0000-4000-8000-000000000010', '80000000-0000-4000-8000-000000000009'),
    ('80000000-0000-4000-8000-000000000011', '80000000-0000-4000-8000-000000000010'),
    -- Historia del Arte: clásico -> renacimiento -> moderno
    ('80000000-0000-4000-8000-000000000013', '80000000-0000-4000-8000-000000000012'),
    ('80000000-0000-4000-8000-000000000014', '80000000-0000-4000-8000-000000000013'),
    -- Dibujo y Modelado: plana -> perspectiva/volumen
    ('80000000-0000-4000-8000-000000000016', '80000000-0000-4000-8000-000000000015')
ON CONFLICT (tema_id, prerrequisito_id) DO NOTHING;
