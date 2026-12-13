import { ApiClient, ApiError, AspirantePerfil, TemaPreferido } from '../types/auth';

const DEFAULT_API_BASE_URL = 'http://localhost:8000';

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (typeof configured === 'string' && configured.trim().length > 0) {
    return configured.trim().replace(/\/+$/, '');
  }
  return DEFAULT_API_BASE_URL;
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown };
    if (typeof data.detail === 'string' && data.detail.trim().length > 0) {
      return data.detail;
    }
  } catch {
    // Ignore non-JSON error bodies
  }
  return response.statusText || `Error ${response.status}`;
}

export function createApiClient(
  baseUrl: string = getApiBaseUrl(),
  fetchFn: typeof fetch = fetch,
): ApiClient {
  const normalizedBase = baseUrl.replace(/\/+$/, '');

  return {
    async getMe(accessToken: string): Promise<AspirantePerfil> {
      const response = await fetchFn(`${normalizedBase}/api/v1/me`, {
        method: 'GET',
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      });

      if (!response.ok) {
        const detail = await parseErrorDetail(response);
        throw new ApiError(response.status, detail);
      }

      return (await response.json()) as AspirantePerfil;
    },

    async updateTheme(accessToken: string, tema: TemaPreferido): Promise<AspirantePerfil> {
      const response = await fetchFn(`${normalizedBase}/api/v1/me`, {
        method: 'PATCH',
        headers: {
          Authorization: `Bearer ${accessToken}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ tema_preferido: tema }),
      });

      if (!response.ok) {
        const detail = await parseErrorDetail(response);
        throw new ApiError(response.status, detail);
      }

      return (await response.json()) as AspirantePerfil;
    },
  };
}
