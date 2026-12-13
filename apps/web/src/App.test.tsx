import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from './App';
import { sanitizeSvgMarkup } from './components/MathContent';
import { ApiClient, ApiError, AspirantePerfil, AuthClient, AuthSession } from './types/auth';
import { EntrevistaUpdatePayload } from './types/entrevista';
import { SolicitudHiloMaia } from './types/maia';

function createMockAuthClient(initialSession: AuthSession | null = null): AuthClient {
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

function createMockApiClient(overrides: Partial<ApiClient> = {}): ApiClient {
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

describe('estudIAmx Web Shell & Auth', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.setAttribute('data-theme', 'claro');
  });

  it('muestra la pantalla de acceso cuando no hay sesión activa y valida campos vacíos', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient(null);
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByRole('heading', { name: 'Acceso al piloto' })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Iniciar sesión' }));
    expect(screen.getByText('Escribe tu correo electrónico.')).toBeInTheDocument();
    expect(screen.getByLabelText('Correo electrónico')).toHaveAttribute('aria-invalid', 'true');
  });

  it('permite iniciar sesión a un correo en lista blanca y muestra el shell Cuenta con los 4 destinos', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient(null);
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.type(
      await screen.findByLabelText('Correo electrónico'),
      'mafer@estudiamx.test',
    );
    await user.type(screen.getByLabelText('Contraseña'), 'secreto-123');
    await user.click(screen.getByRole('button', { name: 'Iniciar sesión' }));

    expect(await screen.findByRole('button', { name: 'Plan de estudio' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Práctica' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Cuaderno de errores' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Material personal' })).toBeInTheDocument();
    expect(screen.getByText('Mafer')).toBeInTheDocument();
    expect(apiClient.getMe).toHaveBeenCalledWith('valid-token');
  });

  it('pide crear contraseña propia en el primer acceso con contraseña temporal', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'temp-token',
      email: 'mafer@estudiamx.test',
      debeDefinirPassword: true,
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(
      await screen.findByRole('heading', { name: 'Crea tu contraseña' }),
    ).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Plan de estudio' })).not.toBeInTheDocument();

    const nueva = screen.getByLabelText('Nueva contraseña');
    const confirmar = screen.getByLabelText('Confirma la contraseña');

    await user.type(nueva, 'corta');
    await user.type(confirmar, 'corta');
    await user.click(screen.getByRole('button', { name: 'Guardar contraseña' }));
    expect(await screen.findByText(/al menos 8 caracteres/i)).toBeInTheDocument();
    expect(authClient.updatePassword).not.toHaveBeenCalled();

    await user.clear(nueva);
    await user.clear(confirmar);
    await user.type(nueva, 'mi-clave-segura');
    await user.type(confirmar, 'otra-clave-distinta');
    await user.click(screen.getByRole('button', { name: 'Guardar contraseña' }));
    expect(await screen.findByText(/no coinciden/i)).toBeInTheDocument();
    expect(authClient.updatePassword).not.toHaveBeenCalled();

    await user.clear(confirmar);
    await user.type(confirmar, 'mi-clave-segura');
    await user.click(screen.getByRole('button', { name: 'Guardar contraseña' }));

    await waitFor(() => expect(authClient.updatePassword).toHaveBeenCalledWith('mi-clave-segura'));
    await waitFor(() =>
      expect(screen.queryByRole('heading', { name: 'Crea tu contraseña' })).not.toBeInTheDocument(),
    );
  });

  it('no pide contraseña cuando el usuario ya definió la suya', async () => {
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
      debeDefinirPassword: false,
    });
    render(<App authClient={authClient} apiClient={createMockApiClient()} />);
    await waitFor(() => expect(screen.queryByText('Verificando sesión…')).not.toBeInTheDocument());
    expect(screen.queryByRole('heading', { name: 'Crea tu contraseña' })).not.toBeInTheDocument();
  });

  it('bloquea acceso cuando /api/v1/me responde 403 por correo fuera de lista blanca', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'unlisted-token',
      email: 'intruso@ejemplo.com',
    });
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => {
        throw new ApiError(403, 'Correo fuera de la lista blanca');
      }),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(
      await screen.findByRole('heading', { name: 'Acceso restringido al piloto' }),
    ).toBeInTheDocument();
    expect(screen.getByText(/no está en la lista blanca del piloto/i)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Plan de estudio' })).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Cerrar sesión' }));
    expect(authClient.signOut).toHaveBeenCalledTimes(1);
    expect(await screen.findByRole('heading', { name: 'Acceso al piloto' })).toBeInTheDocument();
  });

  it('redirige a login cuando /api/v1/me responde 401', async () => {
    const authClient = createMockAuthClient({
      accessToken: 'expired-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => {
        throw new ApiError(401, 'Token inválido');
      }),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByRole('heading', { name: 'Acceso al piloto' })).toBeInTheDocument();
    expect(authClient.signOut).toHaveBeenCalledTimes(1);
  });

  it('navega entre destinos del rail, cambia de tema y persiste tema_preferido con PATCH /api/v1/me', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    const planBtn = await screen.findByRole('button', { name: 'Plan de estudio' });
    expect(planBtn).toHaveAttribute('aria-current', 'page');

    await user.click(screen.getByRole('button', { name: 'Cuaderno de errores' }));
    expect(screen.getByRole('button', { name: 'Cuaderno de errores' })).toHaveAttribute(
      'aria-current',
      'page',
    );
    expect(screen.getByRole('heading', { level: 1, name: 'Repasar pendientes' })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Cambiar a tema oscuro' }));
    expect(document.documentElement.getAttribute('data-theme')).toBe('oscuro');
    await waitFor(() => {
      expect(apiClient.updateTheme).toHaveBeenCalledWith('valid-token', 'oscuro');
    });

    await user.click(screen.getByRole('button', { name: 'Cerrar sesión' }));
    expect(authClient.signOut).toHaveBeenCalledTimes(1);
  });

  it('restaura el foco a la fila seleccionada al pulsar el botón Lista en vista compacta', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await screen.findByRole('button', { name: 'Plan de estudio' });

    const backButton = screen.getByRole('button', { name: 'Lista' });
    await user.click(backButton);

    const selectedRow = screen.getByRole('button', { name: /Plan y calendario/i });
    expect(selectedRow).toHaveAttribute('aria-current', 'true');
    expect(selectedRow).toHaveFocus();
  });

  it('muestra etiquetas cortas de una palabra en el rail conservando el nombre completo en aria-label', async () => {
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    const expected: Array<[string, string]> = [
      ['Plan de estudio', 'Plan'],
      ['Práctica', 'Práctica'],
      ['Cuaderno de errores', 'Errores'],
      ['Material personal', 'Material'],
    ];

    for (const [fullName, shortCaption] of expected) {
      const btn = await screen.findByRole('button', { name: fullName });
      expect(btn).toHaveAttribute('aria-label', fullName);
      expect(btn.querySelector('.nav-caption')?.textContent).toBe(shortCaption);
    }
  });

  it('oculta la columna maestra y el botón Lista en destinos de un solo ítem, y los conserva en destinos con múltiples ítems', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await screen.findByRole('button', { name: 'Plan de estudio' });

    // Plan de estudio (3 ítems): conserva maestro y botón Lista
    expect(document.querySelector('.master')).not.toBeNull();
    expect(document.querySelector('.shell-app')).not.toHaveClass('no-master');
    expect(screen.getByRole('button', { name: 'Lista' })).toBeInTheDocument();

    // Cuaderno de errores (1 ítem): oculta maestro y botón Lista, marca .no-master
    await user.click(screen.getByRole('button', { name: 'Cuaderno de errores' }));
    expect(document.querySelector('.master')).toBeNull();
    expect(document.querySelector('.shell-app')).toHaveClass('no-master');
    expect(screen.queryByRole('button', { name: 'Lista' })).not.toBeInTheDocument();

    // Práctica (3 ítems): vuelve a mostrar maestro y botón Lista
    await user.click(screen.getByRole('button', { name: 'Práctica' }));
    expect(document.querySelector('.master')).not.toBeNull();
    expect(document.querySelector('.shell-app')).not.toHaveClass('no-master');
    expect(screen.getByRole('button', { name: 'Lista' })).toBeInTheDocument();

    // Material personal (1 ítem): oculta maestro y botón Lista, marca .no-master
    await user.click(screen.getByRole('button', { name: 'Material personal' }));
    expect(document.querySelector('.master')).toBeNull();
    expect(document.querySelector('.shell-app')).toHaveClass('no-master');
    expect(screen.queryByRole('button', { name: 'Lista' })).not.toBeInTheDocument();
  });

  it('muestra Plan de estudio en 4 Fases y Calendario semanal diferenciando Componentes prácticos protegidos', async () => {
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByRole('heading', { name: 'Ruta en 4 Fases' })).toBeInTheDocument();
    expect(screen.getByText(/Horizonte largo/i)).toBeInTheDocument();
    expect(screen.getByText(/75% Principal · 25% Secundario/i)).toBeInTheDocument();
    expect(screen.getByText('Simulacro de pulso cada 6 semanas')).toBeInTheDocument();

    expect(screen.getByText('Taller práctico de dibujo')).toBeInTheDocument();
    expect(screen.getByText('Protegido')).toBeInTheDocument();
    expect(screen.getByText('40 min')).toBeInTheDocument();
    expect(screen.getByText('Práctica: Aritmética básica')).toBeInTheDocument();
    expect(screen.getByText('25 min')).toBeInTheDocument();
  });

  it('explora Institución -> Área -> Carrera y muestra ponderación UAM 70/30, prácticos INBAL y taxonomía compartida', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: /Catálogo académico/i }));

    expect(await screen.findByRole('heading', { name: 'Examen UNAM Área 4' })).toBeInTheDocument();
    expect(screen.getByText('180 min')).toBeInTheDocument();
    expect(screen.getByText('120')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'UAM' }));

    expect(await screen.findByRole('heading', { name: 'Examen UAM División CAD' })).toBeInTheDocument();
    expect(screen.getByText(/70% examen \+ 30% promedio de bachillerato/i)).toBeInTheDocument();
    expect(screen.getByText('80')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'INBAL' }));
    expect(await screen.findByRole('heading', { name: 'Admisión INBAL Artes Visuales' })).toBeInTheDocument();
    expect(screen.getByText('Taller práctico de dibujo')).toBeInTheDocument();

    const materiasTab = screen.getByRole('tab', { name: 'Materias y Temas canónicos' });
    await user.click(materiasTab);

    expect(await screen.findByRole('heading', { name: 'Matemáticas' })).toBeInTheDocument();
    expect(screen.getByText('UNAM Área 4')).toBeInTheDocument();
    expect(screen.getByText('UAM División CAD')).toBeInTheDocument();
    expect(screen.getByText('Prerrequisito: Aritmética básica')).toBeInTheDocument();
  });

  it('omite el separador y muestra solo el correo cuando nombre es null', async () => {
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => ({
        aspirante_id: 'asp-mafer',
        email: 'mafer@estudiamx.test',
        nombre: null,
        tema_preferido: 'claro' as const,
        rol: 'aspirante',
      })),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByText('mafer@estudiamx.test')).toBeInTheDocument();
    expect(screen.queryByText('·')).not.toBeInTheDocument();
  });

  it('dirige al Aspirante nuevo a Entrevista inicial paso a paso, guarda y entra al shell Cuenta', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => ({
        aspirante_id: 'asp-mafer',
        email: 'mafer@estudiamx.test',
        nombre: 'Mafer',
        tema_preferido: 'claro' as const,
        rol: 'aspirante',
        entrevista_completada: false,
      })),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByRole('heading', { name: 'Entrevista inicial' })).toBeInTheDocument();
    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText('Institución'), 'inst-inbal');
    await waitFor(() => expect(screen.getByLabelText('Área / División')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Área / División'), 'area-esmeralda');
    await waitFor(() => expect(screen.getByLabelText('Carrera')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Carrera'), 'car-inbal-av');
    await user.click(screen.getByRole('button', { name: 'Agregar objetivo' }));

    await user.click(screen.getByRole('button', { name: 'Continuar a disponibilidad' }));
    expect(await screen.findByRole('heading', { name: /Paso 2/i })).toBeInTheDocument();
    expect(
      screen.getByRole('group', { name: /Cuota semanal prioritaria para Componentes prácticos/i }),
    ).toBeInTheDocument();
    expect(screen.getByText('3 bloques · 120 min/sem')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Continuar a autopercepción' }));
    expect(await screen.findByRole('heading', { name: /Paso 3/i })).toBeInTheDocument();

    await user.type(screen.getByLabelText(/Promedio de bachillerato/i), '8.8');
    await user.click(screen.getByRole('button', { name: 'Guardar entrevista' }));

    await waitFor(() => {
      expect(apiClient.saveEntrevista).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByRole('button', { name: 'Plan de estudio' })).toBeInTheDocument();
  });

  it('Paso 1 de Entrevista inicial inicia sin preselección en cascada y asigna Principal al primero y Secundario a los siguientes', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => ({
        aspirante_id: 'asp-mafer',
        email: 'mafer@estudiamx.test',
        nombre: 'Mafer',
        tema_preferido: 'claro' as const,
        rol: 'aspirante',
        entrevista_completada: false,
      })),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();

    const instSelect = screen.getByLabelText('Institución') as HTMLSelectElement;
    const areaSelect = screen.getByLabelText('Área / División') as HTMLSelectElement;
    const carreraSelect = screen.getByLabelText('Carrera') as HTMLSelectElement;
    const addBtn = screen.getByRole('button', { name: 'Agregar objetivo' });

    expect(instSelect.value).toBe('');
    expect(instSelect.options[0]?.textContent).toBe('Elige institución');
    expect(areaSelect).toBeDisabled();
    expect(areaSelect.value).toBe('');
    expect(areaSelect.options[0]?.textContent).toBe('Elige área');
    expect(carreraSelect).toBeDisabled();
    expect(carreraSelect.value).toBe('');
    expect(carreraSelect.options[0]?.textContent).toBe('Elige carrera');
    expect(addBtn).toBeDisabled();

    // Cascada: elegir Institución habilita Área pero mantiene Carrera y Agregar deshabilitados.
    await user.selectOptions(instSelect, 'inst-inbal');
    await waitFor(() => expect(areaSelect).toBeEnabled());
    expect(areaSelect.value).toBe('');
    expect(carreraSelect).toBeDisabled();
    expect(addBtn).toBeDisabled();

    // Elegir Área habilita Carrera pero mantiene Agregar deshabilitado hasta elegir Carrera.
    await user.selectOptions(areaSelect, 'area-esmeralda');
    await waitFor(() => expect(carreraSelect).toBeEnabled());
    expect(carreraSelect.value).toBe('');
    expect(addBtn).toBeDisabled();

    await user.selectOptions(carreraSelect, 'car-inbal-av');
    expect(addBtn).toBeEnabled();

    await user.click(addBtn);

    const objetivosList = await screen.findByRole('list', { name: 'Objetivos seleccionados' });
    expect(objetivosList).toHaveTextContent('Artes Visuales (INBAL)');

    const prioInbal = screen.getByLabelText(/Prioridad.*Artes Visuales/i) as HTMLSelectElement;
    expect(prioInbal.value).toBe('principal');

    // Al agregar el primero se reinicia la cascada sin preselección engañosa.
    expect(instSelect.value).toBe('');
    expect(areaSelect).toBeDisabled();
    expect(carreraSelect).toBeDisabled();
    expect(addBtn).toBeDisabled();

    // Segundo objetivo agregado recibe Secundario automáticamente, ambos editables.
    await user.selectOptions(instSelect, 'inst-unam');
    await waitFor(() => expect(areaSelect).toBeEnabled());
    await user.selectOptions(areaSelect, 'area-4');
    await waitFor(() => expect(carreraSelect).toBeEnabled());
    await user.selectOptions(carreraSelect, 'car-unam-di');
    await user.click(addBtn);

    const prioUnam = await screen.findByLabelText(/Prioridad.*Diseño Industrial \(UNAM\)/i) as HTMLSelectElement;
    expect(prioUnam.value).toBe('secundario');

    await user.selectOptions(prioUnam, 'principal');
    expect(prioUnam.value).toBe('principal');
    await user.selectOptions(prioInbal, 'secundario');
    expect(prioInbal.value).toBe('secundario');
  });

  it('Paso 1 bloquea navegación del encabezado sin objetivo activo y auto-agrega Carrera elegida al continuar', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => ({
        aspirante_id: 'asp-mafer',
        email: 'mafer@estudiamx.test',
        nombre: 'Mafer',
        tema_preferido: 'claro' as const,
        rol: 'aspirante',
        entrevista_completada: false,
      })),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();

    // Intentar saltar con los botones del encabezado sin objetivos bloquea y muestra aviso.
    await user.click(screen.getByRole('button', { name: '2. Disponibilidad' }));
    expect(screen.getByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(/Objetivo de admisión activo/i);

    await user.click(screen.getByRole('button', { name: '3. Autopercepción' }));
    expect(screen.getByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(/Objetivo de admisión activo/i);

    await user.click(screen.getByRole('button', { name: 'Continuar a disponibilidad' }));
    expect(screen.getByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(/Objetivo de admisión activo/i);

    // Elegir una Carrera (INBAL, con Componentes prácticos) sin pulsar Agregar objetivo.
    await user.selectOptions(screen.getByLabelText('Institución'), 'inst-inbal');
    await waitFor(() => expect(screen.getByLabelText('Área / División')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Área / División'), 'area-esmeralda');
    await waitFor(() => expect(screen.getByLabelText('Carrera')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Carrera'), 'car-inbal-av');

    // Aunque ya hay Carrera elegida, los botones del encabezado siguen pidiendo objetivo activo.
    await user.click(screen.getByRole('button', { name: '2. Disponibilidad' }));
    expect(screen.getByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();

    // Al pulsar "Continuar a disponibilidad", auto-agrega la Carrera como Principal, verifica prácticos y avanza al Paso 2.
    await user.click(screen.getByRole('button', { name: 'Continuar a disponibilidad' }));
    expect(await screen.findByRole('heading', { name: /Paso 2/i })).toBeInTheDocument();
    expect(apiClient.getExamenDetalle).toHaveBeenCalledWith('valid-token', 'car-inbal-av');
    expect(
      screen.getByRole('group', { name: /Cuota semanal prioritaria para Componentes prácticos/i }),
    ).toBeInTheDocument();

    // Al volver al Paso 1, la Carrera auto-agregada aparece en la lista como Principal.
    await user.click(screen.getByRole('button', { name: '1. Objetivos' }));
    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();
    const list = screen.getByRole('list', { name: 'Objetivos seleccionados' });
    expect(list).toHaveTextContent('Artes Visuales (INBAL)');
    expect((screen.getByLabelText(/Prioridad.*Artes Visuales/i) as HTMLSelectElement).value).toBe(
      'principal',
    );
  });

  it('Paso 2 ofrece presets semanales y steppers táctiles de 25 y 60 min con resumen semanal en vivo', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => ({
        aspirante_id: 'asp-mafer',
        email: 'mafer@estudiamx.test',
        nombre: 'Mafer',
        tema_preferido: 'claro' as const,
        rol: 'aspirante',
        entrevista_completada: false,
      })),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText('Institución'), 'inst-unam');
    await waitFor(() => expect(screen.getByLabelText('Área / División')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Área / División'), 'area-4');
    await waitFor(() => expect(screen.getByLabelText('Carrera')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Carrera'), 'car-unam-di');
    await user.click(screen.getByRole('button', { name: 'Continuar a disponibilidad' }));

    expect(await screen.findByRole('heading', { name: /Paso 2/i })).toBeInTheDocument();

    // No debe haber inputs numéricos crudos para los días en Paso 2.
    expect(document.querySelectorAll('.availability-list input[type="number"]')).toHaveLength(0);

    const ligeroBtn = screen.getByRole('button', { name: 'Ligero ~4 h/sem' });
    const estandarBtn = screen.getByRole('button', { name: 'Estándar ~7 h/sem' });
    const intensivoBtn = screen.getByRole('button', { name: 'Intensivo ~11 h/sem' });
    expect(ligeroBtn).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText(/7 bloques/i)).toBeInTheDocument();
    expect(screen.getByText(/245 min\/sem/i)).toBeInTheDocument();

    // Aplicar preset Estándar (~7 h/sem).
    await user.click(estandarBtn);
    expect(estandarBtn).toHaveAttribute('aria-pressed', 'true');
    expect(ligeroBtn).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByText(/14 bloques/i)).toBeInTheDocument();
    expect(screen.getByText(/420 min\/sem/i)).toBeInTheDocument();

    // Aplicar preset Intensivo (~11 h/sem).
    await user.click(intensivoBtn);
    expect(intensivoBtn).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText(/665 min\/sem/i)).toBeInTheDocument();

    // Volver a Ligero y ajustar Lunes con steppers (25 min: 0..6, 60 min: 0..4).
    await user.click(ligeroBtn);
    const subLunes25 = screen.getByRole('button', { name: 'Quitar bloque de 25 min en Lunes' });
    const addLunes25 = screen.getByRole('button', { name: 'Agregar bloque de 25 min en Lunes' });
    const subLunes60 = screen.getByRole('button', { name: 'Quitar bloque de 60 min en Lunes' });
    const addLunes60 = screen.getByRole('button', { name: 'Agregar bloque de 60 min en Lunes' });

    expect(subLunes60).toBeDisabled();
    await user.click(subLunes25);
    expect(subLunes25).toBeDisabled();
    expect(screen.getByText(/6 bloques/i)).toBeInTheDocument();

    for (let i = 0; i < 6; i += 1) {
      await user.click(addLunes25);
    }
    expect(addLunes25).toBeDisabled();

    for (let i = 0; i < 4; i += 1) {
      await user.click(addLunes60);
    }
    expect(addLunes60).toBeDisabled();

    // Con la semana editada manualmente, ningún preset aparece activo.
    expect(ligeroBtn).toHaveAttribute('aria-pressed', 'false');
    expect(estandarBtn).toHaveAttribute('aria-pressed', 'false');
    expect(intensivoBtn).toHaveAttribute('aria-pressed', 'false');

    // Al guardar, envía los conteos editados en disponibilidad.
    await user.click(screen.getByRole('button', { name: 'Continuar a autopercepción' }));
    await user.click(screen.getByRole('button', { name: 'Guardar entrevista' }));
    await waitFor(() => expect(apiClient.saveEntrevista).toHaveBeenCalledTimes(1));

    const payload = vi.mocked(apiClient.saveEntrevista).mock.calls[0][1];
    const lunesCorta = payload.disponibilidad.find(
      (r) => r.dia_semana === 0 && r.tipo_ranura === 'corta',
    );
    const lunesLarga = payload.disponibilidad.find(
      (r) => r.dia_semana === 0 && r.tipo_ranura === 'larga',
    );
    expect(lunesCorta?.cantidad_ranuras).toBe(6);
    expect(lunesLarga?.cantidad_ranuras).toBe(4);
  });

  it('Paso 2 edita Componentes prácticos con stepper de 40 min/sem y envía bloques × 40', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => ({
        aspirante_id: 'asp-mafer',
        email: 'mafer@estudiamx.test',
        nombre: 'Mafer',
        tema_preferido: 'claro' as const,
        rol: 'aspirante',
        entrevista_completada: false,
      })),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText('Institución'), 'inst-inbal');
    await waitFor(() => expect(screen.getByLabelText('Área / División')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Área / División'), 'area-esmeralda');
    await waitFor(() => expect(screen.getByLabelText('Carrera')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Carrera'), 'car-inbal-av');
    await user.click(screen.getByRole('button', { name: 'Continuar a disponibilidad' }));

    expect(await screen.findByRole('heading', { name: /Paso 2/i })).toBeInTheDocument();
    expect(screen.getByText('3 bloques · 120 min/sem')).toBeInTheDocument();

    const addPractico = screen.getByRole('button', {
      name: 'Agregar bloque práctico de 40 min/semana',
    });
    const subPractico = screen.getByRole('button', {
      name: 'Quitar bloque práctico de 40 min/semana',
    });

    await user.click(addPractico);
    expect(screen.getByText('4 bloques · 160 min/sem')).toBeInTheDocument();

    await user.click(subPractico);
    await user.click(subPractico);
    expect(screen.getByText('2 bloques · 80 min/sem')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Continuar a autopercepción' }));
    await user.click(screen.getByRole('button', { name: 'Guardar entrevista' }));

    await waitFor(() => expect(apiClient.saveEntrevista).toHaveBeenCalledTimes(1));
    expect(vi.mocked(apiClient.saveEntrevista).mock.calls[0][1].cuota_practica_semanal_min).toBe(
      80,
    );
  });

  it('Entrevista inicial en edición preserva cuota práctica previa no múltiplo de 40 sin tocar stepper y la redondea solo al editarla', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const savedEntrevista = {
      completada: true,
      cuota_practica_semanal_min: 90,
      promedio_bachillerato: 8.5,
      contexto_abierto: null,
      tiene_componentes_practicos: true,
      objetivos: [
        {
          id: 'obj-inbal',
          carrera_id: 'car-inbal-av',
          carrera_nombre: 'Artes Visuales (INBAL)',
          institucion_nombre: 'INBAL',
          area_nombre: 'ENPEG La Esmeralda',
          prioridad: 'principal' as const,
          estado: 'activo' as const,
          ventana_inicio: '2027-06-01',
          ventana_fin: '2027-07-15',
          fecha_examen_estimada: '2027-06-15',
        },
      ],
      disponibilidad: [],
      autopercepcion: [],
    };
    const apiClient = createMockApiClient({
      getEntrevista: vi.fn(async () => savedEntrevista),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: /Entrevista inicial/i }));
    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();

    // Sin tocar el stepper práctico, pasar al Paso 2, Paso 3 y guardar preserva exactamente 90 min.
    await user.click(screen.getByRole('button', { name: '2. Disponibilidad' }));
    expect(await screen.findByRole('heading', { name: /Paso 2/i })).toBeInTheDocument();
    expect(screen.getByText(/90 min\/sem/i)).toBeInTheDocument();
    expect(
      screen.getByText(
        'Se conserva exacto si no lo ajustas; al ajustar con − o + se alinea a bloques de 40 min/semana.',
      ),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Continuar a autopercepción' }));
    await user.click(screen.getByRole('button', { name: 'Guardar entrevista' }));

    await waitFor(() => expect(apiClient.saveEntrevista).toHaveBeenCalledTimes(1));
    expect(vi.mocked(apiClient.saveEntrevista).mock.calls[0][1].cuota_practica_semanal_min).toBe(
      90,
    );

    // Al volver a Entrevista inicial y tocar el stepper práctico, se ajusta al múltiplo de 40.
    await user.click(await screen.findByRole('button', { name: /Entrevista inicial/i }));
    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: '2. Disponibilidad' }));
    expect(await screen.findByRole('heading', { name: /Paso 2/i })).toBeInTheDocument();

    await user.click(
      screen.getByRole('button', { name: 'Quitar bloque práctico de 40 min/semana' }),
    );
    expect(screen.getByText('2 bloques · 80 min/sem')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Continuar a autopercepción' }));
    await user.click(screen.getByRole('button', { name: 'Guardar entrevista' }));

    await waitFor(() => expect(apiClient.saveEntrevista).toHaveBeenCalledTimes(2));
    expect(vi.mocked(apiClient.saveEntrevista).mock.calls[1][1].cuota_practica_semanal_min).toBe(
      80,
    );
  });

  it('Entrevista inicial ajusta cuota práctica previa no múltiplo de 40 hacia arriba con + sin disminuir (90 -> 120)', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      getEntrevista: vi.fn(async () => ({
        completada: true,
        cuota_practica_semanal_min: 90,
        promedio_bachillerato: 8.5,
        contexto_abierto: null,
        tiene_componentes_practicos: true,
        objetivos: [
          {
            id: 'obj-inbal',
            carrera_id: 'car-inbal-av',
            carrera_nombre: 'Artes Visuales (INBAL)',
            institucion_nombre: 'INBAL',
            area_nombre: 'ENPEG La Esmeralda',
            prioridad: 'principal' as const,
            estado: 'activo' as const,
            ventana_inicio: '2027-06-01',
            ventana_fin: '2027-07-15',
            fecha_examen_estimada: '2027-06-15',
          },
        ],
        disponibilidad: [],
        autopercepcion: [],
      })),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: /Entrevista inicial/i }));
    await user.click(await screen.findByRole('button', { name: '2. Disponibilidad' }));
    expect(screen.getByText(/90 min\/sem/i)).toBeInTheDocument();

    await user.click(
      screen.getByRole('button', { name: 'Agregar bloque práctico de 40 min/semana' }),
    );
    expect(screen.getByText('3 bloques · 120 min/sem')).toBeInTheDocument();
  });

  it('renderiza Ficha de concepto y Práctica en Modo foco (5 incisos, atasco, cuarentena, Escape y cola offline)', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));

    await user.click(await screen.findByRole('button', { name: 'Consultar Ficha de concepto' }));
    expect(
      await screen.findByRole('heading', { name: 'Pendiente y ecuación de la recta' }),
    ).toBeInTheDocument();
    expect(document.querySelectorAll('.katex').length).toBeGreaterThan(0);

    await user.click(screen.getByRole('button', { name: 'Iniciar práctica en modo foco' }));
    expect(await screen.findByText('Estilo UAM')).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(document.querySelector('.stimulus-svg svg')).not.toBeNull();

    // 5 incisos UAM
    expect(screen.getByRole('radio', { name: /^Opción E\b/ })).toBeInTheDocument();

    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));
    expect(screen.getByRole('radio', { name: /^Opción B\b/ })).toHaveFocus();

    // Precedencia: Escape con inciso enfocado abre guarda sin cerrar en servidor
    await user.keyboard('{Escape}');
    expect(screen.getByRole('dialog', { name: /Pausar y salir de Foco/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Seguir en la práctica' })).toHaveFocus();
    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();

    // Escape estando abierta la guarda la cancela y devuelve el foco al Reactivo en Modo Foco
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByRole('radio', { name: /^Opción B\b/ })).toHaveFocus();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();

    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));

    expect(await screen.findByText('Correcto.')).toBeInTheDocument();
    expect(screen.getByText(/Atasco de tiempo registrado/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Reportar error' }));
    await user.click(screen.getByRole('button', { name: 'Enviar reporte' }));
    expect(await screen.findByText(/Reactivo enviado a cuarentena/i)).toBeInTheDocument();

    // Pulsar "Pausar y salir de Foco" -> confirmar "Pausar y salir" suspende localmente sin cerrar en servidor
    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    expect(screen.getByRole('dialog', { name: /Pausar y salir de Foco/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));

    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(localStorage.getItem('estudiamx:practica_active_session')).not.toBeNull();
    expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(screen.getByText(/Reactivo 1 de 1/i)).toBeInTheDocument();

    // Sanitización de SVG contra XSS
    const cleaned = sanitizeSvgMarkup(
      '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script><rect onload="alert(2)" width="10" height="10"/></svg>',
    );
    expect(cleaned).not.toContain('<script');
    expect(cleaned).not.toContain('onload');
  });

  it('encola intento localmente ante micro-corte de red y sincroniza al recuperar conexión', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      registrarIntentoPractica: vi.fn(async () => {
        throw new TypeError('Failed to fetch');
      }),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' }));

    await user.click(await screen.findByRole('radio', { name: /^Opción B\b/ }));
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));

    expect(
      await screen.findByText(/Sin conexión: intento guardado localmente/i),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));
    await user.click(await screen.findByRole('button', { name: 'Sincronizar pendientes' }));

    expect(apiClient.sincronizarIntentosPractica).toHaveBeenCalledTimes(1);
    expect(await screen.findByText(/Sincronizados 1 intentos pendientes/i)).toBeInTheDocument();
  });

  it('permite mover bloques, completar prácticos, aplicar anti-deuda y recalcular tras pausa', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(await screen.findByText('Taller práctico de dibujo')).toBeInTheDocument();

    const moverButtons = screen.getAllByRole('button', { name: 'Mover' });
    await user.click(moverButtons[0]);
    await user.click(screen.getByRole('button', { name: 'Mar' }));
    expect(apiClient.moverBloque).toHaveBeenCalledWith('valid-token', 'b-practico', {
      dia_semana_destino: 1,
      fecha_destino: '2026-12-15',
    });

    const completarButtons = screen.getAllByRole('button', { name: 'Marcar completado' });
    await user.click(completarButtons[0]);
    expect(apiClient.completarBloque).toHaveBeenCalledWith('valid-token', 'b-practico', {
      duracion_real_minutos: 40,
    });
    expect(await screen.findByText('Completado')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Actualizar semana' }));
    expect(await screen.findByText(/Detectamos 8 días sin actividad/i)).toBeInTheDocument();
    expect(screen.getByText('Omitido')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Recalcular tras pausa' }));
    expect(apiClient.recalcularTrasPausa).toHaveBeenCalledTimes(1);
  });

  it('cursa Diagnóstico en Modo Foco con "No la sé / Saltar" sin cronómetro visible, persiste y limpia snapshot, y resuelve Punto de control', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar bloque' }));

    expect(await screen.findByText('1 de 2')).toBeInTheDocument();
    expect(screen.getByText('Diagnóstico sin cronómetro')).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(localStorage.getItem('estudiamx:diagnostico_active_block')).not.toBeNull();

    await user.click(screen.getByRole('button', { name: 'No la sé / Saltar' }));
    expect(await screen.findByText('2 de 2')).toBeInTheDocument();

    const storedAfterSkip = JSON.parse(
      localStorage.getItem('estudiamx:diagnostico_active_block') ?? 'null',
    );
    expect(storedAfterSkip?.currentIdx).toBe(1);
    expect(storedAfterSkip?.respuestas).toHaveLength(1);
    expect(storedAfterSkip?.timestamp).toBeTruthy();

    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));
    await user.click(screen.getByRole('button', { name: 'Finalizar bloque' }));

    expect(await screen.findByRole('heading', { name: 'Resumen del mini-bloque' })).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(localStorage.getItem('estudiamx:diagnostico_active_block')).toBeNull();
    expect(screen.getByText(/Aciertos: 1 \/ 2 · Saltados: 1/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Reasignar horas' }));
    expect(apiClient.resolverPuntoControl).toHaveBeenCalledWith(
      'valid-token',
      'pc-1',
      'reasignar_horas',
    );
  });

  it('permite etiquetar razón en feedback y superar Entrada de error en Repasar pendientes con variación equivalente', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    // Etiquetado 1-toque desde Práctica
    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' }));
    await user.click(await screen.findByRole('radio', { name: /^Opción B\b/ }));
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));

    await user.click(await screen.findByRole('button', { name: 'Error de lectura / trampa' }));
    expect(apiClient.actualizarEntradaError).toHaveBeenCalledWith('valid-token', 'err-1', {
      razon: 'error_lectura',
      nota_breve: undefined,
    });

    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));

    // Cuaderno de errores: filtros y Repasar pendientes
    await user.click(screen.getByRole('button', { name: 'Cuaderno de errores' }));
    expect(
      await screen.findByText('Calcula el valor de 2x + 1 cuando x = 3.'),
    ).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText('Estado'), 'pendiente');
    expect(apiClient.getErrores).toHaveBeenCalledWith(
      'valid-token',
      expect.objectContaining({ estado: 'pendiente' }),
    );

    await user.click(screen.getByRole('button', { name: /Repasar pendientes \(1\)/i }));
    expect(await screen.findByText('Variación equivalente')).toBeInTheDocument();

    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));
    expect(await screen.findByText('Superada.')).toBeInTheDocument();
  });

  it('ejecuta Simulacro en Modo foco con bandera, mapa, pausa registrada y resumen desacoplado', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Simulacro por Institución/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar Simulacro completo' }));

    expect(await screen.findByLabelText('Tiempo restante')).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(screen.queryByRole('button', { name: 'Pausa de emergencia' })).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Marcar para revisar' }));
    const bandera = screen.getByRole('button', { name: 'Marcado para revisar' });
    // Revisión es ocre (DESIGN §5/§6), nunca la acción primaria azul.
    expect(bandera).toHaveClass('review');
    expect(bandera).not.toHaveClass('primary');

    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));

    // Pausar y salir de Foco abre guarda con aviso explícito de que expira_at sigue corriendo
    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    const pauseDialog = screen.getByRole('dialog', { name: /Pausar y salir de Foco/i });
    expect(pauseDialog).toBeInTheDocument();
    expect(
      within(pauseDialog).getByText(/reloj oficial.*expira_at.*sigue corriendo/i),
    ).toBeInTheDocument();
    expect(apiClient.finalizarSimulacro).not.toHaveBeenCalled();

    // Confirmar pausa guarda progreso + pausa en servidor y localmente, y sale de Foco sin finalizar
    await user.click(within(pauseDialog).getByRole('button', { name: 'Pausar y salir' }));
    await waitFor(() => {
      expect(apiClient.guardarProgresoSimulacro).toHaveBeenCalledWith(
        'valid-token',
        'sim-1',
        expect.objectContaining({
          respuestas: { 'sim-r1': 'B' },
          banderas_revision: ['sim-r1'],
          pausa_emergencia: expect.objectContaining({
            timestamp: expect.any(String),
          }),
        }),
      );
    });
    expect(apiClient.finalizarSimulacro).not.toHaveBeenCalled();
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(localStorage.getItem('estudiamx:simulacro_active')).not.toBeNull();
    expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();

    // Reanudar vuelve a Modo Foco y Finalizar Simulacro pide confirmación antes de calificar
    await user.click(screen.getByRole('button', { name: 'Reanudar' }));
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();

    await user.click(screen.getByRole('button', { name: 'Finalizar Simulacro' }));
    const finishDialog = screen.getByRole('dialog', { name: /Finalizar Simulacro/i });
    expect(finishDialog).toBeInTheDocument();
    expect(apiClient.finalizarSimulacro).not.toHaveBeenCalled();

    // Cancelar Finalizar mantiene al Aspirante en el Reactivo actual
    await user.click(within(finishDialog).getByRole('button', { name: 'Seguir en el Simulacro' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByText('Reactivo 1 de 2')).toBeInTheDocument();

    // Confirmar Finalizar califica y muestra el resumen
    await user.click(screen.getByRole('button', { name: 'Finalizar Simulacro' }));
    const finishDialog2 = screen.getByRole('dialog', { name: /Finalizar Simulacro/i });
    await user.click(within(finishDialog2).getByRole('button', { name: 'Finalizar Simulacro' }));

    expect(await screen.findByRole('heading', { name: 'Resumen del Simulacro' })).toBeInTheDocument();
    expect(apiClient.finalizarSimulacro).toHaveBeenCalledTimes(1);
    expect(screen.getByText('61.4')).toBeInTheDocument();
    expect(screen.getByText(/Pausas de emergencia registradas: 1/i)).toBeInTheDocument();
    expect(screen.getByText('Entradas de error')).toBeInTheDocument();
    expect(screen.queryByText('Enviados a Cuaderno')).toBeNull();
  });

  it('muestra Patrones de fallo activos/resueltos y confirmación explícita de revisión estructural', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    expect(
      await screen.findByText(/Se intercalaron bloques de Álgebra con Física/i),
    ).toBeInTheDocument();
    expect(screen.getByText('Requiere confirmación')).toBeInTheDocument();
    // La propuesta vive dentro de la tarjeta de Reajuste: sin tarjeta anidada.
    expect(document.querySelector('.card .card')).toBeNull();

    await user.click(screen.getByRole('button', { name: 'Confirmar cambios' }));
    expect(apiClient.confirmarRevisionEstructural).toHaveBeenCalledWith(
      'valid-token',
      'reaj-2',
      true,
    );

    await user.click(screen.getByRole('button', { name: 'Cuaderno de errores' }));
    expect(await screen.findByRole('heading', { name: 'Patrones de fallo' })).toBeInTheDocument();
    expect(
      screen.getByText('Practica ejercicios paso a paso en Aritmética básica.'),
    ).toBeInTheDocument();
  });

  it('ancla MaIA a la vista (ayuda de pantalla y duda en Reactivo) y degrada sin bloquear Práctica', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const solicitudes: SolicitudHiloMaia[] = [];
    const apiClient = createMockApiClient({
      streamMaiaHilo: (_token, solicitud) => {
        solicitudes.push(solicitud);
        return (async function* () {
          yield { tipo: 'inicio' as const, limite_turnos: 5, turno: 1 };
          yield {
            tipo: 'no_disponible' as const,
            motivo: 'falla_proveedores',
            mensaje: 'MaIA no está disponible por ahora. Puedes seguir estudiando sin interrupciones.',
          };
        })();
      },
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    // Ayuda breve anclada al encabezado de la vista, discreta y bajo demanda; sin burbuja flotante
    const ayuda = await screen.findByRole('button', { name: '¿Cómo uso esta pantalla?' });
    expect(ayuda).toHaveClass('text');
    expect(ayuda.querySelector('img')).toBeNull();
    expect(document.querySelector('.maia-flotante, [class*="bubble"]')).toBeNull();

    await user.click(screen.getByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' }));
    await screen.findByText('Estilo UAM');

    // En Foco no hay ayuda de pantalla; la duda sobre el Reactivo aparece tras verificar
    expect(screen.queryByRole('button', { name: '¿Cómo uso esta pantalla?' })).toBeNull();
    expect(screen.queryByRole('button', { name: /Preguntar a MaIA sobre este paso/i })).toBeNull();
    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));
    await user.click(
      await screen.findByRole('button', { name: /Preguntar a MaIA sobre este paso/i }),
    );
    await user.type(screen.getByLabelText(/tu duda/i), '¿Por qué es la B?');
    await user.click(screen.getByRole('button', { name: /^preguntar$/i }));

    expect(await screen.findByText(/MaIA no está disponible por ahora/i)).toBeInTheDocument();
    expect(solicitudes[0].contexto.tipo).toBe('reactivo');
    expect(solicitudes[0].contexto.detalle).toContain('Elegiste: B');

    // Con MaiaHilo abierto en Foco: primer Escape cierra MaIA sin abrir guarda ni salir
    await user.keyboard('{Escape}');
    expect(screen.queryByLabelText(/tu duda/i)).not.toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();

    // Segundo Escape sin paneles abiertos sí abre la guarda
    await user.keyboard('{Escape}');
    expect(screen.getByRole('dialog', { name: /Pausar y salir de Foco/i })).toBeInTheDocument();
    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();
  });

  it('respeta precedencia de Escape en Práctica: cierra reporte, MaIA en Ficha y Ficha antes de abrir guarda', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      streamMaiaHilo: () =>
        (async function* () {
          yield { tipo: 'inicio' as const, limite_turnos: 5, turno: 1 };
        })(),
    });

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' }));
    await screen.findByText('Estilo UAM');

    // 1. Reportar error abierto -> Escape cierra el reporte sin abrir guarda
    await user.click(screen.getByRole('button', { name: 'Reportar error' }));
    expect(screen.getByLabelText('Motivo del reporte')).toBeInTheDocument();
    await user.keyboard('{Escape}');
    expect(screen.queryByLabelText('Motivo del reporte')).not.toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

    // 2. Ficha abierta + MaIA dentro de Ficha abierto -> Escape cierra MaIA primero, luego Ficha, luego abre guarda
    await user.click(screen.getByRole('button', { name: 'Ver Ficha de concepto' }));
    expect(
      await screen.findByRole('heading', { name: 'Pendiente y ecuación de la recta' }),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Preguntar a MaIA sobre este Tema/i }));
    expect(screen.getByLabelText(/Tu duda sobre esta vista/i)).toBeInTheDocument();

    await user.keyboard('{Escape}');
    expect(screen.queryByLabelText(/Tu duda sobre esta vista/i)).not.toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: 'Pendiente y ecuación de la recta' }),
    ).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

    await user.keyboard('{Escape}');
    expect(
      screen.queryByRole('heading', { name: 'Pendiente y ecuación de la recta' }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

    await user.keyboard('{Escape}');
    expect(screen.getByRole('dialog', { name: /Pausar y salir de Foco/i })).toBeInTheDocument();
    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();

    // Cancelar guarda con Escape devuelve el foco al Reactivo y sale limpio al confirmar
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('muestra Sesión en pausa sin re-entrar automáticamente tras remontar, reanuda en el reactivo exacto y pide confirmación al cerrar', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      iniciarPractica: vi.fn(async () => ({
        practica_sesion_id: 'ps-multi',
        tema_id: 'tema-arit',
        tema_nombre: 'Aritmética básica',
        bloque_id: null,
        ficha_disponible: false,
        reactivos: [
          {
            id: 'r-1',
            tema_id: 'tema-arit',
            examen_referencia_nombre: 'UAM División CAD',
            estilo_etiqueta: 'Estilo UAM',
            num_incisos: 4,
            tiempo_objetivo_seg: 60,
            enunciado_md: 'Primer reactivo de la sesión.',
            estimulo_tipo: 'ninguno' as const,
            estimulo_contenido: null,
            opciones: [
              { clave: 'A', texto_md: '1' },
              { clave: 'B', texto_md: '2' },
              { clave: 'C', texto_md: '3' },
              { clave: 'D', texto_md: '4' },
            ],
          },
          {
            id: 'r-2',
            tema_id: 'tema-arit',
            examen_referencia_nombre: 'UAM División CAD',
            estilo_etiqueta: 'Estilo UAM',
            num_incisos: 4,
            tiempo_objetivo_seg: 60,
            enunciado_md: 'Segundo reactivo de la sesión.',
            estimulo_tipo: 'ninguno' as const,
            estimulo_contenido: null,
            opciones: [
              { clave: 'A', texto_md: '5' },
              { clave: 'B', texto_md: '6' },
              { clave: 'C', texto_md: '7' },
              { clave: 'D', texto_md: '8' },
            ],
          },
        ],
      })),
    });

    const firstRender = render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' }));

    expect(await screen.findByText('Primer reactivo de la sesión.')).toBeInTheDocument();
    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));
    await user.click(await screen.findByRole('button', { name: 'Siguiente reactivo' }));

    expect(await screen.findByText('Segundo reactivo de la sesión.')).toBeInTheDocument();
    expect(screen.getByText('Reactivo 2 de 2')).toBeInTheDocument();

    // Pausar y salir de Foco en el reactivo 2
    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));
    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();
    expect(document.querySelector('.shell-app.focus')).toBeNull();

    // Simular recarga / regreso a Práctica: NO re-entra automáticamente a Modo Foco
    firstRender.unmount();
    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));

    expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(screen.getByText('Reactivo 2 de 2')).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(auditSemantics()).toEqual([]);

    // Reanudar vuelve exactamente al reactivo 2 en Modo Foco
    await user.click(screen.getByRole('button', { name: 'Reanudar' }));
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(await screen.findByText('Segundo reactivo de la sesión.')).toBeInTheDocument();
    expect(screen.getByText('Reactivo 2 de 2')).toBeInTheDocument();

    // Pausar de nuevo y probar Cerrar sesión con confirmación
    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));

    await user.click(await screen.findByRole('button', { name: 'Cerrar sesión de práctica' }));
    expect(
      screen.getByRole('dialog', { name: /Cerrar esta sesión de práctica/i }),
    ).toBeInTheDocument();
    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();

    // Cancelar conserva la sesión en pausa y el snapshot
    await user.click(screen.getByRole('button', { name: 'Conservar en pausa' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(localStorage.getItem('estudiamx:practica_active_session')).not.toBeNull();

    // Confirmar Cerrar sesión cierra parcialmente en servidor y limpia snapshot
    await user.click(screen.getByRole('button', { name: 'Cerrar sesión de práctica' }));
    const dialog = screen.getByRole('dialog', { name: /Cerrar esta sesión de práctica/i });
    await user.click(within(dialog).getByRole('button', { name: 'Cerrar sesión de práctica' }));

    await waitFor(() => {
      expect(apiClient.cerrarPractica).toHaveBeenCalledWith('valid-token', 'ps-multi', false);
    });
    expect(localStorage.getItem('estudiamx:practica_active_session')).toBeNull();
    expect(screen.queryByRole('heading', { name: 'Sesión en pausa' })).not.toBeInTheDocument();
    expect(await screen.findByText(/Sesión guardada sin penalización/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Iniciar práctica en modo foco' })).toBeInTheDocument();
  });

  it('Diagnóstico: Pausar y salir de Foco + Escape con guarda, muestra Sesión en pausa tras remontar sin re-entrar automáticamente y reanuda en el reactivo exacto', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    const firstRender = render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar bloque' }));

    expect(await screen.findByText('1 de 2')).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();

    // Contesta el primer reactivo y avanza al segundo
    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));
    await user.click(screen.getByRole('button', { name: 'Siguiente' }));
    expect(await screen.findByText('2 de 2')).toBeInTheDocument();

    // Escape abre la guarda compartida y otro Escape la cancela sin salir de Foco
    await user.keyboard('{Escape}');
    expect(screen.getByRole('dialog', { name: /Pausar y salir de Foco/i })).toBeInTheDocument();
    expect(apiClient.completarDiagnosticoBloque).not.toHaveBeenCalled();

    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();

    // Pausar y salir de Foco -> confirmar guarda -> sale de Foco preservando snapshot local sin completar
    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    expect(screen.getByRole('dialog', { name: /Pausar y salir de Foco/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));

    expect(apiClient.completarDiagnosticoBloque).not.toHaveBeenCalled();
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(localStorage.getItem('estudiamx:diagnostico_active_block')).not.toBeNull();
    expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(screen.getByText('Reactivo 2 de 2')).toBeInTheDocument();

    // Al remontar y volver a Diagnóstico: NO re-entra automáticamente a Modo Foco
    firstRender.unmount();
    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));

    expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(screen.getByText('Reactivo 2 de 2')).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(auditSemantics()).toEqual([]);

    // Reanudar vuelve exactamente al Reactivo 2 en Modo Foco y al finalizar envía todas las respuestas acumuladas
    await user.click(screen.getByRole('button', { name: 'Reanudar' }));
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(await screen.findByText('2 de 2')).toBeInTheDocument();
    expect(screen.getByText('Álgebra lineal')).toBeInTheDocument();

    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));
    await user.click(screen.getByRole('button', { name: 'Finalizar bloque' }));

    await waitFor(() => {
      expect(apiClient.completarDiagnosticoBloque).toHaveBeenCalledTimes(1);
    });
    const [, bloqueId, respuestasSent] = vi.mocked(apiClient.completarDiagnosticoBloque).mock.calls[0];
    expect(bloqueId).toBe('db-1');
    expect(respuestasSent).toHaveLength(2);
    expect(respuestasSent[0]).toMatchObject({
      reactivo_id: 'r-1',
      opcion_elegida: 'B',
      saltado: false,
    });
    expect(respuestasSent[1]).toMatchObject({
      reactivo_id: 'r-2',
      opcion_elegida: 'B',
      saltado: false,
    });
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(localStorage.getItem('estudiamx:diagnostico_active_block')).toBeNull();
  });

  it('Diagnóstico: Descartar mini-bloque en pausa pide confirmación y limpia el snapshot local', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar bloque' }));
    expect(await screen.findByText('1 de 2')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));

    expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();

    // Abrir guarda de Descartar y cancelar conserva la sesión en pausa
    await user.click(screen.getByRole('button', { name: 'Descartar' }));
    const confirmDialog = screen.getByRole('dialog', {
      name: /Descartar este mini-bloque/i,
    });
    expect(confirmDialog).toBeInTheDocument();
    await user.click(within(confirmDialog).getByRole('button', { name: 'Conservar en pausa' }));

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(localStorage.getItem('estudiamx:diagnostico_active_block')).not.toBeNull();

    // Confirmar Descartar limpia snapshot local y permite iniciar otro bloque
    await user.click(screen.getByRole('button', { name: 'Descartar' }));
    const confirmDialog2 = screen.getByRole('dialog', {
      name: /Descartar este mini-bloque/i,
    });
    await user.click(within(confirmDialog2).getByRole('button', { name: 'Descartar mini-bloque' }));

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Sesión en pausa' })).not.toBeInTheDocument();
    expect(localStorage.getItem('estudiamx:diagnostico_active_block')).toBeNull();
    expect(apiClient.completarDiagnosticoBloque).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Iniciar bloque' })).toBeEnabled();
  });

  it('al volver a Simulacro con snapshot vigente muestra Sesión en pausa con tiempo en vivo, reanuda en el reactivo exacto y confirma Finalizar', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    const firstRender = render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Simulacro por Institución/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar Simulacro completo' }));

    expect(await screen.findByText('Reactivo 1 de 2')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Siguiente' }));
    expect(screen.getByText('Reactivo 2 de 2')).toBeInTheDocument();
    expect(screen.getByText(/Simulacro pregunta 2/i)).toBeInTheDocument();

    await user.click(screen.getByRole('radio', { name: /^Opción B\b/ }));

    // Pausar y salir de Foco en el Reactivo 2
    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));
    expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(apiClient.finalizarSimulacro).not.toHaveBeenCalled();

    // Regresar a Simulacro tras remontar: NO re-entra automáticamente a Modo Foco
    firstRender.unmount();
    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Simulacro por Institución/i }));

    expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(screen.getByText(/Reactivo 2 de 2/i)).toBeInTheDocument();
    expect(screen.getByLabelText('Tiempo restante')).toHaveTextContent(/\d{2}:\d{2}:\d{2}/);
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(auditSemantics()).toEqual([]);

    // Reanudar vuelve exactamente al Reactivo 2 con la opción B conservada
    await user.click(screen.getByRole('button', { name: 'Reanudar' }));
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(screen.getByText('Reactivo 2 de 2')).toBeInTheDocument();
    expect(screen.getByText(/Simulacro pregunta 2/i)).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: /^Opción B\b/ })).toBeChecked();

    // Pausar de nuevo y probar Finalizar Simulacro desde la tarjeta pausada con confirmación
    await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));

    await user.click(await screen.findByRole('button', { name: 'Finalizar Simulacro' }));
    const dialog = screen.getByRole('dialog', { name: /Finalizar Simulacro/i });
    expect(dialog).toBeInTheDocument();
    expect(apiClient.finalizarSimulacro).not.toHaveBeenCalled();

    // Cancelar conserva en pausa y mantiene el snapshot
    await user.click(within(dialog).getByRole('button', { name: 'Conservar en pausa' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
    expect(localStorage.getItem('estudiamx:simulacro_active')).not.toBeNull();

    // Confirmar envía y califica con las respuestas guardadas
    await user.click(screen.getByRole('button', { name: 'Finalizar Simulacro' }));
    const dialog2 = screen.getByRole('dialog', { name: /Finalizar Simulacro/i });
    await user.click(within(dialog2).getByRole('button', { name: 'Finalizar Simulacro' }));

    expect(await screen.findByRole('heading', { name: 'Resumen del Simulacro' })).toBeInTheDocument();
    expect(apiClient.finalizarSimulacro).toHaveBeenCalledWith('valid-token', 'sim-1', {
      respuestas: { 'sim-r2': 'B' },
      corte_por_tiempo: false,
    });
    expect(localStorage.getItem('estudiamx:simulacro_active')).toBeNull();
  });

  it('al volver a Simulacro con snapshot expirado realiza corte por tiempo sin entrar a Foco ni mostrar tarjeta reanudable', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient({
      finalizarSimulacro: vi.fn(async () => ({
        simulacro_id: 'sim-expired',
        estado: 'corte_automatico' as const,
        aciertos: 1,
        total_reactivos: 2,
        porcentaje_aciertos: 50,
        puntaje_ponderado: null,
        detalle_ponderacion: null,
        pausas_emergencia: [],
        desglose_materias: [],
        errores_enviados_cuaderno: 1,
      })),
    });

    localStorage.setItem(
      'estudiamx:simulacro_active',
      JSON.stringify({
        session: {
          simulacro_id: 'sim-expired',
          examen_id: 'ex-1',
          examen_nombre: 'División CAD',
          institucion_nombre: 'UAM',
          num_incisos: 5,
          duracion_oficial_min: 120,
          total_reactivos: 2,
          iniciado_at: new Date(Date.now() - 7_260_000).toISOString(),
          expira_at: new Date(Date.now() - 60_000).toISOString(),
          reactivos: [
            {
              id: 'sim-r1',
              orden: 1,
              tema_id: 'tema-recta',
              materia_id: 'mat-mat',
              materia_nombre: 'Matemáticas',
              enunciado_md: 'Pregunta 1',
              estimulo_tipo: 'ninguno',
              estimulo_contenido: null,
              opciones: [
                { clave: 'A', texto_md: '1' },
                { clave: 'B', texto_md: '2' },
              ],
            },
            {
              id: 'sim-r2',
              orden: 2,
              tema_id: 'tema-recta',
              materia_id: 'mat-mat',
              materia_nombre: 'Matemáticas',
              enunciado_md: 'Pregunta 2',
              estimulo_tipo: 'ninguno',
              estimulo_contenido: null,
              opciones: [
                { clave: 'A', texto_md: '3' },
                { clave: 'B', texto_md: '4' },
              ],
            },
          ],
          frescura_resumen: { nunca_vistos: 2, variaciones: 0, reutilizados: 0 },
        },
        respuestas: { 'sim-r1': 'A' },
        banderas: [],
        currentIdx: 1,
      }),
    );

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Simulacro por Institución/i }));

    expect(await screen.findByRole('heading', { name: 'Resumen del Simulacro' })).toBeInTheDocument();
    expect(screen.getByText('Corte automático')).toBeInTheDocument();
    expect(apiClient.finalizarSimulacro).toHaveBeenCalledWith('valid-token', 'sim-expired', {
      respuestas: { 'sim-r1': 'A' },
      corte_por_tiempo: true,
    });
    expect(document.querySelector('.shell-app.focus')).toBeNull();
    expect(screen.queryByRole('heading', { name: 'Sesión en pausa' })).not.toBeInTheDocument();
    expect(localStorage.getItem('estudiamx:simulacro_active')).toBeNull();
  });
});

