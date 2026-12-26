export interface InstitucionCatalogo {
  id: string;
  slug: string;
  nombre: string;
  nombre_corto: string;
  descripcion: string;
}

export interface AreaCatalogo {
  id: string;
  institucion_id: string;
  slug: string;
  nombre: string;
  descripcion: string;
}

export interface CarreraCatalogo {
  id: string;
  area_id: string;
  slug: string;
  nombre: string;
  examen_id: string;
  nota_admision: string | null;
}

export interface ReglasPonderacion {
  tipo: string;
  peso_examen?: number;
  peso_promedio?: number;
  promedio_minimo?: number;
  [key: string]: unknown;
}

export interface SeccionMateriaCatalogo {
  materia_id: string;
  materia_nombre: string;
  num_reactivos: number;
  peso_porcentaje: number;
}

export interface SeccionTeoricaCatalogo {
  id: string;
  nombre: string;
  orden: number;
  descripcion?: string | null;
  materias: SeccionMateriaCatalogo[];
}

export interface GuiaPracticaCatalogo {
  entregable: string;
  acciones_bloque: string[];
  criterios_basicos: string[];
  nota_convocatoria?: string | null;
}

export interface ComponentePracticoCatalogo {
  id: string;
  nombre: string;
  descripcion: string;
  obligatorio: boolean;
  guia_practica?: GuiaPracticaCatalogo | null;
}

export interface ExamenDetalleCatalogo {
  id: string;
  nombre: string;
  institucion_nombre: string;
  area_nombre: string;
  carrera_nombre: string;
  num_incisos: number;
  duracion_minutos: number;
  total_reactivos: number;
  reglas_ponderacion: ReglasPonderacion;
  secciones_teoricas: SeccionTeoricaCatalogo[];
  componentes_practicos: ComponentePracticoCatalogo[];
}

export interface TemaCatalogo {
  id: string;
  slug: string;
  nombre: string;
  prerrequisito_ids: string[];
}

export interface MateriaTaxonomiaCatalogo {
  id: string;
  slug: string;
  nombre: string;
  examenes_que_la_comparten: string[];
  temas: TemaCatalogo[];
}
