import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from './App';
import { sanitizeSvgMarkup } from './components/MathContent';
import { ApiClient, ApiError, AspirantePerfil, AuthClient, AuthSession } from './types/auth';
import { EntrevistaUpdatePayload } from './types/entrevista';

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

    const instSelect = screen.getByLabelText('Institución');
    await user.selectOptions(instSelect, 'inst-uam');

    expect(await screen.findByRole('heading', { name: 'Examen UAM División CAD' })).toBeInTheDocument();
    expect(screen.getByText(/70% examen \+ 30% promedio de bachillerato/i)).toBeInTheDocument();
    expect(screen.getByText('80')).toBeInTheDocument();

    await user.selectOptions(instSelect, 'inst-inbal');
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
    await user.click(screen.getByRole('button', { name: 'Agregar objetivo' }));

    await user.click(screen.getByRole('button', { name: 'Continuar a disponibilidad' }));
    expect(await screen.findByRole('heading', { name: /Paso 2/i })).toBeInTheDocument();
    expect(
      screen.getByLabelText(/Cuota semanal prioritaria para Componentes prácticos/i),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Continuar a autopercepción' }));
    expect(await screen.findByRole('heading', { name: /Paso 3/i })).toBeInTheDocument();

    await user.type(screen.getByLabelText(/Promedio de bachillerato/i), '8.8');
    await user.click(screen.getByRole('button', { name: 'Guardar entrevista' }));

    await waitFor(() => {
      expect(apiClient.saveEntrevista).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByRole('button', { name: 'Plan de estudio' })).toBeInTheDocument();
  });

  it('renderiza Reactivo y Ficha de concepto con KaTeX y SVG sanitizado en Práctica', async () => {
    const user = userEvent.setup();
    const authClient = createMockAuthClient({
      accessToken: 'valid-token',
      email: 'mafer@estudiamx.test',
    });
    const apiClient = createMockApiClient();

    render(<App authClient={authClient} apiClient={apiClient} />);

    await user.click(await screen.findByRole('button', { name: 'Práctica' }));
    await user.click(screen.getByRole('button', { name: /Sesión de estudio focalizada/i }));

    expect(
      await screen.findByRole('heading', { name: 'Pendiente y ecuación de la recta' }),
    ).toBeInTheDocument();
    expect(document.querySelectorAll('.katex').length).toBeGreaterThan(0);
    expect(document.querySelector('.stimulus-svg svg')).not.toBeNull();

    await user.click(screen.getByRole('radio', { name: 'Opción B' }));
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));
    expect(screen.getByText('Correcto.')).toBeInTheDocument();

    const cleaned = sanitizeSvgMarkup(
      '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script><rect onload="alert(2)" width="10" height="10"/></svg>',
    );
    expect(cleaned).not.toContain('<script');
    expect(cleaned).not.toContain('onload');
  });
});