/** Auditoría estática de semántica accesible sobre el DOM renderizado. */
function auditSemantics(root: ParentNode = document): string[] {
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

describe('Auditoría de accesibilidad (ticket 11)', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.setAttribute('data-theme', 'claro');
  });

  const session = { accessToken: 'valid-token', email: 'mafer@estudiamx.test' };

  it('acceso: campos con etiqueta, errores enlazados y sin problemas semánticos', async () => {
    const user = userEvent.setup();
    render(<App authClient={createMockAuthClient(null)} apiClient={createMockApiClient()} />);
    await user.click(await screen.findByRole('button', { name: 'Iniciar sesión' }));
    expect(auditSemantics()).toEqual([]);
    expect(document.querySelector('main, [role="main"]')).not.toBeNull();
  });

  it('shell: landmarks, enlace de salto, aria-current y foco enviado al contenido', async () => {
    const user = userEvent.setup();
    render(<App authClient={createMockAuthClient(session)} apiClient={createMockApiClient()} />);
    await screen.findByRole('button', { name: 'Plan de estudio' });

    expect(screen.getByRole('main')).toBeInTheDocument();
    expect(screen.getAllByRole('navigation').length).toBeGreaterThan(0);
    expect(screen.getByRole('button', { name: 'Plan de estudio' })).toHaveAttribute('aria-current', 'page');
    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1);

    // El enlace de salto es el primer elemento enfocable con Tab.
    await user.tab();
    expect(screen.getByRole('link', { name: 'Ir al contenido principal' })).toHaveFocus();
    expect(auditSemantics()).toEqual([]);
  });

  it('recorre cada destino y vista sin controles anónimos ni ids duplicados', async () => {
    const user = userEvent.setup();
    render(<App authClient={createMockAuthClient(session)} apiClient={createMockApiClient()} />);
    await screen.findByRole('button', { name: 'Plan de estudio' });

    const rail = ['Plan de estudio', 'Práctica', 'Cuaderno de errores', 'Material personal'];
    for (const dest of rail) {
      await user.click(screen.getByRole('button', { name: dest }));
      const rows = Array.from(document.querySelectorAll<HTMLButtonElement>('.master-list .listitem'));
      if (rows.length === 0) {
        await waitFor(() => expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1));
        // Deja resolver cargas asíncronas de la vista.
        await new Promise((r) => setTimeout(r, 0));
        expect({ dest, item: 'single', problems: auditSemantics() }).toEqual({
          dest,
          item: 'single',
          problems: [],
        });
        expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1);
        expect(screen.getByRole('main')).toBeInTheDocument();
        expect(document.querySelector('.master')).toBeNull();
        continue;
      }
      for (let i = 0; i < rows.length; i += 1) {
        const fresh = Array.from(document.querySelectorAll<HTMLButtonElement>('.master-list .listitem'));
        await user.click(fresh[i]);
        await waitFor(() => expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1));
        // Deja resolver cargas asíncronas de la vista.
        await new Promise((r) => setTimeout(r, 0));
        const problems = auditSemantics();
        expect({ dest, item: fresh[i].textContent, problems }).toEqual({
          dest,
          item: fresh[i].textContent,
          problems: [],
        });
        expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1);
        expect(screen.getByRole('main')).toBeInTheDocument();
        // Una sola fila marcada como actual en el maestro.
        expect(document.querySelectorAll('.master-list [aria-current]')).toHaveLength(1);
      }
    }
  });

  it('Simulacro en Foco: mapa con nombres con estado, aria-current y Escape no pierde el Intento', async () => {
    const user = userEvent.setup();
    const apiClient = createMockApiClient();
    render(<App authClient={createMockAuthClient(session)} apiClient={apiClient} />);
    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Simulacro por Institución/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar Simulacro completo' }));
    await screen.findByLabelText('Tiempo restante');

    expect(auditSemantics()).toEqual([]);
    expect(document.querySelectorAll('[aria-current="true"], [aria-current="step"], [aria-current="location"]').length).toBeGreaterThan(0);
    // El grupo de incisos es un radiogroup con nombre.
    expect(screen.getAllByRole('radio').length).toBeGreaterThanOrEqual(4);
    expect(screen.getAllByRole('radio').every((r) => r.closest('fieldset, [role="radiogroup"]'))).toBe(true);

    // Navegación por teclado dentro de los incisos: flechas cambian la selección.
    const first = screen.getAllByRole('radio')[0];
    first.focus();
    await user.keyboard('{ArrowDown}');
    expect(screen.getAllByRole('radio')[1]).toHaveFocus();
    expect(screen.getAllByRole('radio')[1]).toBeChecked();

    // Escape abre la guarda compartida con aviso de reloj oficial (expira_at) sin finalizar ni salir
    await user.keyboard('{Escape}');
    const dialog = screen.getByRole('dialog', { name: /Pausar y salir de Foco/i });
    expect(dialog).toBeInTheDocument();
    expect(
      within(dialog).getByText(/reloj oficial.*expira_at.*sigue corriendo/i),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Seguir en el Simulacro' })).toHaveFocus();
    expect(apiClient.finalizarSimulacro).not.toHaveBeenCalled();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();

    // Escape estando abierta la guarda la cancela y devuelve el foco y el Intento intactos
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getAllByRole('radio')[1]).toHaveFocus();
    expect(screen.getAllByRole('radio')[1]).toBeChecked();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
  });

  it('Patrones y ajustes: estados con etiqueta textual (no solo color)', async () => {
    render(<App authClient={createMockAuthClient(session)} apiClient={createMockApiClient()} />);
    await screen.findByText('Requiere confirmación');
    expect(auditSemantics()).toEqual([]);
    document.querySelectorAll('.state-badge').forEach((b) => {
      expect((b.textContent ?? '').trim().length).toBeGreaterThan(0);
    });
  });

  it('Entrevista inicial (Pasos 1, 2 y 3): selectores, steppers y controles sin fallos semánticos', async () => {
    const user = userEvent.setup();
    const apiClient = createMockApiClient({
      getMe: vi.fn(async () => ({
        aspirante_id: 'asp-mafer',
        email: 'mafer@estudiamx.test',
        nombre: 'Mafer',
        tema_preferido: 'claro' as const,
        rol: 'aspirante',
        entrevista_completada: false,
      })),
    });

    render(<App authClient={createMockAuthClient(session)} apiClient={apiClient} />);
    expect(await screen.findByRole('heading', { name: /Paso 1/i })).toBeInTheDocument();
    expect(auditSemantics()).toEqual([]);

    await user.selectOptions(screen.getByLabelText('Institución'), 'inst-inbal');
    await waitFor(() => expect(screen.getByLabelText('Área / División')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Área / División'), 'area-esmeralda');
    await waitFor(() => expect(screen.getByLabelText('Carrera')).toBeEnabled());
    await user.selectOptions(screen.getByLabelText('Carrera'), 'car-inbal-av');
    await user.click(screen.getByRole('button', { name: 'Agregar objetivo' }));
    expect(auditSemantics()).toEqual([]);

    await user.click(screen.getByRole('button', { name: 'Continuar a disponibilidad' }));
    expect(await screen.findByRole('heading', { name: /Paso 2/i })).toBeInTheDocument();
    expect(auditSemantics()).toEqual([]);

    await user.click(screen.getByRole('button', { name: 'Continuar a autopercepción' }));
    expect(await screen.findByRole('heading', { name: /Paso 3/i })).toBeInTheDocument();
    expect(auditSemantics()).toEqual([]);
  });
});

