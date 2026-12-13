import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MaiaHilo } from './MaiaHilo';
import { FocusLayerProvider, useFocusSession } from '../hooks/useFocusSession';
import { ContextoMaia, EventoMaia, MaiaStreamFn, SolicitudHiloMaia } from '../types/maia';

const CONTEXTO: ContextoMaia = {
  tipo: 'reactivo',
  titulo: 'Ecuaciones lineales',
  detalle: 'Resuelve 2x + 3 = 11',
};

function fakeStream(...respuestas: EventoMaia[][]) {
  const llamadas: SolicitudHiloMaia[] = [];
  let i = 0;
  const fn: MaiaStreamFn = (_token, solicitud) => {
    llamadas.push(solicitud);
    const eventos = respuestas[Math.min(i, respuestas.length - 1)];
    i += 1;
    return (async function* () {
      for (const e of eventos) yield e;
    })();
  };
  return { fn, llamadas };
}

const RESPUESTA_OK = (texto: string, restantes: number, limite = 3): EventoMaia[] => [
  { tipo: 'inicio', limite_turnos: limite, turno: limite - restantes, hilo_id: 'hilo-1' },
  { tipo: 'fragmento', texto: texto.slice(0, 6) },
  { tipo: 'fragmento', texto: texto.slice(6) },
  { tipo: 'fin', truncado: false, turnos_restantes: restantes },
];

async function abrirYPreguntar(pregunta: string) {
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: /preguntar a maia sobre este paso/i }));
  await user.type(screen.getByLabelText(/tu duda/i), pregunta);
  await user.click(screen.getByRole('button', { name: /^preguntar$/i }));
  return user;
}

