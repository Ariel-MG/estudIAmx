import { createClient, Session, SupabaseClient } from '@supabase/supabase-js';
import { AuthClient, AuthSession } from '../types/auth';

function toAuthSession(session: Session | null): AuthSession | null {
  if (!session?.access_token) {
    return null;
  }
  return {
    accessToken: session.access_token,
    email: session.user?.email ?? '',
    debeDefinirPassword: session.user?.user_metadata?.password_definida !== true,
  };
}

let cachedClient: SupabaseClient | null = null;

function getSupabaseClient(): SupabaseClient | null {
  if (cachedClient) {
    return cachedClient;
  }
  const url = import.meta.env.VITE_SUPABASE_URL;
  const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;
  if (typeof url !== 'string' || !url.trim() || typeof anonKey !== 'string' || !anonKey.trim()) {
    return null;
  }
  cachedClient = createClient(url.trim(), anonKey.trim());
  return cachedClient;
}

export function createSupabaseAuthClient(client: SupabaseClient | null = getSupabaseClient()): AuthClient {
  return {
    async getSession(): Promise<AuthSession | null> {
      if (!client) {
        return null;
      }
      const { data, error } = await client.auth.getSession();
      if (error) {
        return null;
      }
      return toAuthSession(data.session);
    },

    async signInWithPassword(email: string, password: string): Promise<AuthSession> {
      if (!client) {
        throw new Error(
          'Falta configurar VITE_SUPABASE_URL y VITE_SUPABASE_ANON_KEY para iniciar sesión.',
        );
      }
      const { data, error } = await client.auth.signInWithPassword({ email, password });
      if (error) {
        throw new Error(error.message);
      }
      const mapped = toAuthSession(data.session);
      if (!mapped) {
        throw new Error('No se recibió una sesión válida.');
      }
      return mapped;
    },

    async updatePassword(newPassword: string): Promise<AuthSession> {
      if (!client) {
        throw new Error('Falta configurar VITE_SUPABASE_URL y VITE_SUPABASE_ANON_KEY.');
      }
      const { error } = await client.auth.updateUser({
        password: newPassword,
        data: { password_definida: true },
      });
      if (error) {
        throw new Error(error.message);
      }
      const { data } = await client.auth.refreshSession();
      const mapped = toAuthSession(data.session);
      if (!mapped) {
        throw new Error('No se recibió una sesión válida.');
      }
      return mapped;
    },

    async signOut(): Promise<void> {
      if (!client) {
        return;
      }
      await client.auth.signOut();
    },

    onAuthStateChange(callback: (session: AuthSession | null) => void): () => void {
      if (!client) {
        return () => {};
      }
      const { data } = client.auth.onAuthStateChange((_event, session) => {
        callback(toAuthSession(session));
      });
      return () => {
        data.subscription.unsubscribe();
      };
    },
  };
}
