import { useCallback, useEffect, useState } from 'react';
import { ApiClient } from '../types/auth';
import { PatronesYReajustesResponse } from '../types/patrones';
import { Icon } from './Icon';
import { MaiaHilo } from './MaiaHilo';
import { contextoPatron } from '../services/maiaContextos';

interface PatronesAjustesPanelProps {
  mode: 'patrones' | 'reajustes';
  accessToken: string;
  apiClient: ApiClient;
  onStartPractica?: (launch: { temaId: string; bloqueId?: string | null }) => void;
  onPlanUpdated?: () => void;
}

export function PatronesAjustesPanel({
  mode,
  accessToken,
  apiClient,
  onStartPractica,
  onPlanUpdated,
}: PatronesAjustesPanelProps) {
  const [data, setData] = useState<PatronesYReajustesResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const loadPatrones = useCallback(async () => {
    try {
      const res = await apiClient.getPatronesYReajustes(accessToken);
      setData(res);
    } catch {
      // Non-blocking if endpoint unavailable in older mocks
    }
  }, [accessToken, apiClient]);

  useEffect(() => {
    void loadPatrones();
  }, [loadPatrones]);

  async function handleMicroAjuste() {
    setBusy(true);
    setNotice(null);
    try {
      const res = await apiClient.ejecutarMicroAjusteSemanal(accessToken);
      setNotice(res.reajuste.resumen_lineas);
      await loadPatrones();
      onPlanUpdated?.();
    } finally {
      setBusy(false);
    }
  }

  async function handleProponerRevision() {
    setBusy(true);
    setNotice(null);
    try {
      await apiClient.proponerRevisionEstructural(accessToken);
      await loadPatrones();
    } finally {
      setBusy(false);
    }
  }

  async function handleConfirmarRevision(reajusteId: string, confirmar: boolean) {
    setBusy(true);
    setNotice(null);
    try {
      await apiClient.confirmarRevisionEstructural(accessToken, reajusteId, confirmar);
      setNotice(
        confirmar
          ? 'Revisión estructural confirmada y aplicada al Plan de estudio.'
          : 'Propuesta de revisión descartada.',
      );
      await loadPatrones();
      if (confirmar) {
        onPlanUpdated?.();
      }
    } finally {
      setBusy(false);
    }
  }

  if (!data) {
    return null;
  }

  if (mode === 'patrones') {
    if (data.patrones_activos.length === 0 && data.patrones_resueltos.length === 0) {
      return null;
    }

    return (
      <section className="card detail-grid" aria-labelledby="patrones-heading">
        <h3 id="patrones-heading">Patrones de fallo</h3>

        {data.patrones_activos.length > 0 && (
          <ul className="practical-list">
            {data.patrones_activos.map((p) => (
              <li key={p.id} className="practical-item">
                <div className="detail-topbar">
                  <strong>{p.tema_nombre ?? p.materia_nombre ?? 'Patrón detectado'}</strong>
                  <span className="state-badge pending">
                    <Icon name="pattern" className="ico-sm" />
                    <span>Activo</span>
                  </span>
                </div>
                <p className="small">{p.intervencion_texto}</p>
                <MaiaHilo
                  accessToken={accessToken}
                  stream={apiClient.streamMaiaHilo}
                  contexto={contextoPatron(p)}
                />
                {p.tema_id && onStartPractica && (
                  <div className="block-actions">
                    <button
                      type="button"
                      className="btn"
                      onClick={() => onStartPractica({ temaId: p.tema_id! })}
                    >
                      Practicar foco recomendado
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}

        {data.patrones_resueltos.length > 0 && (
          <ul className="practical-list">
            {data.patrones_resueltos.map((p) => (
              <li key={p.id} className="practical-item">
                <div className="detail-topbar">
                  <span>{p.tema_nombre ?? p.materia_nombre ?? 'Patrón'}</span>
                  <span className="state-badge done">
                    <Icon name="check" className="ico-sm" />
                    <span>Resuelto</span>
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    );
  }

  const tienePendiente = Boolean(data.revision_estructural_pendiente);

  return (
    <section className="reajuste-section" aria-labelledby="reajustes-heading">
      <details className="reajuste-disclosure" open={tienePendiente || Boolean(notice) || undefined}>
        <summary className="reajuste-summary">
          <div className="reajuste-summary-text">
            <h3 id="reajustes-heading">Reajuste dinámico</h3>
            <p className="caption">
              Opciones para recalibrar tu semana o proponer cambios de fondo según tu avance.
            </p>
          </div>
          <div className="badge-row">
            {tienePendiente && <span className="state-badge pending">Propuesta pendiente</span>}
            <span className="caption reajuste-toggle-hint">Opciones</span>
          </div>
        </summary>

        <div className="reajuste-body">
          {notice && (
            <div className="notice-box success" role="status">
              {notice.split('\n').map((linea) => (
                <p key={linea}>{linea}</p>
              ))}
            </div>
          )}

          <div className="reajuste-options">
            <div className="reajuste-option">
              <div>
                <strong>Micro-ajuste semanal</strong>
                <p className="small muted">
                  Rebalancea los bloques de esta semana según tus resultados recientes, sin mover
                  sesiones protegidas.
                </p>
              </div>
              <button
                type="button"
                className="btn"
                disabled={busy}
                onClick={() => void handleMicroAjuste()}
              >
                Ejecutar micro-ajuste semanal
              </button>
            </div>

            {!tienePendiente && (
              <div className="reajuste-option">
                <div>
                  <strong>Revisión estructural</strong>
                  <p className="small muted">
                    Evalúa si conviene ajustar el peso entre Fases o Materias y te pide confirmación
                    antes de aplicar cambios.
                  </p>
                </div>
                <button
                  type="button"
                  className="btn"
                  disabled={busy}
                  onClick={() => void handleProponerRevision()}
                >
                  Proponer revisión estructural
                </button>
              </div>
            )}
          </div>

          {data.ultimo_micro_ajuste && (
            <div className="notice-box info">
              <p>
                <strong>Último micro-ajuste semanal</strong>
              </p>
              {data.ultimo_micro_ajuste.resumen_lineas.split('\n').map((linea) => (
                <p key={linea}>{linea}</p>
              ))}
            </div>
          )}

          {data.revision_estructural_pendiente && (
            <div className="revision-propuesta detail-grid">
              <div className="detail-topbar">
                <h4>Propuesta de revisión estructural</h4>
                <span className="state-badge pending">Requiere confirmación</span>
              </div>
              <p className="small">{data.revision_estructural_pendiente.resumen_lineas}</p>
              <div className="block-actions">
                <button
                  type="button"
                  className="btn primary"
                  disabled={busy}
                  onClick={() =>
                    void handleConfirmarRevision(data.revision_estructural_pendiente!.id, true)
                  }
                >
                  Confirmar cambios
                </button>
                <button
                  type="button"
                  className="btn"
                  disabled={busy}
                  onClick={() =>
                    void handleConfirmarRevision(data.revision_estructural_pendiente!.id, false)
                  }
                >
                  Descartar
                </button>
              </div>
            </div>
          )}
        </div>
      </details>
    </section>
  );
}
