import { vi } from 'vitest';
import { ApiClient, AspirantePerfil, AuthClient, AuthSession } from '../types/auth';
import { EntrevistaUpdatePayload } from '../types/entrevista';

export function createMockAuthClient(initialSession: AuthSession | null = null): AuthClient {
  let currentSession = initialSession;
  const listeners = new Set<(session: AuthSession | null) => void>();

  return {
    getSession: vi.fn(async () => currentSession),
    signInWithPassword: vi.fn(async (email: string) => {
      currentSession = { accessToken: 'valid-token', email };
      return currentSession;
    }),
    signOut: vi.fn(async () => {
      currentSession = null;
      listeners.forEach((cb) => cb(null));
    }),
    updatePassword: vi.fn(async () => {
      currentSession = { ...(currentSession as AuthSession), debeDefinirPassword: false };
      return currentSession;
    }),
    onAuthStateChange: vi.fn((cb) => {
      listeners.add(cb);
      return () => {
        listeners.delete(cb);
      };
    }),
  };
}

export function createMockApiClient(overrides: Partial<ApiClient> = {}): ApiClient {
  const defaultProfile: AspirantePerfil = {
    aspirante_id: 'asp-mafer',
    email: 'mafer@estudiamx.test',
    nombre: 'Mafer',
    tema_preferido: 'claro',
    rol: 'aspirante',
  };

  return {
    getMe: vi.fn(async () => defaultProfile),
    updateTheme: vi.fn(async (_token, tema) => ({
      ...defaultProfile,
      tema_preferido: tema,
    })),
    getInstituciones: vi.fn(async () => [
      {
        id: 'inst-unam',
        slug: 'unam',
        nombre: 'Universidad Nacional Autónoma de México',
        nombre_corto: 'UNAM',
        descripcion: 'Pase reglamentado y examen de selección.',
      },
      {
        id: 'inst-uam',
        slug: 'uam',
        nombre: 'Universidad Autónoma Metropolitana',
        nombre_corto: 'UAM',
        descripcion: 'Examen por división con ponderación de promedio.',
      },
      {
        id: 'inst-inbal',
        slug: 'inbal',
        nombre: 'Instituto Nacional de Bellas Artes y Literatura',
        nombre_corto: 'INBAL',
        descripcion: 'Evaluación teórica y componentes prácticos.',
      },
    ]),
    getAreas: vi.fn(async (_token, institucionId) => {
      if (institucionId === 'inst-uam') {
        return [
          {
            id: 'area-cad',
            institucion_id: 'inst-uam',
            slug: 'cad',
            nombre: 'División CAD',
            descripcion: 'Ciencias y Artes para el Diseño',
          },
        ];
      }
      if (institucionId === 'inst-inbal') {
        return [
          {
            id: 'area-esmeralda',
            institucion_id: 'inst-inbal',
            slug: 'esmeralda',
            nombre: 'ENPEG La Esmeralda',
            descripcion: 'Artes Visuales',
          },
        ];
      }
      return [
        {
          id: 'area-4',
          institucion_id: 'inst-unam',
          slug: 'area-4',
          nombre: 'Área 4: Humanidades y Artes',
          descripcion: 'Artes y Diseño',
        },
      ];
    }),
    getCarreras: vi.fn(async (_token, areaId) => {
      if (areaId === 'area-cad') {
        return [
          {
            id: 'car-uam-di',
            area_id: 'area-cad',
            slug: 'diseno-industrial',
            nombre: 'Diseño Industrial (UAM)',
            examen_id: 'ex-uam-cad',
            nota_admision: null,
          },
        ];
      }
      if (areaId === 'area-esmeralda') {
        return [
          {
            id: 'car-inbal-av',
            area_id: 'area-esmeralda',
            slug: 'artes-visuales',
            nombre: 'Artes Visuales (INBAL)',
            examen_id: 'ex-inbal',
            nota_admision: null,
          },
        ];
      }
      return [
        {
          id: 'car-unam-di',
          area_id: 'area-4',
          slug: 'diseno-industrial',
          nombre: 'Diseño Industrial (UNAM)',
          examen_id: 'ex-unam-4',
          nota_admision: 'También se imparte en Área 1.',
        },
      ];
    }),
    getExamenDetalle: vi.fn(async (_token, carreraId) => {
      if (carreraId === 'car-uam-di') {
        return {
          id: 'ex-uam-cad',
          nombre: 'Examen UAM División CAD',
          institucion_nombre: 'UAM',
          area_nombre: 'División CAD',
          carrera_nombre: 'Diseño Industrial (UAM)',
          num_incisos: 5,
          duracion_minutos: 120,
          total_reactivos: 80,
          reglas_ponderacion: {
            tipo: 'ponderado_bachillerato',
            peso_examen: 0.7,
            peso_promedio: 0.3,
            promedio_minimo: 7.0,
          },
          secciones_teoricas: [
            {
              id: 'sec-uam-1',
              nombre: 'Razonamiento y Conocimientos CAD',
              orden: 1,
              materias: [
                {
                  materia_id: 'mat-mat',
                  materia_nombre: 'Matemáticas',
                  num_reactivos: 30,
                  peso_porcentaje: 37.5,
                },
              ],
            },
          ],
          componentes_practicos: [],
        };
      }
      if (carreraId === 'car-inbal-av') {
        return {
          id: 'ex-inbal',
          nombre: 'Admisión INBAL Artes Visuales',
          institucion_nombre: 'INBAL',
          area_nombre: 'ENPEG La Esmeralda',
          carrera_nombre: 'Artes Visuales (INBAL)',
          num_incisos: 4,
          duracion_minutos: 90,
          total_reactivos: 50,
          reglas_ponderacion: { tipo: 'aciertos_directos', peso_examen: 1 },
          secciones_teoricas: [],
          componentes_practicos: [
            {
              id: 'cp-1',
              nombre: 'Taller práctico de dibujo',
              descripcion: 'Evaluación presencial de composición y trazo.',
              obligatorio: true,
            },
          ],
        };
      }
      return {
        id: 'ex-unam-4',
        nombre: 'Examen UNAM Área 4',
        institucion_nombre: 'UNAM',
        area_nombre: 'Área 4: Humanidades y Artes',
        carrera_nombre: 'Diseño Industrial (UNAM)',
        num_incisos: 4,
        duracion_minutos: 180,
        total_reactivos: 120,
        reglas_ponderacion: { tipo: 'aciertos_directos', peso_examen: 1 },
        secciones_teoricas: [
          {
            id: 'sec-unam-1',
            nombre: 'Sección única',
            orden: 1,
            materias: [
              {
                materia_id: 'mat-mat',
                materia_nombre: 'Matemáticas',
                num_reactivos: 22,
                peso_porcentaje: 18.3,
              },
            ],
          },
        ],
        componentes_practicos: [],
      };
    }),
    getMateriasTaxonomia: vi.fn(async () => [
      {
        id: 'mat-mat',
        slug: 'matematicas',
        nombre: 'Matemáticas',
        examenes_que_la_comparten: ['UNAM Área 4', 'UAM División CAD'],
        temas: [
          {
            id: 'tema-arit',
            slug: 'aritmetica',
            nombre: 'Aritmética básica',
            prerrequisito_ids: [],
          },
          {
            id: 'tema-alg',
            slug: 'algebra',
            nombre: 'Álgebra lineal',
            prerrequisito_ids: ['tema-arit'],
          },
        ],
      },
    ]),
    getEntrevista: vi.fn(async () => ({
      completada: false,
      cuota_practica_semanal_min: 0,
      promedio_bachillerato: null,
      contexto_abierto: null,
      tiene_componentes_practicos: false,
      objetivos: [],
      disponibilidad: [],
      autopercepcion: [],
    })),
    saveEntrevista: vi.fn(async (_token, payload: EntrevistaUpdatePayload) => ({
      completada: true,
      cuota_practica_semanal_min: payload.cuota_practica_semanal_min,
      promedio_bachillerato: payload.promedio_bachillerato,
      contexto_abierto: payload.contexto_abierto,
      tiene_componentes_practicos: payload.cuota_practica_semanal_min > 0,
      objetivos: payload.objetivos.map((o) => ({
        ...o,
        estado: o.estado ?? 'activo',
        ventana_inicio: o.ventana_inicio ?? null,
        ventana_fin: o.ventana_fin ?? null,
        fecha_examen_estimada: o.fecha_examen_estimada ?? null,
      })),
      disponibilidad: payload.disponibilidad,
      autopercepcion: payload.autopercepcion,
    })),
    getPlan: vi.fn(async () => ({
      plan: {
        id: 'plan-1',
        estado: 'preliminar' as const,
        fecha_inicio: '2026-12-14',
        fecha_primer_examen: '2027-06-15',
        horizonte_tipo: 'largo' as const,
        fases: [
          {
            nombre: 'Cimientos',
            fecha_inicio: '2026-12-14',
            fecha_fin: '2027-02-21',
            porcentaje: 40,
            semanas: 10,
            descripcion: 'Base de temas troncales.',
            simulacro_pulso_cada_semanas: null,
          },
          {
            nombre: 'Refuerzo dirigido',
            fecha_inicio: '2027-02-22',
            fecha_fin: '2027-04-04',
            porcentaje: 30,
            semanas: 6,
            descripcion: 'Refuerzo y simulacros de pulso.',
            simulacro_pulso_cada_semanas: 6,
          },
          {
            nombre: 'Simulacros por Institución',
            fecha_inicio: '2027-04-05',
            fecha_fin: '2027-05-23',
            porcentaje: 20,
            semanas: 7,
            descripcion: 'Exámenes completos por institución.',
            simulacro_pulso_cada_semanas: null,
          },
          {
            nombre: 'Afinación final',
            fecha_inicio: '2027-05-24',
            fecha_fin: '2027-06-15',
            porcentaje: 10,
            semanas: 3,
            descripcion: 'Repaso selectivo.',
            simulacro_pulso_cada_semanas: null,
          },
        ],
        reparto_objetivos: {
          porcentaje_principal: 75,
          porcentaje_secundario: 25,
          materias_compartidas: ['Matemáticas'],
        },
      },
      calendario: {
        id: 'cal-1',
        semana_inicio: '2026-12-14',
        resumen_ajuste: null,
        bloques: [
          {
            id: 'b-practico',
            fecha: '2026-12-14',
            dia_semana: 0,
            orden: 0,
            tipo: 'componente_practico' as const,
            protegido: true,
            duracion_minutos: 40,
            estado: 'planeado' as const,
            objetivo_id: null,
            materia_id: null,
            tema_id: null,
            componente_practico_id: 'cp-1',
            titulo: 'Taller práctico de dibujo',
            subtitulo: 'Dibujo protegido en papel',
          },
          {
            id: 'b-teoria',
            fecha: '2026-12-14',
            dia_semana: 0,
            orden: 1,
            tipo: 'practica_tema' as const,
            protegido: false,
            duracion_minutos: 25,
            estado: 'planeado' as const,
            objetivo_id: null,
            materia_id: 'mat-mat',
            tema_id: 'tema-arit',
            componente_practico_id: null,
            titulo: 'Práctica: Aritmética básica',
            subtitulo: 'Matemáticas · Hueco corto',
          },
        ],
      },
    })),
    regenerarPlan: vi.fn(async () => ({
      plan: {
        id: 'plan-1',
        estado: 'preliminar' as const,
        fecha_inicio: '2026-12-14',
        fecha_primer_examen: '2027-06-15',
        horizonte_tipo: 'largo' as const,
        fases: [],
        reparto_objetivos: {
          porcentaje_principal: 75,
          porcentaje_secundario: 25,
          materias_compartidas: [],
        },
      },
      calendario: {
        id: 'cal-2',
        semana_inicio: '2026-12-14',
        resumen_ajuste: 'Plan recalculado',
        bloques: [],
      },
    })),
    moverBloque: vi.fn(async (_token, _bloqueId, payload) => ({
      id: 'cal-1',
      semana_inicio: '2026-12-14',
      resumen_ajuste: null,
      bloques: [
        {
          id: 'b-practico',
          fecha: payload.fecha_destino,
          dia_semana: payload.dia_semana_destino,
          orden: 0,
          tipo: 'componente_practico' as const,
          protegido: true,
          duracion_minutos: 40,
          estado: 'planeado' as const,
          objetivo_id: null,
          materia_id: null,
          tema_id: null,
          componente_practico_id: 'cp-1',
          titulo: 'Taller práctico de dibujo',
          subtitulo: 'Dibujo protegido en papel',
        },
      ],
    })),
    completarBloque: vi.fn(async (_token, bloqueId) => ({
      bloque: {
        id: bloqueId,
        fecha: '2026-12-14',
        dia_semana: 0,
        orden: 0,
        tipo: 'componente_practico' as const,
        protegido: true,
        duracion_minutos: 40,
        estado: 'completado' as const,
        objetivo_id: null,
        materia_id: null,
        tema_id: null,
        componente_practico_id: 'cp-1',
        titulo: 'Taller práctico de dibujo',
        subtitulo: 'Dibujo protegido en papel',
      },
      sesion: { id: 'ses-1', duracion_real_minutos: 40, tipo: 'componente_practico' },
    })),
    registrarSesionLibre: vi.fn(async () => ({
      sesion: { id: 'ses-2', duracion_real_minutos: 25, tipo: 'libre' },
      bloque_coincidente_sugerido: {
        id: 'b-teoria',
        fecha: '2026-12-14',
        dia_semana: 0,
        orden: 1,
        tipo: 'practica_tema' as const,
        protegido: false,
        duracion_minutos: 25,
        estado: 'planeado' as const,
        objetivo_id: null,
        materia_id: 'mat-mat',
        tema_id: 'tema-arit',
        componente_practico_id: null,
        titulo: 'Práctica: Aritmética básica',
        subtitulo: 'Matemáticas · Hueco corto',
      },
      bloque_marcado: null,
    })),
    aplicarAntiDeuda: vi.fn(async () => ({
      bloques_omitidos: 1,
      pausa_larga_detectada: true,
      dias_sin_actividad: 8,
      calendario: {
        id: 'cal-1',
        semana_inicio: '2026-12-14',
        resumen_ajuste: null,
        bloques: [
          {
            id: 'b-omitido',
            fecha: '2026-12-14',
            dia_semana: 0,
            orden: 0,
            tipo: 'tema_nuevo' as const,
            protegido: false,
            duracion_minutos: 60,
            estado: 'omitido' as const,
            objetivo_id: null,
            materia_id: 'mat-mat',
            tema_id: 'tema-arit',
            componente_practico_id: null,
            titulo: 'Tema omitido sin deuda',
            subtitulo: null,
          },
        ],
      },
    })),
    recalcularTrasPausa: vi.fn(async () => ({
      plan: {
        id: 'plan-1',
        estado: 'preliminar' as const,
        fecha_inicio: '2026-12-22',
        fecha_primer_examen: '2027-06-15',
        horizonte_tipo: 'largo' as const,
        fases: [],
        reparto_objetivos: {
          porcentaje_principal: 75,
          porcentaje_secundario: 25,
          materias_compartidas: [],
        },
      },
      calendario: {
        id: 'cal-3',
        semana_inicio: '2026-12-22',
        resumen_ajuste: 'Arranque ligero de 2 días tras pausa.',
        bloques: [],
      },
    })),
    presentarObjetivo: vi.fn(async () => ({
      plan: {
        id: 'plan-1',
        estado: 'preliminar' as const,
        fecha_inicio: '2026-12-14',
        fecha_primer_examen: '2027-06-15',
        horizonte_tipo: 'largo' as const,
        fases: [],
        reparto_objetivos: {
          porcentaje_principal: 100,
          porcentaje_secundario: 0,
          materias_compartidas: [],
        },
      },
      calendario: {
        id: 'cal-4',
        semana_inicio: '2026-12-14',
        resumen_ajuste: null,
        bloques: [],
      },
      objetivos: [],
    })),
    getDiagnosticoResumen: vi.fn(async () => ({
      materias: [
        {
          materia_id: 'mat-mat',
          materia_nombre: 'Matemáticas',
          examenes_que_la_comparten: ['UNAM Área 4', 'UAM División CAD'],
          estado: 'pendiente' as const,
          reactivos_disponibles: 2,
          dominio_promedio: null,
          ultimo_bloque_id: null,
        },
      ],
      reportes_objetivos: [
        {
          objetivo_id: 'obj-1',
          carrera_nombre: 'Diseño Industrial (UNAM)',
          institucion_nombre: 'UNAM',
          completo: true,
          brecha_critica: true,
          dominio_promedio: 0.25,
          semanas_restantes: 10,
          resumen_honesto: 'Brecha crítica detectada en Matemáticas.',
          punto_control_sugerido_fecha: '2027-01-25',
          punto_control: {
            id: 'pc-1',
            objetivo_id: 'obj-1',
            fecha_programada: '2027-01-25',
            estado: 'pendiente' as const,
            decision: null,
            resumen_evidencia: {},
          },
        },
      ],
      puntos_control: [],
    })),
    iniciarDiagnosticoMateria: vi.fn(async () => ({
      diagnostico_bloque_id: 'db-1',
      materia_id: 'mat-mat',
      materia_nombre: 'Matemáticas',
      reactivos: [
        {
          id: 'r-1',
          tema_id: 'tema-arit',
          tema_nombre: 'Aritmética básica',
          examen_referencia_nombre: 'UNAM Área 4',
          num_incisos: 4,
          enunciado_md: '¿Cuánto es $2 + 3$?',
          estimulo_tipo: 'ninguno' as const,
          estimulo_contenido: null,
          opciones: [
            { clave: 'A', texto_md: '4' },
            { clave: 'B', texto_md: '5' },
            { clave: 'C', texto_md: '6' },
            { clave: 'D', texto_md: '7' },
          ],
        },
        {
          id: 'r-2',
          tema_id: 'tema-alg',
          tema_nombre: 'Álgebra lineal',
          examen_referencia_nombre: 'UNAM Área 4',
          num_incisos: 4,
          enunciado_md: 'Resuelve $x + 1 = 3$.',
          estimulo_tipo: 'ninguno' as const,
          estimulo_contenido: null,
          opciones: [
            { clave: 'A', texto_md: '1' },
            { clave: 'B', texto_md: '2' },
            { clave: 'C', texto_md: '3' },
            { clave: 'D', texto_md: '4' },
          ],
        },
      ],
    })),
    completarDiagnosticoBloque: vi.fn(async () => ({
      diagnostico_bloque_id: 'db-1',
      total: 2,
      aciertos: 1,
      saltados: 1,
      tiempo_total_seg: 12,
      resumen_temas: [
        {
          tema_id: 'tema-arit',
          tema_nombre: 'Aritmética básica',
          dominio_nuevo: 0.2,
          aciertos: 0,
          total: 1,
        },
        {
          tema_id: 'tema-alg',
          tema_nombre: 'Álgebra lineal',
          dominio_nuevo: 0.85,
          aciertos: 1,
          total: 1,
        },
      ],
      reporte_objetivo: null,
    })),
    crearPuntoControl: vi.fn(async (_token, payload) => ({
      id: 'pc-new',
      objetivo_id: payload.objetivo_id,
      fecha_programada: payload.fecha_programada,
      estado: 'pendiente' as const,
      decision: null,
      resumen_evidencia: {},
    })),
    resolverPuntoControl: vi.fn(async () => ({
      plan: {
        id: 'plan-1',
        estado: 'preliminar' as const,
        fecha_inicio: '2026-12-14',
        fecha_primer_examen: '2027-06-15',
        horizonte_tipo: 'largo' as const,
        fases: [],
        reparto_objetivos: {
          porcentaje_principal: 75,
          porcentaje_secundario: 25,
          materias_compartidas: [],
        },
      },
      calendario: {
        id: 'cal-1',
        semana_inicio: '2026-12-14',
        resumen_ajuste: null,
        bloques: [],
      },
    })),
    getFichaTema: vi.fn(async () => ({
      id: 'ficha-1',
      tema_id: 'tema-arit',
      tema_nombre: 'Aritmética básica',
      titulo: 'Pendiente y ecuación de la recta',
      idea_central: 'La pendiente $m$ mide el cambio vertical.',
      desarrollo_md: 'Cuando $m > 0$ la recta crece.',
      formula_latex: 'm = \\frac{y_2 - y_1}{x_2 - x_1}',
      ejemplo_resuelto_md: 'Para $(1,2)$ y $(3,6)$, $m = 2$.',
      error_tipico: 'Invertir $\\Delta x$ y $\\Delta y$.',
      palabras_aprox: 220,
    })),
    iniciarPractica: vi.fn(async () => ({
      practica_sesion_id: 'ps-1',
      tema_id: 'tema-arit',
      tema_nombre: 'Aritmética básica',
      bloque_id: null,
      ficha_disponible: true,
      reactivos: [
        {
          id: 'r-uam-1',
          tema_id: 'tema-arit',
          examen_referencia_nombre: 'UAM División CAD',
          estilo_etiqueta: 'Estilo UAM',
          num_incisos: 5,
          tiempo_objetivo_seg: 60,
          enunciado_md: 'Calcula el valor de $2x + 1$ cuando $x = 3$.',
          estimulo_tipo: 'svg' as const,
          estimulo_contenido:
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 40"><rect width="80" height="20" fill="#2C4A86"/></svg>',
          opciones: [
            { clave: 'A', texto_md: '5' },
            { clave: 'B', texto_md: '7' },
            { clave: 'C', texto_md: '8' },
            { clave: 'D', texto_md: '9' },
            { clave: 'E', texto_md: '10' },
          ],
        },
      ],
    })),
    registrarIntentoPractica: vi.fn(async (_token, _sesionId, payload) => ({
      intento_id: 'int-1',
      client_intento_id: payload.client_intento_id,
      ya_registrado: false,
      es_correcto: payload.opcion_elegida === 'B',
      atasco_tiempo: true,
      respuesta_correcta: 'B',
      explicacion_elegida_md: 'Al sustituir $x = 3$ se obtiene $2(3) + 1 = 7$.',
      explicacion_correcta_md: 'Al sustituir $x = 3$ se obtiene $2(3) + 1 = 7$.',
      desarrollo_paso_a_paso_md: 'Multiplicamos $2 \\cdot 3 = 6$ y sumamos $1$.',
      dominio_tema_actualizado: 0.72,
      entrada_error_id: 'err-1',
    })),
    sincronizarIntentosPractica: vi.fn(async (_token, intentos) => ({
      sincronizados: intentos.length,
      duplicados_omitidos: 0,
      resultados: [],
    })),
    cerrarPractica: vi.fn(async (_token, sesionId, completada) => ({
      practica_sesion_id: sesionId,
      estado: completada ? ('completada' as const) : ('cerrada_parcial' as const),
      bloque_completado: false,
    })),
    reportarReactivo: vi.fn(async (_token, reactivoId) => ({
      reporte_id: 'rep-1',
      reactivo_id: reactivoId,
      estado_reactivo: 'cuarentena',
    })),
    getErrores: vi.fn(async () => ({
      total_pendientes: 1,
      total_elegibles_repaso: 1,
      total_superadas: 0,
      entradas: [
        {
          id: 'err-1',
          reactivo_id: 'r-uam-1',
          reactivo_enunciado_resumen: 'Calcula el valor de 2x + 1 cuando x = 3.',
          tema_id: 'tema-arit',
          tema_nombre: 'Aritmética básica',
          materia_id: 'mat-mat',
          materia_nombre: 'Matemáticas',
          institucion_id: 'inst-uam',
          institucion_nombre: 'UAM',
          estado: 'pendiente' as const,
          razon: 'falta_tiempo_atasco' as const,
          nota_breve: null,
          veces_fallado: 1,
          ultimo_fallo_at: '2026-12-10T10:00:00Z',
          elegible_repaso_at: '2026-12-11T10:00:00Z',
          es_elegible_ahora: true,
        },
      ],
    })),
    actualizarEntradaError: vi.fn(async (_token, entradaId, payload) => ({
      id: entradaId,
      reactivo_id: 'r-uam-1',
      reactivo_enunciado_resumen: 'Calcula el valor de 2x + 1 cuando x = 3.',
      tema_id: 'tema-arit',
      tema_nombre: 'Aritmética básica',
      materia_id: 'mat-mat',
      materia_nombre: 'Matemáticas',
      institucion_id: 'inst-uam',
      institucion_nombre: 'UAM',
      estado: 'pendiente' as const,
      razon: payload.razon ?? 'falta_tiempo_atasco',
      nota_breve: payload.nota_breve ?? null,
      veces_fallado: 1,
      ultimo_fallo_at: '2026-12-10T10:00:00Z',
      elegible_repaso_at: '2026-12-11T10:00:00Z',
      es_elegible_ahora: true,
    })),
    iniciarRepasoErrores: vi.fn(async () => ({
      total: 1,
      items: [
        {
          entrada_error_id: 'err-1',
          reactivo_original_id: 'r-uam-1',
          es_variacion_equivalente: true,
          reactivo: {
            id: 'r-uam-var',
            tema_id: 'tema-arit',
            examen_referencia_nombre: 'UAM División CAD',
            estilo_etiqueta: 'Estilo UAM',
            num_incisos: 5,
            tiempo_objetivo_seg: 60,
            enunciado_md: 'Variación: calcula $2x + 3$ cuando $x = 2$.',
            estimulo_tipo: 'ninguno' as const,
            estimulo_contenido: null,
            opciones: [
              { clave: 'A', texto_md: '5' },
              { clave: 'B', texto_md: '7' },
              { clave: 'C', texto_md: '8' },
              { clave: 'D', texto_md: '9' },
              { clave: 'E', texto_md: '10' },
            ],
          },
        },
      ],
    })),
    responderRepasoError: vi.fn(async () => ({
      entrada_error_id: 'err-1',
      estado_nuevo: 'superada' as const,
      superada: true,
      es_correcto: true,
      atasco_tiempo: false,
      respuesta_correcta: 'B',
      explicacion_elegida_md: '2(2) + 3 = 7.',
      explicacion_correcta_md: '2(2) + 3 = 7.',
      desarrollo_paso_a_paso_md: 'Multiplicamos 2 por 2 y sumamos 3.',
    })),
    listarSimulacros: vi.fn(async () => []),
    iniciarSimulacro: vi.fn(async () => ({
      simulacro_id: 'sim-1',
      examen_id: 'ex-uam-cad',
      examen_nombre: 'División CAD',
      institucion_nombre: 'UAM',
      num_incisos: 5,
      duracion_oficial_min: 120,
      total_reactivos: 2,
      iniciado_at: new Date().toISOString(),
      expira_at: new Date(Date.now() + 7200_000).toISOString(),
      frescura_resumen: { nunca_vistos: 2, variaciones: 0, reutilizados: 0 },
      reactivos: [
        {
          id: 'sim-r1',
          orden: 1,
          tema_id: 'tema-arit',
          materia_id: 'mat-mat',
          materia_nombre: 'Matemáticas',
          enunciado_md: 'Simulacro pregunta 1: $3 \\times 4$.',
          estimulo_tipo: 'ninguno' as const,
          estimulo_contenido: null,
          opciones: [
            { clave: 'A', texto_md: '10' },
            { clave: 'B', texto_md: '12' },
            { clave: 'C', texto_md: '14' },
            { clave: 'D', texto_md: '16' },
            { clave: 'E', texto_md: '18' },
          ],
        },
        {
          id: 'sim-r2',
          orden: 2,
          tema_id: 'tema-alg',
          materia_id: 'mat-mat',
          materia_nombre: 'Matemáticas',
          enunciado_md: 'Simulacro pregunta 2: $5 + 5$.',
          estimulo_tipo: 'ninguno' as const,
          estimulo_contenido: null,
          opciones: [
            { clave: 'A', texto_md: '8' },
            { clave: 'B', texto_md: '10' },
            { clave: 'C', texto_md: '12' },
            { clave: 'D', texto_md: '14' },
            { clave: 'E', texto_md: '16' },
          ],
        },
      ],
    })),
    guardarProgresoSimulacro: vi.fn(async () => ({ ok: true })),
    finalizarSimulacro: vi.fn(async () => ({
      simulacro_id: 'sim-1',
      estado: 'finalizado' as const,
      aciertos: 1,
      total_reactivos: 2,
      porcentaje_aciertos: 50,
      puntaje_ponderado: 61.4,
      detalle_ponderacion: { tipo: 'ponderado_bachillerato' },
      pausas_emergencia: [{ motivo: 'Pausa de emergencia registrada' }],
      desglose_materias: [
        { materia_id: 'mat-mat', materia_nombre: 'Matemáticas', aciertos: 1, total: 2, porcentaje: 50 },
      ],
      errores_enviados_cuaderno: 1,
    })),
    getPatronesYReajustes: vi.fn(async () => ({
      patrones_activos: [
        {
          id: 'pat-1',
          tema_id: 'tema-arit',
          tema_nombre: 'Aritmética básica',
          materia_id: 'mat-mat',
          materia_nombre: 'Matemáticas',
          razon: 'error_procedimiento',
          alcance: 'tema_razon' as const,
          estado: 'activo' as const,
          conteo_errores: 3,
          intervencion_tipo: 'paso_a_paso',
          intervencion_texto: 'Practica ejercicios paso a paso en Aritmética básica.',
          practicas_exitosas_consecutivas: 0,
          detectado_at: '2026-12-12T10:00:00Z',
          resuelto_at: null,
        },
      ],
      patrones_resueltos: [
        {
          id: 'pat-2',
          tema_id: 'tema-alg',
          tema_nombre: 'Álgebra lineal',
          materia_id: 'mat-mat',
          materia_nombre: 'Matemáticas',
          razon: 'error_lectura',
          alcance: 'tema_razon' as const,
          estado: 'resuelto' as const,
          conteo_errores: 3,
          intervencion_tipo: 'micro_recordatorio_lectura',
          intervencion_texto: 'Resuelto.',
          practicas_exitosas_consecutivas: 2,
          detectado_at: '2026-12-01T10:00:00Z',
          resuelto_at: '2026-12-11T10:00:00Z',
        },
      ],
      ultimo_micro_ajuste: {
        id: 'reaj-1',
        plan_id: 'plan-1',
        tipo: 'micro_semanal' as const,
        estado: 'aplicado' as const,
        resumen_lineas: 'Se intercalaron bloques de Álgebra con Física.',
        cambios_propuestos: {},
        created_at: '2026-12-12T10:00:00Z',
        resuelto_at: '2026-12-12T10:00:00Z',
      },
      revision_estructural_pendiente: {
        id: 'reaj-2',
        plan_id: 'plan-1',
        tipo: 'revision_estructural' as const,
        estado: 'pendiente_confirmacion' as const,
        resumen_lineas: 'Proponemos reforzar Cimientos en Matemáticas +2 h semanales.',
        cambios_propuestos: {},
        created_at: '2026-12-13T05:00:00Z',
        resuelto_at: null,
      },
    })),
    ejecutarMicroAjusteSemanal: vi.fn(async () => ({
      reajuste: {
        id: 'reaj-3',
        plan_id: 'plan-1',
        tipo: 'micro_semanal' as const,
        estado: 'aplicado' as const,
        resumen_lineas: 'Micro-ajuste aplicado.',
        cambios_propuestos: {},
        created_at: '2026-12-13T06:00:00Z',
        resuelto_at: '2026-12-13T06:00:00Z',
      },
      calendario: {
        id: 'cal-1',
        semana_inicio: '2026-12-14',
        resumen_ajuste: null,
        bloques: [],
      },
    })),
    proponerRevisionEstructural: vi.fn(async () => ({
      id: 'reaj-2',
      plan_id: 'plan-1',
      tipo: 'revision_estructural' as const,
      estado: 'pendiente_confirmacion' as const,
      resumen_lineas: 'Propuesta estructural.',
      cambios_propuestos: {},
      created_at: '2026-12-13T05:00:00Z',
      resuelto_at: null,
    })),
    confirmarRevisionEstructural: vi.fn(async (_token, id, confirmar) => ({
      reajuste: {
        id,
        plan_id: 'plan-1',
        tipo: 'revision_estructural' as const,
        estado: confirmar ? ('confirmado' as const) : ('descartado' as const),
        resumen_lineas: 'Confirmado.',
        cambios_propuestos: {},
        created_at: '2026-12-13T05:00:00Z',
        resuelto_at: '2026-12-13T06:00:00Z',
      },
      plan: {
        id: 'plan-1',
        estado: 'preliminar' as const,
        fecha_inicio: '2026-12-14',
        fecha_primer_examen: '2027-06-15',
        horizonte_tipo: 'largo' as const,
        fases: [],
        reparto_objetivos: {
          porcentaje_principal: 75,
          porcentaje_secundario: 25,
          materias_compartidas: [],
        },
      },
      calendario: {
        id: 'cal-1',
        semana_inicio: '2026-12-14',
        resumen_ajuste: null,
        bloques: [],
      },
    })),
    ...overrides,
  };
}

