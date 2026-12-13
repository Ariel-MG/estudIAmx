import { useId, useState } from 'react';
import { ReactivoItem } from '../types/reactivo';
import { MathContent, SafeCuratedImage, SafeSvgStimulus } from './MathContent';

interface ReactivoPreviewProps {
  reactivo: ReactivoItem;
}

export function ReactivoPreview({ reactivo }: ReactivoPreviewProps) {
  const [selectedClave, setSelectedClave] = useState<string>('');
  const [evaluated, setEvaluated] = useState<boolean>(false);
  const [showSteps, setShowSteps] = useState<boolean>(false);

  const groupName = useId();
  const legendId = useId();

  const isCorrect = evaluated && selectedClave === reactivo.respuesta_correcta;
  const selectedOption = reactivo.opciones.find((o) => o.clave === selectedClave) ?? null;

  function handleEvaluate() {
    if (!selectedClave) return;
    setEvaluated(true);
  }

  function handleSelect(clave: string) {
    setSelectedClave(clave);
    setEvaluated(false);
  }

  return (
    <article className="card reactivo-card" aria-labelledby={legendId}>
      {reactivo.examen_referencia_label && (
        <div className="detail-topbar">
          <span className="state-badge planned">{reactivo.examen_referencia_label}</span>
          <span className="caption">Tiempo objetivo: {reactivo.tiempo_objetivo_seg} s</span>
        </div>
      )}

      <div id={legendId} className="reactivo-enunciado">
        <MathContent text={reactivo.enunciado_md} />
      </div>

      {reactivo.estimulo_tipo === 'latex' && reactivo.estimulo_contenido && (
        <div className="stimulus-box">
          <MathContent text={`$$${reactivo.estimulo_contenido}$$`} />
        </div>
      )}

      {reactivo.estimulo_tipo === 'svg' && reactivo.estimulo_contenido && (
        <SafeSvgStimulus
          svgMarkup={reactivo.estimulo_contenido}
          label="Estímulo visual del reactivo"
        />
      )}

      {reactivo.estimulo_tipo === 'imagen_curada' && reactivo.estimulo_contenido && (
        <SafeCuratedImage
          src={reactivo.estimulo_contenido}
          alt="Imagen curada de apoyo para el reactivo"
        />
      )}

      <fieldset className="reactivo-options" aria-labelledby={legendId}>
        <legend className="visually-hidden">Opciones de respuesta</legend>
        {reactivo.opciones.map((op) => {
          const checked = selectedClave === op.clave;
          let stateClass = '';
          if (evaluated && checked) {
            stateClass = op.clave === reactivo.respuesta_correcta ? ' correct' : ' incorrect';
          }
          return (
            <label key={op.clave} className={`reactivo-choice${stateClass}`}>
              <input
                type="radio"
                name={groupName}
                value={op.clave}
                aria-label={`Opción ${op.clave}`}
                checked={checked}
                onChange={() => handleSelect(op.clave)}
              />
              <span className="reactivo-letter">{op.clave}</span>
              <span className="reactivo-option-text">
                <MathContent text={op.texto_md} />
              </span>
            </label>
          );
        })}
      </fieldset>

      <div className="reactivo-actions">
        <button
          type="button"
          className="btn primary"
          onClick={handleEvaluate}
          disabled={!selectedClave}
        >
          Verificar respuesta
        </button>

        {evaluated && (
          <button
            type="button"
            className="btn"
            aria-expanded={showSteps}
            onClick={() => setShowSteps((prev) => !prev)}
          >
            {showSteps ? 'Ocultar desarrollo' : 'Ver desarrollo paso a paso'}
          </button>
        )}
      </div>

      {evaluated && selectedOption && (
        <div
          className={`notice-box ${isCorrect ? 'success' : ''}`}
          role="status"
          aria-live="polite"
        >
          <p>
            <strong>{isCorrect ? 'Correcto.' : 'Revisa este procedimiento.'}</strong>{' '}
            <MathContent text={selectedOption.explicacion_md} />
          </p>
        </div>
      )}

      {evaluated && showSteps && (
        <div className="card">
          <h4>Desarrollo paso a paso</h4>
          <p className="small">
            <MathContent text={reactivo.desarrollo_paso_a_paso_md} />
          </p>
        </div>
      )}
    </article>
  );
}
