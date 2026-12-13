import { FichaConceptoItem } from '../types/reactivo';
import { MaiaStreamFn } from '../types/maia';
import { MaiaHilo } from './MaiaHilo';
import { MathContent } from './MathContent';

interface FichaConceptoCardProps {
  ficha: FichaConceptoItem;
  accessToken?: string;
  maiaStream?: MaiaStreamFn;
}

export function FichaConceptoCard({ ficha, accessToken, maiaStream }: FichaConceptoCardProps) {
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

      {accessToken && (
        <MaiaHilo
          key={ficha.id}
          accessToken={accessToken}
          stream={maiaStream}
          contexto={{
            tipo: 'tema',
            titulo: ficha.titulo,
            referencia_id: ficha.id,
            detalle: [
              `Idea central: ${ficha.idea_central}`,
              ficha.formula_latex ? `Fórmula: ${ficha.formula_latex}` : '',
              `Ejemplo resuelto: ${ficha.ejemplo_resuelto_md}`,
              `Error típico: ${ficha.error_tipico}`,
            ]
              .filter(Boolean)
              .join('\n'),
          }}
        />
      )}
    </article>
  );
}
