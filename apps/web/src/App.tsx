import { useCallback, useEffect, useMemo, useState } from 'react';
import { CuentaShell } from './components/CuentaShell';
import { DefinirPasswordView } from './components/DefinirPasswordView';
import { EntrevistaInicial } from './components/EntrevistaInicial';
import { LoginView } from './components/LoginView';
import { WhitelistRejectedView } from './components/WhitelistRejectedView';
import { useTheme } from './hooks/useTheme';
import { createApiClient } from './services/apiClient';
import { createSupabaseAuthClient } from './services/supabaseAuthClient';
import { ApiClient, ApiError, AspirantePerfil, AuthClient, AuthSession } from './types/auth';

type AppState =
  | { status: 'loading' }
  | { status: 'unauthenticated'; message: string | null }
  | { status: 'rejected'; session: AuthSession }
  | { status: 'definir-password'; session: AuthSession }
  | { status: 'authenticated'; session: AuthSession; profile: AspirantePerfil }
  | { status: 'error'; session: AuthSession; message: string };

interface AppProps {
  authClient?: AuthClient;
  apiClient?: ApiClient;
}

export function App({ authClient: injectedAuth, apiClient: injectedApi }: AppProps) {
  const authClient = useMemo(() => injectedAuth ?? createSupabaseAuthClient(), [injectedAuth]);
  const apiClient = useMemo(() => injectedApi ?? createApiClient(), [injectedApi]);
  const { theme, setTheme, toggleTheme } = useTheme();

  const [state, setState] = useState<AppState>({ status: 'loading' });

  const verifySession = useCallback(
    async (session: AuthSession | null) => {
      if (!session) {
        setState({ status: 'unauthenticated', message: null });
        return;
      }

      setState({ status: 'loading' });
      try {
        const profile = await apiClient.getMe(session.accessToken);
        if (session.debeDefinirPassword) {
          setState({ status: 'definir-password', session });
          return;
        }
        if (profile.tema_preferido === 'claro' || profile.tema_preferido === 'oscuro') {
          setTheme(profile.tema_preferido);
        }
        setState({ status: 'authenticated', session, profile });
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          await authClient.signOut();
          setState({
            status: 'unauthenticated',
            message: 'Tu sesión expiró. Inicia sesión de nuevo.',
          });
          return;
        }
        if (err instanceof ApiError && err.status === 403) {
          setState({ status: 'rejected', session });
          return;
        }
        const message =
          err instanceof Error && err.message
            ? err.message
            : 'No se pudo verificar tu acceso con el servidor.';
        setState({ status: 'error', session, message });
      }
    },
    [apiClient, authClient, setTheme],
  );

  useEffect(() => {
    let active = true;
    void authClient.getSession().then((session) => {
      if (active) {
        void verifySession(session);
      }
    });

    const unsubscribe = authClient.onAuthStateChange((session) => {
      if (active) {
        void verifySession(session);
      }
    });

    return () => {
      active = false;
      unsubscribe();
    };
  }, [authClient, verifySession]);

  const handleSignIn = useCallback(
    async (email: string, password: string) => {
      const session = await authClient.signInWithPassword(email, password);
      await verifySession(session);
    },
    [authClient, verifySession],
  );

  const handleDefinirPassword = useCallback(
    async (password: string) => {
      const session = await authClient.updatePassword(password);
      await verifySession(session);
    },
    [authClient, verifySession],
  );

  const handleSignOut = useCallback(async () => {
    await authClient.signOut();
    setState({ status: 'unauthenticated', message: null });
  }, [authClient]);

  const handleToggleTheme = useCallback(() => {
    const nextTheme = toggleTheme();
    if (state.status === 'authenticated') {
      void apiClient.updateTheme(state.session.accessToken, nextTheme).catch(() => {
        // Keep optimistic local theme if network update fails
      });
    }
  }, [apiClient, state, toggleTheme]);

  if (state.status === 'loading') {
    return (
      <main className="auth-main" aria-busy="true">
        <div className="auth-card" role="status" aria-live="polite">
          <p className="muted">Verificando sesión…</p>
        </div>
      </main>
    );
  }

  if (state.status === 'unauthenticated') {
    return (
      <LoginView
        theme={theme}
        onToggleTheme={handleToggleTheme}
        onSignIn={handleSignIn}
        initialMessage={state.message}
      />
    );
  }

  if (state.status === 'definir-password') {
    return (
      <DefinirPasswordView
        theme={theme}
        email={state.session.email}
        onToggleTheme={handleToggleTheme}
        onDefinirPassword={handleDefinirPassword}
        onSignOut={() => void handleSignOut()}
      />
    );
  }

  if (state.status === 'rejected') {
    return (
      <WhitelistRejectedView
        theme={theme}
        email={state.session.email}
        onToggleTheme={handleToggleTheme}
        onSignOut={handleSignOut}
      />
    );
  }

  if (state.status === 'error') {
    return (
      <main className="auth-main">
        <section className="auth-card" aria-labelledby="error-heading">
          <h1 id="error-heading">No se pudo conectar</h1>
          <div className="notice-box" role="status">
            {state.message}
          </div>
          <div className="auth-actions">
            <button
              type="button"
              className="btn primary"
              onClick={() => void verifySession(state.session)}
            >
              Reintentar
            </button>
            <button type="button" className="btn" onClick={() => void handleSignOut()}>
              Cerrar sesión
            </button>
          </div>
        </section>
      </main>
    );
  }

  if (state.status === 'authenticated' && state.profile.entrevista_completada === false) {
    return (
      <EntrevistaInicial
        mode="onboarding"
        accessToken={state.session.accessToken}
        apiClient={apiClient}
        theme={theme}
        onToggleTheme={handleToggleTheme}
        onSignOut={handleSignOut}
        onSaved={() => {
          setState((prev) =>
            prev.status === 'authenticated'
              ? {
                  ...prev,
                  profile: { ...prev.profile, entrevista_completada: true },
                }
              : prev,
          );
        }}
      />
    );
  }

  return (
    <CuentaShell
      profile={state.profile}
      accessToken={state.session.accessToken}
      apiClient={apiClient}
      theme={theme}
      onToggleTheme={handleToggleTheme}
      onSignOut={handleSignOut}
    />
  );
}

export default App;