describe('MaiaHilo', () => {
  it('starts collapsed, anchored to its view, with no free chat', () => {
    const { fn } = fakeStream(RESPUESTA_OK('Resta 3 primero.', 2));
    render(<MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />);

    const trigger = screen.getByRole('button', { name: /preguntar a maia sobre este paso/i });
    expect(trigger).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByLabelText(/tu duda/i)).not.toBeInTheDocument();
  });

  it('streams an answer and shows how many questions remain in the thread', async () => {
    const { fn, llamadas } = fakeStream(RESPUESTA_OK('Resta 3 en ambos lados.', 2));
    render(<MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />);

    await abrirYPreguntar('¿Por qué no es 7?');

    expect(await screen.findByText('Resta 3 en ambos lados.')).toBeInTheDocument();
    expect(screen.getByText('¿Por qué no es 7?')).toBeInTheDocument();
    expect(screen.getByText(/quedan 2 preguntas/i)).toBeInTheDocument();
    expect(llamadas[0]).toEqual({ contexto: CONTEXTO, pregunta: '¿Por qué no es 7?' });
  });

  it('continues the server-side thread by id instead of resending previous turns', async () => {
    const { fn, llamadas } = fakeStream(
      RESPUESTA_OK('B suma en vez de restar.', 2),
      RESPUESTA_OK('La D divide antes de restar.', 1),
    );
    render(<MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />);

    const user = await abrirYPreguntar('¿Por qué no es B?');
    await screen.findByText('B suma en vez de restar.');
    await user.type(screen.getByLabelText(/tu duda/i), '¿Y la D?');
    await user.click(screen.getByRole('button', { name: /^preguntar$/i }));
    await screen.findByText('La D divide antes de restar.');

    expect(llamadas[1]).toEqual({ contexto: CONTEXTO, hilo_id: 'hilo-1', pregunta: '¿Y la D?' });
  });

  it('closes the thread input once the turn limit is reached', async () => {
    const { fn } = fakeStream(RESPUESTA_OK('Última respuesta.', 0, 1));
    render(<MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />);

    await abrirYPreguntar('Una duda');
    await screen.findByText('Última respuesta.');

    expect(screen.queryByLabelText(/tu duda/i)).not.toBeInTheDocument();
    expect(screen.getByText(/llegó a su límite/i)).toBeInTheDocument();
  });

  it('degrades with a non-blocking notice when MaIA is unavailable', async () => {
    const { fn } = fakeStream([
      { tipo: 'inicio', limite_turnos: 5, turno: 1, hilo_id: 'hilo-1' },
      {
        tipo: 'no_disponible',
        motivo: 'tope_mensual',
        mensaje: 'MaIA no está disponible por ahora. Puedes seguir estudiando sin interrupciones.',
      },
    ]);
    const onSiguiente = vi.fn();
    render(
      <div>
        <MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />
        <button type="button" onClick={onSiguiente}>
          Siguiente reactivo
        </button>
      </div>,
    );

    await abrirYPreguntar('¿Por qué?');

    expect(await screen.findByText(/no está disponible por ahora/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Siguiente reactivo' }));
    expect(onSiguiente).toHaveBeenCalled();
  });

  it('keeps a partial answer and offers retry when the stream is interrupted', async () => {
    const { fn, llamadas } = fakeStream(
      [
        { tipo: 'inicio', limite_turnos: 5, turno: 1, hilo_id: 'hilo-1' },
        { tipo: 'fragmento', texto: 'Primero resta' },
        { tipo: 'interrumpido', mensaje: 'La respuesta de MaIA se interrumpió. Intenta de nuevo.' },
      ],
      RESPUESTA_OK('Primero resta 3.', 4, 5),
    );
    render(<MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />);

    const user = await abrirYPreguntar('¿Cómo empiezo?');
    expect(await screen.findByText(/se interrumpió/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /reintentar/i }));

    expect(await screen.findByText('Primero resta 3.')).toBeInTheDocument();
    expect(llamadas[1]).toEqual({ contexto: CONTEXTO, hilo_id: 'hilo-1', pregunta: '¿Cómo empiezo?' });
  });

  it('submits with Enter but not while an IME composition is active', async () => {
    const { fn, llamadas } = fakeStream(RESPUESTA_OK('Respuesta breve.', 2));
    const user = userEvent.setup();
    render(<MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />);
    await user.click(screen.getByRole('button', { name: /preguntar a maia/i }));
    const campo = screen.getByLabelText(/tu duda/i);
    await user.type(campo, 'Duda');

    fireEvent.keyDown(campo, { key: 'Enter', isComposing: true });
    expect(llamadas).toHaveLength(0);

    fireEvent.keyDown(campo, { key: 'Enter' });
    await waitFor(() => expect(llamadas).toHaveLength(1));
  });

  it('renders nothing when the MaIA stream is not wired', () => {
    const { container } = render(<MaiaHilo contexto={CONTEXTO} accessToken="tok" />);
    expect(container).toBeEmptyDOMElement();
  });

  it('never renders during a Simulacro en curso for a Reactivo', () => {
    const { fn } = fakeStream(RESPUESTA_OK('x', 1));
    const { container } = render(
      <MaiaHilo contexto={{ ...CONTEXTO, en_simulacro: true }} accessToken="tok" stream={fn} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  it('closes with Escape inside Modo Foco without triggering exit guard, and ignores Escape outside Modo Foco', async () => {
    const { fn } = fakeStream(RESPUESTA_OK('Resta 3.', 2));
    const user = userEvent.setup();

    function FocusHarness() {
      const focus = useFocusSession({ inFocus: true, onFocusChange: () => {} });
      return (
        <FocusLayerProvider value={focus.layerContext}>
          <MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />
          <div data-testid="guard-state">{focus.activeGuard ?? 'none'}</div>
        </FocusLayerProvider>
      );
    }

    const { unmount } = render(<FocusHarness />);
    await user.click(screen.getByRole('button', { name: /preguntar a maia sobre este paso/i }));
    expect(screen.getByLabelText(/tu duda/i)).toBeInTheDocument();

    await user.keyboard('{Escape}');
    expect(screen.queryByLabelText(/tu duda/i)).not.toBeInTheDocument();
    expect(screen.getByTestId('guard-state')).toHaveTextContent('none');
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /preguntar a maia sobre este paso/i })).toHaveFocus(),
    );

    unmount();

    render(<MaiaHilo contexto={CONTEXTO} accessToken="tok" stream={fn} />);
    await user.click(screen.getByRole('button', { name: /preguntar a maia sobre este paso/i }));
    expect(screen.getByLabelText(/tu duda/i)).toBeInTheDocument();

    await user.keyboard('{Escape}');
    expect(screen.getByLabelText(/tu duda/i)).toBeInTheDocument();
  });
});
