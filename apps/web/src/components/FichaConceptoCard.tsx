import { FichaConceptoItem } from '../types/reactivo';
import { MathContent } from './MathContent';

interface FichaConceptoCardProps {
  ficha: FichaConceptoItem;
}

export function FichaConceptoCard({ ficha }: FichaConceptoCardProps) {
  return (
    <article className="card detail-grid">
      <div className="detail-topbar">
        <h3>{ficha.titulo}</h3>
        <span className="state-badge planned">Ficha de concepto</span>
      </div>

      <p>
        <MathContent text={ficha.idea_central} />
      </p>

      {ficha.formula_latex && (
        <div className="stimulus-box">
          <MathContent text={`$$${ficha.formula_latex}$$`} />
        </div>
      )}

      <p className="small">
        <MathContent text={ficha.desarrollo_md} />
      </p>

      <div className="notice-box info">
        <strong>Ejemplo resuelto: </strong>
        <MathContent text={ficha.ejemplo_resuelto_md} />
      </div>

      <div className="notice-box">
        <strong>Error típico de examen: </strong>
        <MathContent text={ficha.error_tipico} />
      </div>
    </article>
  );
}