/** Auditoría estática de semántica accesible sobre el DOM renderizado. */
export function auditSemantics(root: ParentNode = document): string[] {
  const problems: string[] = [];
  const nameOf = (el: Element): string => {
    const labelledby = el.getAttribute('aria-labelledby');
    if (labelledby) {
      const t = labelledby
        .split(/\s+/)
        .map((id) => document.getElementById(id)?.textContent ?? '')
        .join(' ')
        .trim();
      if (t) return t;
    }
    const aria = el.getAttribute('aria-label')?.trim();
    if (aria) return aria;
    const id = el.getAttribute('id');
    if (id) {
      const lbl = document.querySelector(`label[for="${CSS.escape(id)}"]`);
      if (lbl?.textContent?.trim()) return lbl.textContent.trim();
    }
    if (el.closest('label')?.textContent?.trim()) return el.closest('label')!.textContent!.trim();
    return (el.textContent ?? '').trim() || el.getAttribute('title')?.trim() || '';
  };
  root.querySelectorAll('button, [role="button"], a[href], input:not([type="hidden"]), select, textarea').forEach((el) => {
    if (!nameOf(el)) problems.push(`sin nombre accesible: <${el.tagName.toLowerCase()} class="${el.className}">`);
  });
  root.querySelectorAll('img').forEach((img) => {
    if (!img.hasAttribute('alt')) problems.push('img sin atributo alt');
  });
  root.querySelectorAll('[tabindex]').forEach((el) => {
    if (Number(el.getAttribute('tabindex')) > 0) problems.push('tabindex positivo');
  });
  const ids = new Map<string, number>();
  root.querySelectorAll('[id]').forEach((el) => ids.set(el.id, (ids.get(el.id) ?? 0) + 1));
  ids.forEach((n, id) => {
    if (n > 1) problems.push(`id duplicado: ${id}`);
  });
  root.querySelectorAll('[aria-labelledby], [aria-describedby]').forEach((el) => {
    for (const attr of ['aria-labelledby', 'aria-describedby']) {
      el.getAttribute(attr)?.split(/\s+/).forEach((id) => {
        if (id && !document.getElementById(id)) problems.push(`${attr} apunta a id inexistente: ${id}`);
      });
    }
  });
  return problems;
}

export function createEmittableAuthClient(initialSession: AuthSession) {
  let currentSession: AuthSession | null = initialSession;
  const listeners = new Set<(session: AuthSession | null) => void>();
  const authClient: AuthClient = {
    getSession: vi.fn(async () => currentSession),
    signInWithPassword: vi.fn(async () => initialSession),
    signOut: vi.fn(async () => {
      currentSession = null;
      listeners.forEach((cb) => cb(null));
    }),
    updatePassword: vi.fn(async () => initialSession),
    onAuthStateChange: vi.fn((cb) => {
      listeners.add(cb);
      return () => {
        listeners.delete(cb);
      };
    }),
  };
  return {
    authClient,
    emit(next: AuthSession | null) {
      currentSession = next;
      listeners.forEach((cb) => cb(next));
    },
  };
}