describe('Contexto y foco de navegación (ticket 11)', () => {
  const session = { accessToken: 'valid-token', email: 'mafer@estudiamx.test' };

  it('actualiza document.title con la vista activa para lectores de pantalla', async () => {
    const user = userEvent.setup();
    render(<App authClient={createMockAuthClient(session)} apiClient={createMockApiClient()} />);
    await screen.findByRole('button', { name: 'Plan de estudio' });
    const h1 = () => screen.getByRole('heading', { level: 1 }).textContent ?? '';
    await waitFor(() => expect(document.title).toBe(`${h1()} · estudIAmx`));
    await user.click(screen.getByRole('button', { name: 'Práctica' }));
    await waitFor(() => expect(document.title).toBe(`${h1()} · estudIAmx`));
  });

  it('en vista compacta, al elegir una fila del maestro el foco pasa al contenido principal', async () => {
    const user = userEvent.setup();
    render(<App authClient={createMockAuthClient(session)} apiClient={createMockApiClient()} />);
    await screen.findByRole('button', { name: 'Plan de estudio' });
    const real = window.getComputedStyle.bind(window);
    const spy = vi.spyOn(window, 'getComputedStyle').mockImplementation((el, pseudo) => {
      const cs = real(el, pseudo);
      if ((el as Element).classList?.contains('master')) {
        return new Proxy(cs, { get: (t, p) => (p === 'display' ? 'none' : Reflect.get(t, p)) }) as CSSStyleDeclaration;
      }
      return cs;
    });
    try {
      const rows = Array.from(document.querySelectorAll<HTMLButtonElement>('.master-list .listitem'));
      await user.click(rows[1]);
      await waitFor(() => expect(screen.getByRole('main')).toHaveFocus());
    } finally {
      spy.mockRestore();
    }
  });

  it('en pantalla ancha, elegir una fila no roba el foco al maestro', async () => {
    const user = userEvent.setup();
    render(<App authClient={createMockAuthClient(session)} apiClient={createMockApiClient()} />);
    await screen.findByRole('button', { name: 'Plan de estudio' });
    const rows = Array.from(document.querySelectorAll<HTMLButtonElement>('.master-list .listitem'));
    await user.click(rows[1]);
    expect(screen.getByRole('main')).not.toHaveFocus();
  });
});

