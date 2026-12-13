export type EstimuloTipo = 'ninguno' | 'latex' | 'svg' | 'imagen_curada';

export interface ReactivoOpcion {
  clave: 'A' | 'B' | 'C' | 'D' | 'E';
  texto_md: string;
  explicacion_md: string;
}

export interface ReactivoItem {
  id: string;
  slug: string;
  enunciado_md: string;
  estimulo_tipo: EstimuloTipo;
  estimulo_contenido: string | null;
  opciones: ReactivoOpcion[];
  respuesta_correcta: 'A' | 'B' | 'C' | 'D' | 'E';
  desarrollo_paso_a_paso_md: string;
  tiempo_objetivo_seg: number;
  examen_referencia_label?: string;
}

export interface FichaConceptoItem {
  id: string;
  titulo: string;
  idea_central: string;
  desarrollo_md: string;
  formula_latex: string | null;
  ejemplo_resuelto_md: string;
  error_tipico: string;
}
