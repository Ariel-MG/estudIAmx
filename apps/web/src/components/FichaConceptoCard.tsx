import { FichaConceptoItem } from '../types/reactivo';
import { MaiaStreamFn } from '../types/maia';
import { MaiaHilo } from './MaiaHilo';
import { MathContent } from './MathContent';
import { contextoTema } from '../services/maiaContextos';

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
          contexto={contextoTema(ficha)}
        />
      )}
    </article>
  );
}
