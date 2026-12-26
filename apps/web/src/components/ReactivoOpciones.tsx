import { MathContent } from './MathContent';

export interface OpcionReactivo {
  clave: string;
  texto_md: string;
}

export type EstadoOpcion = '' | 'correct' | 'incorrect';

export interface RevisionOpcion {
  es_correcto: boolean;
  respuesta_correcta: string;
  opcionElegida: string | null;
}

export function estadoOpcionRevisada(clave: string, revision: RevisionOpcion | null): EstadoOpcion {
  if (!revision) return '';
  if (revision.opcionElegida === null) {
    return clave === revision.respuesta_correcta ? 'correct' : '';
  }
  if (clave === revision.opcionElegida) {
    return revision.es_correcto ? 'correct' : 'incorrect';
  }
  return '';
}

export function feedbackNoSe(revision: {
  respuesta_correcta: string;
  explicacion_correcta_md: string;
}): { titulo: string; explicacion_md: string } {
  return {
    titulo: `Sin problema: quedó registrado para repasarlo. La respuesta correcta es ${revision.respuesta_correcta}.`,
    explicacion_md: revision.explicacion_correcta_md,
  };
}

interface ReactivoOpcionesProps {
  /** `name` compartido por los radios del Reactivo. */
  name: string;
  /** Id del enunciado que da nombre al grupo. */
  legendId: string;
  opciones: OpcionReactivo[];
  seleccion: string | null | undefined;
  onSeleccionar: (clave: string) => void;
  deshabilitado?: boolean;
  /** Estado calificado de cada inciso (solo fuera de Simulacro en curso). */
  estadoDe?: (clave: string) => EstadoOpcion;
  textoClassName?: string;
}

/**
 * Incisos A–E de un Reactivo. El nombre accesible de cada radio es el contenido visible de
 * su etiqueta («Opción B» + texto del inciso); no se sobrescribe con `aria-label`.
 */
export function ReactivoOpciones({
  name,
  legendId,
  opciones,
  seleccion,
  onSeleccionar,
  deshabilitado = false,
  estadoDe,
  textoClassName,
}: ReactivoOpcionesProps) {
  return (
    <fieldset className="reactivo-options" aria-labelledby={legendId}>
      <legend className="visually-hidden">Opciones de respuesta</legend>
      {opciones.map((op) => {
        const estado = estadoDe?.(op.clave) ?? '';
        return (
          <label key={op.clave} className={`reactivo-choice${estado ? ` ${estado}` : ''}`}>
            <input
              type="radio"
              name={name}
              value={op.clave}
              checked={seleccion === op.clave}
              disabled={deshabilitado}
              onChange={() => onSeleccionar(op.clave)}
            />
            <span className="reactivo-letter">
              <span className="visually-hidden">Opción </span>
              {op.clave}
            </span>
            <span className={textoClassName}>
              <MathContent text={op.texto_md} />
            </span>
          </label>
        );
      })}
    </fieldset>
  );
}
