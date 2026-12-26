import { GuiaPracticaCatalogo } from '../types/catalogo';

export function hasGuiaPracticaContent(guia?: GuiaPracticaCatalogo | null): guia is GuiaPracticaCatalogo {
  if (!guia) return false;
  return (
    Boolean(guia.entregable && guia.entregable.trim()) ||
    guia.acciones_bloque.length > 0 ||
    guia.criterios_basicos.length > 0 ||
    Boolean(guia.nota_convocatoria && guia.nota_convocatoria.trim())
  );
}

interface GuiaPracticaDetailProps {
  guia: GuiaPracticaCatalogo;
}

export function GuiaPracticaDetail({ guia }: GuiaPracticaDetailProps) {
  return (
    <div className="guia-practica-detail">
      {guia.entregable.trim() && (
        <div className="guia-practica-section">
          <strong className="guia-practica-label">Entregable</strong>
          <p className="small">{guia.entregable}</p>
        </div>
      )}

      {guia.acciones_bloque.length > 0 && (
        <div className="guia-practica-section">
          <strong className="guia-practica-label">Qué practicar en esta sesión</strong>
          <ul className="guia-practica-list">
            {guia.acciones_bloque.map((accion, idx) => (
              <li key={idx}>{accion}</li>
            ))}
          </ul>
        </div>
      )}

      {guia.criterios_basicos.length > 0 && (
        <div className="guia-practica-section">
          <strong className="guia-practica-label">Criterios básicos</strong>
          <ul className="guia-practica-list">
            {guia.criterios_basicos.map((criterio, idx) => (
              <li key={idx}>{criterio}</li>
            ))}
          </ul>
        </div>
      )}

      {guia.nota_convocatoria && guia.nota_convocatoria.trim() && (
        <p className="guia-practica-nota caption">{guia.nota_convocatoria}</p>
      )}
    </div>
  );
}
