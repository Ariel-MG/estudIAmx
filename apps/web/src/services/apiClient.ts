import { ApiClient, ApiError, AspirantePerfil, TemaPreferido } from '../types/auth';
import {
  AreaCatalogo,
  CarreraCatalogo,
  ExamenDetalleCatalogo,
  InstitucionCatalogo,
  MateriaTaxonomiaCatalogo,
} from '../types/catalogo';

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

  async function authorizedGet<T>(path: string, accessToken: string): Promise<T> {
    const response = await fetchFn(`${normalizedBase}${path}`, {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    });

    if (!response.ok) {
      const detail = await parseErrorDetail(response);
      throw new ApiError(response.status, detail);
    }

    return (await response.json()) as T;
  }

  return {
    getMe(accessToken: string): Promise<AspirantePerfil> {
      return authorizedGet<AspirantePerfil>('/api/v1/me', accessToken);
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

    getInstituciones(accessToken: string): Promise<InstitucionCatalogo[]> {
      return authorizedGet<InstitucionCatalogo[]>('/api/v1/catalogo/instituciones', accessToken);
    },

    getAreas(accessToken: string, institucionId: string): Promise<AreaCatalogo[]> {
      return authorizedGet<AreaCatalogo[]>(
        `/api/v1/catalogo/instituciones/${encodeURIComponent(institucionId)}/areas`,
        accessToken,
      );
    },

    getCarreras(accessToken: string, areaId: string): Promise<CarreraCatalogo[]> {
      return authorizedGet<CarreraCatalogo[]>(
        `/api/v1/catalogo/areas/${encodeURIComponent(areaId)}/carreras`,
        accessToken,
      );
    },

    getExamenDetalle(accessToken: string, carreraId: string): Promise<ExamenDetalleCatalogo> {
      return authorizedGet<ExamenDetalleCatalogo>(
        `/api/v1/catalogo/carreras/${encodeURIComponent(carreraId)}/examen`,
        accessToken,
      );
    },

    getMateriasTaxonomia(accessToken: string): Promise<MateriaTaxonomiaCatalogo[]> {
      return authorizedGet<MateriaTaxonomiaCatalogo[]>('/api/v1/catalogo/materias', accessToken);
    },
  };
}
