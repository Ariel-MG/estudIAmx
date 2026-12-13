import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import { ApiClient } from '../types/auth';
import { ObjetivoAdmisionItem } from '../types/entrevista';
import {
  FinalizarSimulacroResponse,
  IniciarSimulacroResponse,
  SimulacroHistorialItem,
} from '../types/simulacro';
import { MathContent, SafeCuratedImage, SafeSvgStimulus } from './MathContent';

interface SimulacroViewProps {
  accessToken: string;
  apiClient: ApiClient;
  onFocusChange: (inFocus: boolean) => void;
}

const SIMULACRO_STORAGE_KEY = 'estudiamx:simulacro_active';

interface SimulacroSnapshot {
  session: IniciarSimulacroResponse;
  respuestas: Record<string, string>;
  banderas: string[];
  currentIdx: number;
}

function formatRemaining(ms: number): string {
  const totalSec = Math.max(0, Math.floor(ms / 1000));
  const hours = Math.floor(totalSec / 3600);
  const mins = Math.floor((totalSec % 3600) / 60);
  const secs = totalSec % 60;
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${pad(hours)}:${pad(mins)}:${pad(secs)}`;
}

function saveSimulacroSnapshot(snap: SimulacroSnapshot | null): void {
  try {
    if (!snap) {
      localStorage.removeItem(SIMULACRO_STORAGE_KEY);
    } else {
      localStorage.setItem(SIMULACRO_STORAGE_KEY, JSON.stringify(snap));
    }
  } catch {
    // Ignore storage quota errors
  }
}

function loadSimulacroSnapshot(): SimulacroSnapshot | null {
  try {
    const raw = localStorage.getItem(SIMULACRO_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as SimulacroSnapshot) : null;
  } catch {
    return null;
  }
}

export function SimulacroView({ accessToken, apiClient, onFocusChange }: SimulacroViewProps) {
  const [objetivos, setObjetivos] = useState<ObjetivoAdmisionItem[]>([]);
  const [selectedObjetivoId, setSelectedObjetivoId] = useState('');
  const [historial, setHistorial] = useState<SimulacroHistorialItem[]>([]);

  const [session, setSession] = useState<IniciarSimulacroResponse | null>(null);
  const [respuestas, setRespuestas] = useState<Record<string, string>>({});
  const [banderas, setBanderas] = useState<string[]>([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [remainingMs, setRemainingMs] = useState(0);
  const [paused, setPaused] = useState(false);

  const [result, setResult] = useState<FinalizarSimulacroResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const autoCutFiredRef = useRef(false);
  const objSelectId = useId();
  const radioGroupName = useId();
  const legendId = useId();

  const loadLauncherData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [entRes, histRes] = await Promise.all([
        apiClient.getEntrevista(accessToken).catch(() => null),
        apiClient.listarSimulacros(accessToken).catch(() => []),
      ]);
      const activeObjs = (entRes?.objetivos ?? []).filter((o) => o.estado === 'activo' && o.id);
      setObjetivos(activeObjs);
      if (activeObjs.length > 0) {
        setSelectedObjetivoId((prev) => prev || activeObjs[0].id!);
      }
      setHistorial(histRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudieron cargar los Simulacros.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, apiClient]);

  useEffect(() => {
    void loadLauncherData();
    const snap = loadSimulacroSnapshot();
    if (snap && snap.session.reactivos.length > 0) {
      setSession(snap.session);
      setRespuestas(snap.respuestas);
      setBanderas(snap.banderas);
      setCurrentIdx(snap.currentIdx);
      const expMs = new Date(snap.session.expira_at).getTime();
      setRemainingMs(Math.max(0, expMs - Date.now()));
      onFocusChange(true);
    }
  }, [loadLauncherData, onFocusChange]);

  const handleFinish = useCallback(
    async (cortePorTiempo: boolean) => {
      if (!session) return;
      setBusy(true);
      setError(null);
      try {
        const res = await apiClient.finalizarSimulacro(accessToken, session.simulacro_id, {
          respuestas,
          corte_por_tiempo: cortePorTiempo,
        });
        saveSimulacroSnapshot(null);
        setSession(null);
        setResult(res);
        onFocusChange(false);
        void loadLauncherData();
      } catch (err) {
        setError(err instanceof Error ? err.message : 'No se pudo finalizar el Simulacro.');
      } finally {
        setBusy(false);
      }
    },
    [accessToken, apiClient, loadLauncherData, onFocusChange, respuestas, session],
  );

  // Timestamp-based clock with automatic cutoff at 0
  useEffect(() => {
    if (!session || paused) return;
    const expMs = new Date(session.expira_at).getTime();
    const tick = () => {
      const rem = Math.max(0, expMs - Date.now());
      setRemainingMs(rem);
      if (rem === 0 && !autoCutFiredRef.current) {
        autoCutFiredRef.current = true;
        void handleFinish(true);
      }
    };
    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, [handleFinish, paused, session]);

  async function handleStart() {
    setBusy(true);
    setError(null);
    setResult(null);
    autoCutFiredRef.current = false;
    try {
      const started = await apiClient.iniciarSimulacro(
        accessToken,
        selectedObjetivoId ? { objetivo_id: selectedObjetivoId } : {},
      );
      setSession(started);
      setRespuestas({});
      setBanderas([]);
      setCurrentIdx(0);
      setPaused(false);
      const expMs = new Date(started.expira_at).getTime();
      setRemainingMs(Math.max(0, expMs - Date.now()));
      saveSimulacroSnapshot({
        session: started,
        respuestas: {},
        banderas: [],
        currentIdx: 0,
      });
      onFocusChange(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo iniciar el Simulacro.');
    } finally {
      setBusy(false);
    }
  }

  function handleSelectAnswer(reactivoId: string, clave: string) {
    if (!session) return;
    const nextRespuestas = { ...respuestas, [reactivoId]: clave };
    setRespuestas(nextRespuestas);
    saveSimulacroSnapshot({ session, respuestas: nextRespuestas, banderas, currentIdx });
    void apiClient
      .guardarProgresoSimulacro(accessToken, session.simulacro_id, {
        respuestas: nextRespuestas,
        banderas_revision: banderas,
      })
      .catch(() => {});
  }

  function handleToggleFlag(reactivoId: string) {
    if (!session) return;
    const nextBanderas = banderas.includes(reactivoId)
      ? banderas.filter((id) => id !== reactivoId)
      : [...banderas, reactivoId];
    setBanderas(nextBanderas);
    saveSimulacroSnapshot({ session, respuestas, banderas: nextBanderas, currentIdx });
    void apiClient
      .guardarProgresoSimulacro(accessToken, session.simulacro_id, {
        respuestas,
        banderas_revision: nextBanderas,
      })
      .catch(() => {});
  }

  async function handleEmergencyPause() {
    if (!session) return;
    setPaused(true);
    try {
      await apiClient.guardarProgresoSimulacro(accessToken, session.simulacro_id, {
        respuestas,
        banderas_revision: banderas,
        pausa_emergencia: {
          motivo: 'Pausa de emergencia registrada',
          timestamp: new Date().toISOString(),
        },
      });
    } catch {
      // Non-blocking
    }
  }

  const flaggedSet = useMemo(() => new Set(banderas), [banderas]);

  if (session) {
    const reactivo = session.reactivos[currentIdx];
    const isFlagged = flaggedSet.has(reactivo.id);

    return (
      <div className="detail-grid">
        <div className="detail-topbar">
          <div>
            <strong>
              {session.institucion_nombre} · {session.examen_nombre}
            </strong>
            <p className="caption tabular-num">
              Reactivo {currentIdx + 1} de {session.total_reactivos}
            </p>
          </div>
          <div className="badge-row">
            <span className="timer tabular-num" aria-label="Tiempo restante">
              {formatRemaining(remainingMs)}
            </span>
            {!paused ? (
              <button
                type="button"
                className="btn"
                disabled={busy}
                onClick={() => void handleEmergencyPause()}
              >
                Pausa de emergencia
              </button>
            ) : (
              <button type="button" className="btn primary" onClick={() => setPaused(false)}>
                Reanudar Simulacro
              </button>
            )}
            <button
              type="button"
              className="btn primary"
              disabled={busy}
              onClick={() => void handleFinish(false)}
            >
              Finalizar Simulacro
            </button>
          </div>
        </div>

        {error && (
          <div className="notice-box" role="status">
            {error}
          </div>
        )}

        {paused ? (
          <div className="card detail-grid" role="status">
            <h3>Pausa de emergencia registrada</h3>
            <p className="small muted">
              Tu progreso y respuestas están guardados. Reanuda cuando estés listo.
            </p>
          </div>
        ) : (
          <>
            <article className="card reactivo-card" aria-labelledby={legendId}>
              <div className="detail-topbar">
                <span className="caption">{reactivo.materia_nombre}</span>
                <button
                  type="button"
                  className={`btn${isFlagged ? ' primary' : ''}`}
                  onClick={() => handleToggleFlag(reactivo.id)}
                >
                  {isFlagged ? 'Marcado para revisar' : 'Marcar para revisar'}
                </button>
              </div>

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
                  const checked = respuestas[reactivo.id] === op.clave;
                  return (
                    <label key={op.clave} className="reactivo-choice">
                      <input
                        type="radio"
                        name={radioGroupName}
                        value={op.clave}
                        aria-label={`Opción ${op.clave}`}
                        checked={checked}
                        onChange={() => handleSelectAnswer(reactivo.id, op.clave)}
                      />
                      <span className="reactivo-letter">{op.clave}</span>
                      <span>
                        <MathContent text={op.texto_md} />
                      </span>
                    </label>
                  );
                })}
              </fieldset>

              <div className="detail-topbar">
                <button
                  type="button"
                  className="btn"
                  disabled={currentIdx === 0}
                  onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                >
                  Anterior
                </button>
                <button
                  type="button"
                  className="btn"
                  disabled={currentIdx + 1 >= session.reactivos.length}
                  onClick={() =>
                    setCurrentIdx((i) => Math.min(session.reactivos.length - 1, i + 1))
                  }
                >
                  Siguiente
                </button>
              </div>
            </article>

            <section className="card detail-grid" aria-label="Mapa de respuestas">
              <h3>Mapa de respuestas</h3>
              <div className="map-grid">
                {session.reactivos.map((r, idx) => {
                  const isAnswered = Boolean(respuestas[r.id]);
                  const isMarked = flaggedSet.has(r.id);
                  const isCurrent = idx === currentIdx;
                  return (
                    <button
                      key={r.id}
                      type="button"
                      className={`map-cell${isAnswered ? ' answered' : ''}${isMarked ? ' marked' : ''}`}
                      aria-current={isCurrent ? 'true' : undefined}
                      aria-label={`Reactivo ${idx + 1}${isAnswered ? ', respondido' : ''}${isMarked ? ', marcado para revisar' : ''}`}
                      onClick={() => setCurrentIdx(idx)}
                    >
                      {idx + 1}
                    </button>
                  );
                })}
              </div>
            </section>
          </>
        )}
      </div>
    );
  }

  return (
    <div className="detail-grid">
      {error && (
        <div className="notice-box" role="status">
          {error}
        </div>
      )}

      {result && (
        <section className="card detail-grid" aria-labelledby="sim-result-heading">
          <div className="detail-topbar">
            <h3 id="sim-result-heading">Resumen del Simulacro</h3>
            <span className="state-badge done">
              {result.estado === 'corte_automatico' ? 'Corte automático' : 'Finalizado'}
            </span>
          </div>

          <dl className="metrics-grid">
            <div className="metric-item">
              <dt className="caption">Aciertos</dt>
              <dd className="metric-value">
                {result.aciertos} / {result.total_reactivos}
              </dd>
            </div>
            <div className="metric-item">
              <dt className="caption">Porcentaje</dt>
              <dd className="metric-value">{result.porcentaje_aciertos}%</dd>
            </div>
            {result.puntaje_ponderado !== null && (
              <div className="metric-item">
                <dt className="caption">Puntaje ponderado</dt>
                <dd className="metric-value">{result.puntaje_ponderado}</dd>
              </div>
            )}
            <div className="metric-item">
              <dt className="caption">Enviados a Cuaderno</dt>
              <dd className="metric-value">{result.errores_enviados_cuaderno}</dd>
            </div>
          </dl>

          {result.pausas_emergencia.length > 0 && (
            <p className="caption tabular-num">
              Pausas de emergencia registradas: {result.pausas_emergencia.length}
            </p>
          )}

          {result.desglose_materias.length > 0 && (
            <div className="table-wrapper" role="region" tabIndex={0} aria-label="Desglose por Materia">
              <table className="catalog-table">
                <thead>
                  <tr>
                    <th scope="col">Materia</th>
                    <th scope="col" className="num-col">Aciertos</th>
                    <th scope="col" className="num-col">Porcentaje</th>
                  </tr>
                </thead>
                <tbody>
                  {result.desglose_materias.map((m) => (
                    <tr key={m.materia_id}>
                      <th scope="row">{m.materia_nombre}</th>
                      <td className="num-col">
                        {m.aciertos}/{m.total}
                      </td>
                      <td className="num-col">{m.porcentaje}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      <section className="card detail-grid" aria-labelledby="sim-launcher-heading">
        <h3 id="sim-launcher-heading">Simulacro completo por Institución</h3>
        <p className="small muted">
          Replica duración, número de reactivos, incisos y ponderación oficial del examen elegido.
        </p>

        {loading ? (
          <p className="muted">Cargando objetivos disponibles…</p>
        ) : (
          <>
            {objetivos.length > 0 && (
              <div className="form-field">
                <label htmlFor={objSelectId}>Objetivo de admisión</label>
                <select
                  id={objSelectId}
                  value={selectedObjetivoId}
                  onChange={(e) => setSelectedObjetivoId(e.target.value)}
                >
                  {objetivos.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.institucion_nombre} · {o.carrera_nombre}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="block-actions">
              <button
                type="button"
                className="btn primary"
                disabled={busy}
                onClick={() => void handleStart()}
              >
                Iniciar Simulacro completo
              </button>
            </div>
          </>
        )}
      </section>

      {historial.length > 0 && (
        <section className="card detail-grid" aria-labelledby="sim-hist-heading">
          <h3 id="sim-hist-heading">Historial de Simulacros</h3>
          <ul className="practical-list">
            {historial.map((h) => (
              <li key={h.id} className="practical-item">
                <div className="detail-topbar">
                  <strong>
                    {h.institucion_nombre} · {h.examen_nombre}
                  </strong>
                  <span className="caption tabular-num">
                    {h.aciertos ?? 0}/{h.total_reactivos}
                    {h.puntaje_ponderado !== null ? ` · Ponderado: ${h.puntaje_ponderado}` : ''}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
