import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PracticaFocusView } from './PracticaFocusView';
import { ApiClient } from '../types/auth';

function createPracticaApiStub(overrides?: Partial<ApiClient>): ApiClient {
  return {
    getMateriasTaxonomia: vi.fn(async () => [
      {
        id: 'mat-1',
        nombre: 'Matemáticas',
        temas: [{ id: 'tema-1', nombre: 'Aritmética básica', orden: 1, prerrequisitos: [] }],
      },
    ]),
    iniciarPractica: vi.fn(async () => ({
      practica_sesion_id: 'ps-unmount',
      tema_id: 'tema-1',
      tema_nombre: 'Aritmética básica',
      bloque_id: null,
      ficha_disponible: true,
      reactivos: [
        {
          id: 'r-1',
          tema_id: 'tema-1',
          examen_referencia_nombre: 'UAM División CAD',
          estilo_etiqueta: 'Estilo UAM',
          num_incisos: 4,
          tiempo_objetivo_seg: 60,
          enunciado_md: 'Calcula $1 + 1$.',
          estimulo_tipo: 'ninguno',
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
    getFichaTema: vi.fn(async () => ({
      id: 'ficha-1',
      tema_id: 'tema-1',
      tema_nombre: 'Aritmética básica',
      titulo: 'Suma de enteros',
      idea_central: 'Sumar agrupa cantidades.',
      desarrollo_md: 'Uno más uno es dos.',
      formula_latex: null,
      ejemplo_resuelto_md: '$1+1=2$',
      error_tipico: 'Contar mal.',
      palabras_aprox: 120,
    })),
    registrarIntentoPractica: vi.fn(async (_tok, _ses, payload) => ({
      intento_id: 'int-1',
      client_intento_id: payload.client_intento_id,
      ya_registrado: false,
      es_correcto: payload.opcion_elegida === 'B',
      atasco_tiempo: false,
      respuesta_correcta: 'B',
      explicacion_elegida_md: payload.opcion_elegida ? 'Explicación del inciso.' : '',
      explicacion_correcta_md: 'Uno más uno es dos.',
      desarrollo_paso_a_paso_md: 'Paso 1: suma $1 + 1 = 2$.',
      dominio_tema_actualizado: 0.4,
      entrada_error_id: 'err-1',
    })),
    sincronizarIntentosPractica: vi.fn(async (_tok, intentos) => ({
      sincronizados: intentos.length,
      duplicados_omitidos: 0,
      resultados: [],
    })),
    actualizarEntradaError: vi.fn(async (_tok, id, patch) => ({
      id,
      reactivo_id: 'r-1',
      reactivo_enunciado_resumen: 'Calcula 1 + 1.',
      tema_id: 'tema-1',
      tema_nombre: 'Aritmética básica',
      materia_id: 'mat-1',
      materia_nombre: 'Matemáticas',
      institucion_id: null,
      institucion_nombre: null,
      estado: 'pendiente',
      razon: patch.razon ?? 'no_sabia_concepto',
      nota_breve: patch.nota_breve ?? null,
      veces_fallado: 1,
      ultimo_fallo_at: '2026-12-26T00:00:00Z',
      elegible_repaso_at: '2026-12-27T00:00:00Z',
      es_elegible_ahora: false,
    })),
    streamMaiaHilo: vi.fn(async function* () {
      yield { tipo: 'fragmento' as const, texto: 'Repasa suma.' };
      yield { tipo: 'fin' as const, turnos_usados: 1, limite_turnos: 5 };
    }),
    cerrarPractica: vi.fn(),
    ...overrides,
  } as unknown as ApiClient;
}

describe('PracticaFocusView · contrato de Modo Foco', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('sale limpiamente de Modo Foco cuando el componente se desmonta durante una sesión activa', async () => {
    const user = userEvent.setup();
    const onFocusChange = vi.fn();
    const apiClient = createPracticaApiStub();

    const { unmount } = render(
      <PracticaFocusView
        accessToken="tok"
        apiClient={apiClient}
        onFocusChange={onFocusChange}
      />,
    );

    const startBtn = await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' });
    await screen.findByRole('option', { name: 'Matemáticas · Aritmética básica' });
    await user.click(startBtn);

    expect(await screen.findByText('Estilo UAM')).toBeInTheDocument();
    expect(onFocusChange).toHaveBeenLastCalledWith(true);

    unmount();

    expect(onFocusChange).toHaveBeenLastCalledWith(false);
    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();
    expect(localStorage.getItem('estudiamx:practica_active_session')).not.toBeNull();
  });

  it('permite usar "No sé" descartando selección previa, muestra respuesta correcta, preselecciona no_sabia_concepto y envía contexto limpio a MaIA', async () => {
    const user = userEvent.setup();
    const apiClient = createPracticaApiStub();

    render(
      <PracticaFocusView
        accessToken="tok"
        apiClient={apiClient}
        onFocusChange={vi.fn()}
      />,
    );

    await screen.findByRole('option', { name: 'Matemáticas · Aritmética básica' });
    await user.click(screen.getByRole('button', { name: 'Iniciar práctica en modo foco' }));
    await screen.findByText('Estilo UAM');

    const verificarBtn = screen.getByRole('button', { name: 'Verificar respuesta' });
    const noSeBtn = screen.getByRole('button', { name: 'No sé' });
    expect(verificarBtn).toBeDisabled();
    expect(noSeBtn).toBeEnabled();

    // Seleccionar inciso A por duda y luego pulsar "No sé"
    const opcionA = screen.getByRole('radio', { name: /Opción A/i });
    const opcionB = screen.getByRole('radio', { name: /Opción B/i });
    await user.click(opcionA);
    expect(opcionA).toBeChecked();
    expect(noSeBtn).toBeEnabled();

    await user.click(noSeBtn);

    expect(apiClient.registrarIntentoPractica).toHaveBeenCalledWith(
      'tok',
      'ps-unmount',
      expect.objectContaining({
        reactivo_id: 'r-1',
        opcion_elegida: null,
        tiempo_activo_seg: expect.any(Number),
      }),
    );

    // Incisos deshabilitados, selección descartada y opción correcta resaltada
    expect(opcionA).not.toBeChecked();
    expect(opcionA).toBeDisabled();
    expect(opcionB).toBeDisabled();
    expect(opcionB.closest('label')).toHaveClass('correct');
    expect(opcionA.closest('label')).not.toHaveClass('incorrect');

    // Aviso no punitivo con explicacion_correcta_md
    expect(
      screen.getByText(/Sin problema: quedó registrado para repasarlo\. La respuesta correcta es B\./i),
    ).toBeInTheDocument();
    expect(screen.getByText('Uno más uno es dos.')).toBeInTheDocument();

    // Desarrollo paso a paso y Ficha de concepto siguen accesibles
    await user.click(screen.getByRole('button', { name: 'Ver desarrollo paso a paso' }));
    expect(screen.getByText('Desarrollo paso a paso')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Ver Ficha de concepto' }));
    expect(await screen.findByText('Suma de enteros')).toBeInTheDocument();

    // Bloque de Cuaderno de errores arranca con no_sabia_concepto preseleccionado y guardado, pero editable
    const razonConceptoBtn = screen.getByRole('button', { name: 'No sabía el concepto / tema' });
    expect(razonConceptoBtn).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText('Guardado')).toBeInTheDocument();

    const notaInput = screen.getByLabelText('Nota breve (opcional)');
    await user.type(notaInput, 'Repasar propiedades básicas');
    await user.click(screen.getByRole('button', { name: 'Guardar nota' }));
    expect(apiClient.actualizarEntradaError).toHaveBeenCalledWith('tok', 'err-1', {
      razon: 'no_sabia_concepto',
      nota_breve: 'Repasar propiedades básicas',
    });

    // Mini-hilo de MaIA recibe contexto indicando "No sé" sin "null"
    await user.click(screen.getByRole('button', { name: 'Preguntar a MaIA sobre este paso' }));
    const maiaInput = screen.getByLabelText('Tu duda sobre esta vista');
    await user.type(maiaInput, '¿Por qué es B?');
    await user.click(screen.getByRole('button', { name: 'Preguntar' }));
    await waitFor(() => expect(apiClient.streamMaiaHilo).toHaveBeenCalled());
    const maiaReq = (apiClient.streamMaiaHilo as ReturnType<typeof vi.fn>).mock.calls[0][1];
    expect(maiaReq.contexto.tipo).toBe('reactivo');
    expect(maiaReq.contexto.detalle).toContain('No sé');
    expect(maiaReq.contexto.detalle).not.toContain('null');
    expect(maiaReq.contexto.detalle).not.toContain('Explicación del inciso elegido');
  });

  it('tras un acierto ofrece "Explicar por qué a MaIA", muestra guía de explicación/asociación y envía contexto reactivo_acierto', async () => {
    const user = userEvent.setup();
    const apiClient = createPracticaApiStub({
      streamMaiaHilo: vi.fn(async function* () {
        yield { tipo: 'inicio' as const, hilo_id: 'h-acierto', limite_turnos: 4, turno: 1 };
        yield { tipo: 'fragmento' as const, texto: 'Tu razonamiento es sólido.' };
        yield { tipo: 'fin' as const, truncado: false, turnos_restantes: 3 };
      }),
    });

    render(
      <PracticaFocusView
        accessToken="tok"
        apiClient={apiClient}
        onFocusChange={vi.fn()}
      />,
    );

    await screen.findByRole('option', { name: 'Matemáticas · Aritmética básica' });
    await user.click(screen.getByRole('button', { name: 'Iniciar práctica en modo foco' }));
    await screen.findByText('Estilo UAM');

    await user.click(screen.getByRole('radio', { name: /Opción B/i }));
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));

    expect(await screen.findByText('Correcto.')).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Preguntar a MaIA sobre este paso' }),
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Explicar por qué a MaIA' }));
    expect(
      screen.getByText(/Explícalo con tus propias palabras: ¿por qué es correcta y con qué/i),
    ).toBeInTheDocument();

    const campo = screen.getByLabelText('Tu explicación y asociación');
    await user.type(campo, 'Porque al juntar una unidad con otra da dos; lo asocié con monedas.');
    await user.click(screen.getByRole('button', { name: 'Enviar explicación' }));

    await waitFor(() => expect(apiClient.streamMaiaHilo).toHaveBeenCalled());
    const maiaReq = (apiClient.streamMaiaHilo as ReturnType<typeof vi.fn>).mock.calls[0][1];
    expect(maiaReq.contexto.tipo).toBe('reactivo_acierto');
    expect(maiaReq.contexto.referencia_id).toBe('r-1');
    expect(maiaReq.contexto.detalle).toContain('inciso B');
    expect(maiaReq.pregunta).toContain('lo asocié con monedas');
  });

  it('tras un fallo sigue mostrando "Preguntar a MaIA sobre este paso" con contexto reactivo', async () => {
    const user = userEvent.setup();
    const apiClient = createPracticaApiStub();

    render(
      <PracticaFocusView
        accessToken="tok"
        apiClient={apiClient}
        onFocusChange={vi.fn()}
      />,
    );

    await screen.findByRole('option', { name: 'Matemáticas · Aritmética básica' });
    await user.click(screen.getByRole('button', { name: 'Iniciar práctica en modo foco' }));
    await screen.findByText('Estilo UAM');

    await user.click(screen.getByRole('radio', { name: /Opción A/i }));
    await user.click(screen.getByRole('button', { name: 'Verificar respuesta' }));

    expect(await screen.findByText('Revisa este procedimiento.')).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Explicar por qué a MaIA' }),
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Preguntar a MaIA sobre este paso' }));
    const campo = screen.getByLabelText('Tu duda sobre esta vista');
    await user.type(campo, '¿Por qué no es A?');
    await user.click(screen.getByRole('button', { name: 'Preguntar' }));

    await waitFor(() => expect(apiClient.streamMaiaHilo).toHaveBeenCalled());
    const maiaReq = (apiClient.streamMaiaHilo as ReturnType<typeof vi.fn>).mock.calls[0][1];
    expect(maiaReq.contexto.tipo).toBe('reactivo');
    expect(maiaReq.contexto.referencia_id).toBe('r-1');
    expect(maiaReq.contexto.detalle).toContain('Elegiste: A. Correcta: B.');
  });

  it('encola el intento "No sé" con opcion_elegida null sin conexión y lo sincroniza al volver la red', async () => {
    const user = userEvent.setup();
    const apiClient = createPracticaApiStub({
      registrarIntentoPractica: vi.fn(async () => {
        throw new TypeError('Failed to fetch');
      }),
    });

    render(
      <PracticaFocusView
        accessToken="tok"
        apiClient={apiClient}
        onFocusChange={vi.fn()}
      />,
    );

    await screen.findByRole('option', { name: 'Matemáticas · Aritmética básica' });
    await user.click(screen.getByRole('button', { name: 'Iniciar práctica en modo foco' }));
    await screen.findByText('Estilo UAM');

    await user.click(screen.getByRole('button', { name: 'No sé' }));

    expect(
      await screen.findByText(/Sin conexión: intento guardado localmente/i),
    ).toBeInTheDocument();
    const queued = JSON.parse(
      localStorage.getItem('estudiamx:practica_pending_intentos') ?? '[]',
    );
    expect(queued).toHaveLength(1);
    expect(queued[0]).toMatchObject({
      practica_sesion_id: 'ps-unmount',
      reactivo_id: 'r-1',
      opcion_elegida: null,
    });

    window.dispatchEvent(new Event('online'));
    await waitFor(() =>
      expect(apiClient.sincronizarIntentosPractica).toHaveBeenCalledWith('tok', [
        expect.objectContaining({
          reactivo_id: 'r-1',
          opcion_elegida: null,
        }),
      ]),
    );
  });

  it('renderiza un estímulo inline <svg> cuando estimulo_tipo es imagen_curada', async () => {
    const user = userEvent.setup();
    const taludTableroSvg =
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 140"><rect x="40" y="30" width="240" height="40" fill="none" stroke="currentColor" stroke-width="2"/><text x="160" y="55" text-anchor="middle">Talud-tablero</text></svg>';

    const apiClient = createPracticaApiStub({
      iniciarPractica: vi.fn(async () => ({
        practica_sesion_id: 'ps-svg-curada',
        tema_id: 'tema-1',
        tema_nombre: 'Arquitectura mesoamericana',
        bloque_id: null,
        ficha_disponible: false,
        reactivos: [
          {
            id: 'r-svg-1',
            tema_id: 'tema-1',
            examen_referencia_nombre: 'UAM División CAD',
            estilo_etiqueta: 'Estilo UAM',
            num_incisos: 4,
            tiempo_objetivo_seg: 60,
            enunciado_md: 'Identifica el sistema constructivo mostrado en la lámina.',
            estimulo_tipo: 'imagen_curada' as const,
            estimulo_contenido: taludTableroSvg,
            opciones: [
              { clave: 'A', texto_md: 'Talud-tablero teotihuacano' },
              { clave: 'B', texto_md: 'Arco ojival gótico' },
              { clave: 'C', texto_md: 'Bóveda de cañón romana' },
              { clave: 'D', texto_md: 'Orden jónico griego' },
            ],
          },
        ],
      })),
    });

    const { container } = render(
      <PracticaFocusView
        accessToken="tok"
        apiClient={apiClient}
        onFocusChange={vi.fn()}
      />,
    );

    await screen.findByRole('option', { name: 'Matemáticas · Aritmética básica' });
    await user.click(screen.getByRole('button', { name: 'Iniciar práctica en modo foco' }));
    await screen.findByText('Identifica el sistema constructivo mostrado en la lámina.');

    const figure = container.querySelector('figure.stimulus-box');
    expect(figure).not.toBeNull();
    expect(figure).toHaveAttribute('aria-label', 'Imagen curada de apoyo para el reactivo');
    const svg = figure?.querySelector('.stimulus-svg svg');
    expect(svg).not.toBeNull();
    expect(screen.getByText('Talud-tablero')).toBeInTheDocument();
  });
});
