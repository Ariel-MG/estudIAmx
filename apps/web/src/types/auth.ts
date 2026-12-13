import {
  AreaCatalogo,
  CarreraCatalogo,
  ExamenDetalleCatalogo,
  InstitucionCatalogo,
  MateriaTaxonomiaCatalogo,
} from './catalogo';

export type TemaPreferido = 'claro' | 'oscuro';

export interface AspirantePerfil {
  aspirante_id: string;
  email: string;
  nombre: string | null;
  tema_preferido: TemaPreferido;
  rol: string;
}

export interface AuthSession {
  accessToken: string;
  email: string;
}

export interface AuthClient {
  getSession(): Promise<AuthSession | null>;
  signInWithPassword(email: string, password: string): Promise<AuthSession>;
  signOut(): Promise<void>;
  onAuthStateChange(callback: (session: AuthSession | null) => void): () => void;
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

export interface ApiClient {
  getMe(accessToken: string): Promise<AspirantePerfil>;
  updateTheme(accessToken: string, tema: TemaPreferido): Promise<AspirantePerfil>;
  getInstituciones(accessToken: string): Promise<InstitucionCatalogo[]>;
  getAreas(accessToken: string, institucionId: string): Promise<AreaCatalogo[]>;
  getCarreras(accessToken: string, areaId: string): Promise<CarreraCatalogo[]>;
  getExamenDetalle(accessToken: string, carreraId: string): Promise<ExamenDetalleCatalogo>;
  getMateriasTaxonomia(accessToken: string): Promise<MateriaTaxonomiaCatalogo[]>;
}