describe('Estabilidad de sesión al volver de otra pestaña', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  function createEmittableAuthClient(initialSession: AuthSession) {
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

  it('no muestra "Verificando sesión…" ni saca de Práctica en Modo foco cuando onAuthStateChange re-emite la misma sesión', async () => {
    const user = userEvent.setup();
    const initialSession: AuthSession = {
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
      debeDefinirPassword: false,
    };
    const { authClient, emit } = createEmittableAuthClient(initialSession);
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' }));

    expect(await screen.findByText('Estilo UAM')).toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();

    const opcionB = screen.getByRole('radio', { name: /^Opción B\b/ });
    await user.click(opcionB);
    expect(opcionB).toBeChecked();

    const getMeCallsBefore = (apiClient.getMe as ReturnType<typeof vi.fn>).mock.calls.length;

    act(() => {
      emit({ ...initialSession });
    });

    expect(screen.queryByText('Verificando sesión…')).not.toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(screen.getByText('Estilo UAM')).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: /^Opción B\b/ })).toBeChecked();
    expect((apiClient.getMe as ReturnType<typeof vi.fn>).mock.calls.length).toBe(getMeCallsBefore);
  });

  it('actualiza el accessToken en silencio al refrescar sesión sin desmontar Práctica en Modo foco', async () => {
    const user = userEvent.setup();
    const initialSession: AuthSession = {
      accessToken: 'token-v1',
      email: 'mafer@estudiamx.test',
      debeDefinirPassword: false,
    };
    const { authClient, emit } = createEmittableAuthClient(initialSession);
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));
    await user.click(await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' }));

    expect(await screen.findByText('Estilo UAM')).toBeInTheDocument();
    const opcionB = screen.getByRole('radio', { name: /^Opción B\b/ });
    await user.click(opcionB);
    expect(opcionB).toBeChecked();

    act(() => {
      emit({ ...initialSession, accessToken: 'token-v2-refreshed' });
    });

    expect(screen.queryByText('Verificando sesión…')).not.toBeInTheDocument();
    expect(document.querySelector('.shell-app.focus')).not.toBeNull();
    expect(screen.getByRole('radio', { name: /^Opción B\b/ })).toBeChecked();

    // Verifica que la siguiente petición usa el token refrescado
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));
    await waitFor(() =>
      expect(apiClient.registrarIntentoPractica).toHaveBeenCalledWith(
        'token-v2-refreshed',
        'ps-1',
        expect.objectContaining({ opcion_elegida: 'B' }),
      ),
    );
  });
});

