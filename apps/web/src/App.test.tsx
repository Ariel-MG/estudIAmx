import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from './App';
import { ApiClient, ApiError, AspirantePerfil, AuthClient, AuthSession } from './types/auth';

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

    const selectedRow = screen.getByRole('button', { name: /Resumen del piloto/i });
    expect(selectedRow).toHaveAttribute('aria-current', 'true');
    expect(selectedRow).toHaveFocus();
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
});