describe('Cuaderno de errores compacto (ticket 05)', () => {
  const session = { accessToken: 'valid-token', email: 'mafer@estudiamx.test' };

  function makeErroresApiClient() {
    const apiClient = createMockApiClient();
    const entradas = [
      {
        id: 'err-1',
        reactivo_id: 'r-unam-1',
        reactivo_enunciado_resumen: 'Resuelve 3x - 6 = 0.',
        tema_id: 'tema-alg',
        tema_nombre: 'Álgebra',
        materia_id: 'mat-mat',
        materia_nombre: 'Matemáticas',
        institucion_id: 'inst-unam',
        institucion_nombre: 'UNAM',
        estado: 'pendiente' as const,
        razon: null,
        nota_breve: null,
        veces_fallado: 2,
        ultimo_fallo_at: '2026-12-10T10:00:00Z',
        elegible_repaso_at: '2026-12-11T10:00:00Z',
        es_elegible_ahora: true,
      },
      {
        id: 'err-2',
        reactivo_id: 'r-ipn-2',
        reactivo_enunciado_resumen: 'Calcula la velocidad media.',
        tema_id: 'tema-cin',
        tema_nombre: 'Cinemática',
        materia_id: 'mat-fis',
        materia_nombre: 'Física',
        institucion_id: null,
        institucion_nombre: null,
        estado: 'superada' as const,
        razon: 'error_lectura' as const,
        nota_breve: 'Leer dos veces el enunciado',
        veces_fallado: 1,
        ultimo_fallo_at: '2026-12-09T10:00:00Z',
        elegible_repaso_at: '2026-12-10T10:00:00Z',
        es_elegible_ahora: false,
      },
    ];
    apiClient.getErrores = vi.fn(async () => ({
      total_pendientes: 1,
      total_elegibles_repaso: 1,
      total_superadas: 1,
      entradas,
    }));
    apiClient.actualizarEntradaError = vi.fn(async (_token, entradaId, payload) => {
      const current = entradas.find((e) => e.id === entradaId)!;
      return {
        ...current,
        razon: payload.razon !== undefined ? payload.razon : current.razon,
        nota_breve: payload.nota_breve !== undefined ? payload.nota_breve : current.nota_breve,
      };
    });
    return apiClient;
  }

  it('en reposo muestra solo resumen, píldora de razón o Sin clasificar, indicador de nota y botón Clasificar o Editar sin controles de edición', async () => {
    const user = userEvent.setup();
    const apiClient = makeErroresApiClient();
    render(<App authClient={createMockAuthClient(session)} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Cuaderno de errores' }));
    expect(await screen.findByText('Resuelve 3x - 6 = 0.')).toBeInTheDocument();

    const entries = Array.from(document.querySelectorAll<HTMLElement>('.cuaderno-entry'));
    expect(entries).toHaveLength(2);

    const row1 = within(entries[0]);
    expect(row1.getByText('Matemáticas · Álgebra · UNAM')).toBeInTheDocument();
    expect(row1.getByText('Resuelve 3x - 6 = 0.')).toBeInTheDocument();
    expect(row1.getByText('Fallos: 2')).toBeInTheDocument();
    expect(row1.getByText('Pendiente')).toBeInTheDocument();
    expect(row1.getByText('Sin clasificar')).toBeInTheDocument();
    expect(row1.queryByText('Con nota')).not.toBeInTheDocument();
    expect(row1.getByRole('button', { name: 'Clasificar' })).toHaveAttribute('aria-expanded', 'false');

    const row2 = within(entries[1]);
    expect(row2.getByText('Física · Cinemática')).toBeInTheDocument();
    expect(row2.getByText('Calcula la velocidad media.')).toBeInTheDocument();
    expect(row2.getByText('Fallos: 1')).toBeInTheDocument();
    expect(row2.getByText('Superada')).toBeInTheDocument();
    expect(row2.getByText('Error de lectura / trampa')).toBeInTheDocument();
    expect(row2.getByText('Con nota')).toBeInTheDocument();
    expect(row2.getByRole('button', { name: 'Editar' })).toHaveAttribute('aria-expanded', 'false');

    // Los 5 botones de razón y el campo de nota no se muestran hasta abrir una fila.
    expect(screen.queryByRole('group', { name: 'Razón del fallo' })).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Nota breve')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Guardar nota' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Listo' })).not.toBeInTheDocument();
  });

  it('abre una sola fila a la vez (acordeón) y cierra con Listo o Escape devolviendo el foco al disparador', async () => {
    const user = userEvent.setup();
    const apiClient = makeErroresApiClient();
    render(<App authClient={createMockAuthClient(session)} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Cuaderno de errores' }));
    expect(await screen.findByText('Resuelve 3x - 6 = 0.')).toBeInTheDocument();

    const entries = Array.from(document.querySelectorAll<HTMLElement>('.cuaderno-entry'));
    const row1 = within(entries[0]);
    const row2 = within(entries[1]);

    const trigger1 = row1.getByRole('button', { name: 'Clasificar' });
    const trigger2 = row2.getByRole('button', { name: 'Editar' });

    await user.click(trigger1);
    expect(trigger1).toHaveAttribute('aria-expanded', 'true');
    expect(row1.getByRole('group', { name: 'Razón del fallo' })).toBeInTheDocument();
    expect(row1.getAllByRole('button', { name: /No sabía|Error de|Confusión|Falta de tiempo/ })).toHaveLength(5);
    expect(row1.getByLabelText('Nota breve')).toBeInTheDocument();
    expect(row1.getByRole('button', { name: 'Guardar nota' })).toBeInTheDocument();
    expect(row1.getByRole('button', { name: 'Listo' })).toBeInTheDocument();

    // Abrir la segunda fila cierra automáticamente la primera.
    await user.click(trigger2);
    expect(trigger1).toHaveAttribute('aria-expanded', 'false');
    expect(row1.queryByRole('group', { name: 'Razón del fallo' })).not.toBeInTheDocument();
    expect(trigger2).toHaveAttribute('aria-expanded', 'true');
    expect(row2.getByLabelText('Nota breve')).toHaveValue('Leer dos veces el enunciado');

    // Escape dentro de la fila expandida la pliega y devuelve el foco al botón disparador.
    const nota2 = row2.getByLabelText('Nota breve');
    nota2.focus();
    await user.keyboard('{Escape}');
    expect(trigger2).toHaveAttribute('aria-expanded', 'false');
    expect(row2.queryByLabelText('Nota breve')).not.toBeInTheDocument();
    expect(trigger2).toHaveFocus();

    // Listo también pliega la fila y devuelve el foco al botón disparador.
    await user.click(trigger1);
    await user.click(row1.getByRole('button', { name: 'Listo' }));
    expect(trigger1).toHaveAttribute('aria-expanded', 'false');
    expect(row1.queryByLabelText('Nota breve')).not.toBeInTheDocument();
    expect(trigger1).toHaveFocus();
  });

  it('guarda la razón por PATCH manteniendo la fila abierta y aísla el estado de carga por fila', async () => {
    const user = userEvent.setup();
    const apiClient = makeErroresApiClient();
    let resolvePatch!: (value: Awaited<ReturnType<ApiClient['actualizarEntradaError']>>) => void;
    apiClient.actualizarEntradaError = vi.fn(
      () =>
        new Promise<Awaited<ReturnType<ApiClient['actualizarEntradaError']>>>((resolve) => {
          resolvePatch = resolve;
        }),
    );

    render(<App authClient={createMockAuthClient(session)} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Cuaderno de errores' }));
    expect(await screen.findByText('Resuelve 3x - 6 = 0.')).toBeInTheDocument();

    const entries = Array.from(document.querySelectorAll<HTMLElement>('.cuaderno-entry'));
    const row1 = within(entries[0]);
    const row2 = within(entries[1]);

    await user.click(row1.getByRole('button', { name: 'Clasificar' }));
    await user.click(row1.getByRole('button', { name: 'Error de procedimiento / cálculo' }));

    expect(apiClient.actualizarEntradaError).toHaveBeenCalledWith('valid-token', 'err-1', {
      razon: 'error_procedimiento',
    });

    // Mientras PATCH está pendiente en fila 1: solo los controles de fila 1 se bloquean.
    expect(row1.getByRole('button', { name: 'Error de procedimiento / cálculo' })).toBeDisabled();
    expect(row1.getByLabelText('Nota breve')).toBeDisabled();
    expect(row1.getByRole('button', { name: 'Guardar nota' })).toBeDisabled();
    expect(screen.getByRole('button', { name: /^Repasar pendientes \(1\)/i })).toBeEnabled();
    expect(row2.getByRole('button', { name: 'Editar' })).toBeEnabled();

    // Resuelve el PATCH mientras seguimos en fila 1.
    await act(async () => {
      resolvePatch({
        id: 'err-1',
        reactivo_id: 'r-unam-1',
        reactivo_enunciado_resumen: 'Resuelve 3x - 6 = 0.',
        tema_id: 'tema-alg',
        tema_nombre: 'Álgebra',
        materia_id: 'mat-mat',
        materia_nombre: 'Matemáticas',
        institucion_id: 'inst-unam',
        institucion_nombre: 'UNAM',
        estado: 'pendiente',
        razon: 'error_procedimiento',
        nota_breve: null,
        veces_fallado: 2,
        ultimo_fallo_at: '2026-12-10T10:00:00Z',
        elegible_repaso_at: '2026-12-11T10:00:00Z',
        es_elegible_ahora: true,
      });
    });

    // La fila permanece abierta para añadir nota enseguida y actualiza su estado.
    expect(row1.getByLabelText('Nota breve')).toBeInTheDocument();
    expect(row1.getByLabelText('Nota breve')).toBeEnabled();
    expect(row1.getByRole('button', { name: 'Editar' })).toHaveAttribute('aria-expanded', 'true');
    expect(row1.getAllByText('Error de procedimiento / cálculo').length).toBeGreaterThanOrEqual(2);
    expect(row1.getByRole('button', { name: 'Error de procedimiento / cálculo' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
  });

  it('guarda la nota breve con confirmación inline discreta sin bloquear el resto del cuaderno', async () => {
    const user = userEvent.setup();
    const apiClient = makeErroresApiClient();
    let resolveNotePatch!: (value: Awaited<ReturnType<ApiClient['actualizarEntradaError']>>) => void;
    apiClient.actualizarEntradaError = vi.fn(
      () =>
        new Promise<Awaited<ReturnType<ApiClient['actualizarEntradaError']>>>((resolve) => {
          resolveNotePatch = resolve;
        }),
    );

    render(<App authClient={createMockAuthClient(session)} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Cuaderno de errores' }));
    expect(await screen.findByText('Resuelve 3x - 6 = 0.')).toBeInTheDocument();

    const entries = Array.from(document.querySelectorAll<HTMLElement>('.cuaderno-entry'));
    const row1 = within(entries[0]);
    const row2 = within(entries[1]);

    await user.click(row1.getByRole('button', { name: 'Clasificar' }));
    await user.type(row1.getByLabelText('Nota breve'), 'Revisar despeje');
    await user.click(row1.getByRole('button', { name: 'Guardar nota' }));

    expect(apiClient.actualizarEntradaError).toHaveBeenCalledWith('valid-token', 'err-1', {
      nota_breve: 'Revisar despeje',
    });

    // Estado de carga aislado: fila 1 bloqueada, pero se puede abrir fila 2 y editarla sin bloqueo.
    expect(row1.getByRole('button', { name: 'Guardar nota' })).toBeDisabled();
    await user.click(row2.getByRole('button', { name: 'Editar' }));
    expect(row2.getByRole('button', { name: 'Guardar nota' })).toBeEnabled();
    expect(row2.getByLabelText('Nota breve')).toBeEnabled();

    await act(async () => {
      resolveNotePatch({
        id: 'err-1',
        reactivo_id: 'r-unam-1',
        reactivo_enunciado_resumen: 'Resuelve 3x - 6 = 0.',
        tema_id: 'tema-alg',
        tema_nombre: 'Álgebra',
        materia_id: 'mat-mat',
        materia_nombre: 'Matemáticas',
        institucion_id: 'inst-unam',
        institucion_nombre: 'UNAM',
        estado: 'pendiente',
        razon: null,
        nota_breve: 'Revisar despeje',
        veces_fallado: 2,
        ultimo_fallo_at: '2026-12-10T10:00:00Z',
        elegible_repaso_at: '2026-12-11T10:00:00Z',
        es_elegible_ahora: true,
      });
    });

    // Indicador de nota en fila 1; al guardar nota en fila 2 aparece confirmación inline discreta.
    expect(row1.getByText('Con nota')).toBeInTheDocument();

    let resolveRow2Patch!: (value: Awaited<ReturnType<ApiClient['actualizarEntradaError']>>) => void;
    apiClient.actualizarEntradaError = vi.fn(
      () =>
        new Promise<Awaited<ReturnType<ApiClient['actualizarEntradaError']>>>((resolve) => {
          resolveRow2Patch = resolve;
        }),
    );

    await user.clear(row2.getByLabelText('Nota breve'));
    await user.type(row2.getByLabelText('Nota breve'), 'Verificar unidades');
    await user.click(row2.getByRole('button', { name: 'Guardar nota' }));

    await act(async () => {
      resolveRow2Patch({
        id: 'err-2',
        reactivo_id: 'r-ipn-2',
        reactivo_enunciado_resumen: 'Calcula la velocidad media.',
        tema_id: 'tema-cin',
        tema_nombre: 'Cinemática',
        materia_id: 'mat-fis',
        materia_nombre: 'Física',
        institucion_id: null,
        institucion_nombre: null,
        estado: 'superada',
        razon: 'error_lectura',
        nota_breve: 'Verificar unidades',
        veces_fallado: 1,
        ultimo_fallo_at: '2026-12-09T10:00:00Z',
        elegible_repaso_at: '2026-12-10T10:00:00Z',
        es_elegible_ahora: false,
      });
    });

    expect(row2.getByText('Nota guardada.')).toBeInTheDocument();
  });
});
