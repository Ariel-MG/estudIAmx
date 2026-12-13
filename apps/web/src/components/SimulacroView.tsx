import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import {
  FOCUS_PAUSE_EXIT_LABEL,
  FocusLayerProvider,
  useFocusSession,
} from '../hooks/useFocusSession';
import { ApiClient } from '../types/auth';
import { ObjetivoAdmisionItem } from '../types/entrevista';
import {
  FinalizarSimulacroResponse,
  IniciarSimulacroResponse,
  SimulacroHistorialItem,
} from '../types/simulacro';
import { FocusConfirmDialog } from './FocusConfirmDialog';
import { MathContent, SafeCuratedImage, SafeSvgStimulus } from './MathContent';
import { PausedSessionCard } from './PausedSessionCard';
import { ReactivoOpciones } from './ReactivoOpciones';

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
  const [pausedSnapshot, setPausedSnapshot] = useState<SimulacroSnapshot | null>(null);
  const [respuestas, setRespuestas] = useState<Record<string, string>>({});
  const [banderas, setBanderas] = useState<string[]>([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [remainingMs, setRemainingMs] = useState(0);

  const [result, setResult] = useState<FinalizarSimulacroResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const autoCutFiredRef = useRef(false);
  const pauseBtnRef = useRef<HTMLButtonElement | null>(null);
  const finishBtnRef = useRef<HTMLButtonElement | null>(null);
  const pausedHeadingRef = useRef<HTMLHeadingElement | null>(null);
  const focusPausedPendingRef = useRef(false);

  const objSelectId = useId();
  const radioGroupName = useId();
  const legendId = useId();

  const focus = useFocusSession<'pause-exit' | 'finish-active' | 'finish-paused'>({
    inFocus: Boolean(session),
    onFocusChange,
    guardPending: busy,
  });
  const { closeGuard } = focus;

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

  const snapshotRestoredRef = useRef(false);

  useEffect(() => {
    void loadLauncherData();
  }, [loadLauncherData]);

  const handleFinish = useCallback(
    async (
      cortePorTiempo: boolean,
      target?: { session: IniciarSimulacroResponse; respuestas: Record<string, string> },
    ) => {
      const activeSession = target?.session ?? session;
      const activeRespuestas = target?.respuestas ?? respuestas;
      if (!activeSession) return;
      setBusy(true);
      setError(null);
      try {
        const res = await apiClient.finalizarSimulacro(accessToken, activeSession.simulacro_id, {
          respuestas: activeRespuestas,
          corte_por_tiempo: cortePorTiempo,
        });
        saveSimulacroSnapshot(null);
        closeGuard();
        setPausedSnapshot(null);
        setSession(null);
        setResult(res);
        void loadLauncherData();
      } catch (err) {
        if (cortePorTiempo && !session && target) {
          saveSimulacroSnapshot(null);
          setPausedSnapshot(null);
        }
        setError(err instanceof Error ? err.message : 'No se pudo finalizar el Simulacro.');
      } finally {
        setBusy(false);
      }
    },
    [accessToken, apiClient, closeGuard, loadLauncherData, respuestas, session],
  );

  const handleFinishRef = useRef(handleFinish);
  handleFinishRef.current = handleFinish;
  const timedRespuestasRef = useRef<Record<string, string>>({});
  timedRespuestasRef.current = session ? respuestas : (pausedSnapshot?.respuestas ?? {});

  useEffect(() => {
    if (snapshotRestoredRef.current) return;
    snapshotRestoredRef.current = true;
    const snap = loadSimulacroSnapshot();
    if (
      !snap ||
      !snap.session ||
      !Array.isArray(snap.session.reactivos) ||
      snap.session.reactivos.length === 0
    ) {
      if (snap) saveSimulacroSnapshot(null);
      return;
    }
    const expMs = new Date(snap.session.expira_at).getTime();
    if (Number.isNaN(expMs)) {
      saveSimulacroSnapshot(null);
      return;
    }
    const safeSnap: SimulacroSnapshot = {
      session: snap.session,
      respuestas: snap.respuestas ?? {},
      banderas: Array.isArray(snap.banderas) ? snap.banderas : [],
      currentIdx: Math.max(0, Math.min(snap.currentIdx ?? 0, snap.session.reactivos.length - 1)),
    };
    if (expMs <= Date.now()) {
      autoCutFiredRef.current = true;
      setRemainingMs(0);
      void handleFinishRef.current(true, safeSnap);
      return;
    }
    setPausedSnapshot(safeSnap);
    setRemainingMs(Math.max(0, expMs - Date.now()));
  }, []);

  useEffect(() => {
    if (!session && pausedSnapshot && focusPausedPendingRef.current) {
      focusPausedPendingRef.current = false;
      pausedHeadingRef.current?.focus();
    }
  }, [pausedSnapshot, session]);

  // Timestamp-based clock against expira_at (keeps running while paused)
  const timedSession = session ?? pausedSnapshot?.session ?? null;
  useEffect(() => {
    if (!timedSession) return;
    const expMs = new Date(timedSession.expira_at).getTime();
    const tick = () => {
      const rem = Math.max(0, expMs - Date.now());
      setRemainingMs((prev) => (prev === rem ? prev : rem));
      if (rem === 0 && !autoCutFiredRef.current) {
        autoCutFiredRef.current = true;
        void handleFinishRef.current(true, {
          session: timedSession,
          respuestas: timedRespuestasRef.current,
        });
      }
    };
    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, [timedSession]);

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
      setPausedSnapshot(null);
      setSession(started);
      setRespuestas({});
      setBanderas([]);
      setCurrentIdx(0);
      const expMs = new Date(started.expira_at).getTime();
      setRemainingMs(Math.max(0, expMs - Date.now()));
      saveSimulacroSnapshot({
        session: started,
        respuestas: {},
        banderas: [],
        currentIdx: 0,
      });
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

  function goToReactivo(nextIdx: number) {
    if (!session) return;
    const clamped = Math.max(0, Math.min(session.reactivos.length - 1, nextIdx));
    setCurrentIdx(clamped);
    saveSimulacroSnapshot({ session, respuestas, banderas, currentIdx: clamped });
  }

  const handlePauseAndExit = useCallback(async () => {
    if (!session) return;
    const snap: SimulacroSnapshot = {
      session,
      respuestas,
      banderas,
      currentIdx,
    };
    saveSimulacroSnapshot(snap);
    setBusy(true);
    try {
      await apiClient.guardarProgresoSimulacro(accessToken, session.simulacro_id, {
        respuestas,
        banderas_revision: banderas,
        pausa_emergencia: {
          motivo: 'Pausa y salida de Foco',
          timestamp: new Date().toISOString(),
        },
      });
    } catch {
      // Non-blocking: local snapshot already saved
    } finally {
      focus.closeGuard();
      focusPausedPendingRef.current = true;
      setPausedSnapshot(snap);
      setSession(null);
      setError(null);
      setBusy(false);
    }
  }, [accessToken, apiClient, banderas, currentIdx, focus, respuestas, session]);

  const handleResumePaused = useCallback(() => {
    if (!pausedSnapshot) return;
    const expMs = new Date(pausedSnapshot.session.expira_at).getTime();
    if (expMs <= Date.now()) {
      autoCutFiredRef.current = true;
      setRemainingMs(0);
      void handleFinish(true, pausedSnapshot);
      return;
    }
    const safeIdx = Math.max(
      0,
      Math.min(pausedSnapshot.currentIdx, pausedSnapshot.session.reactivos.length - 1),
    );
    const nextSnap: SimulacroSnapshot = {
      ...pausedSnapshot,
      currentIdx: safeIdx,
    };
    saveSimulacroSnapshot(nextSnap);
    setSession(pausedSnapshot.session);
    setRespuestas(pausedSnapshot.respuestas);
    setBanderas(pausedSnapshot.banderas);
    setCurrentIdx(safeIdx);
    setRemainingMs(Math.max(0, expMs - Date.now()));
    setPausedSnapshot(null);
    setError(null);
  }, [handleFinish, pausedSnapshot]);

  const flaggedSet = useMemo(() => new Set(banderas), [banderas]);

  if (session) {
    const reactivo = session.reactivos[currentIdx];
    const isFlagged = flaggedSet.has(reactivo.id);
    const answeredCount = Object.keys(respuestas).length;

    return (
      <FocusLayerProvider value={focus.layerContext}>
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
              <button
                ref={pauseBtnRef}
                type="button"
                className="btn"
                disabled={busy}
                onClick={() => focus.requestPauseExit()}
              >
                {FOCUS_PAUSE_EXIT_LABEL}
              </button>
              <button
                ref={finishBtnRef}
                type="button"
                className="btn primary"
                disabled={busy}
                onClick={() => focus.openGuard('finish-active')}
              >
                Finalizar Simulacro
              </button>
            </div>
          </div>

          <FocusConfirmDialog
            open={focus.activeGuard === 'pause-exit'}
            title="¿Pausar y salir de Foco?"
            description="Se guardarán tus respuestas y banderas para retomar exactamente en este reactivo."
            warning="El reloj oficial del Simulacro (expira_at) sigue corriendo mientras estés fuera de Modo Foco."
            cancelLabel="Seguir en el Simulacro"
            confirmLabel="Pausar y salir"
            pending={busy}
            returnFocusRef={pauseBtnRef}
            onConfirm={() => void handlePauseAndExit()}
            onCancel={focus.closeGuard}
          />

          <FocusConfirmDialog
            open={focus.activeGuard === 'finish-active'}
            title="¿Finalizar Simulacro?"
            description={`Has respondido ${answeredCount} de ${session.total_reactivos} reactivos. Al finalizar, se enviarán tus respuestas para calificar el Simulacro.`}
            warning={
              banderas.length > 0
                ? `Tienes ${banderas.length} reactivo(s) marcado(s) para revisar.`
                : undefined
            }
            cancelLabel="Seguir en el Simulacro"
            confirmLabel="Finalizar Simulacro"
            confirmVariant="primary"
            pending={busy}
            returnFocusRef={finishBtnRef}
            onConfirm={() => void handleFinish(false)}
            onCancel={focus.closeGuard}
          />

          {error && (
            <div className="notice-box" role="status">
              {error}
            </div>
          )}

          <article className="card reactivo-card" aria-labelledby={legendId}>
            <div className="detail-topbar">
              <span className="caption">{reactivo.materia_nombre}</span>
              <button
                type="button"
                className={`btn${isFlagged ? ' review' : ''}`}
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

            <ReactivoOpciones
              name={radioGroupName}
              legendId={legendId}
              opciones={reactivo.opciones}
              seleccion={respuestas[reactivo.id]}
              onSeleccionar={(clave) => handleSelectAnswer(reactivo.id, clave)}
            />

            <div className="detail-topbar">
              <button
                type="button"
                className="btn"
                disabled={currentIdx === 0}
                onClick={() => goToReactivo(currentIdx - 1)}
              >
                Anterior
              </button>
              <button
                type="button"
                className="btn"
                disabled={currentIdx + 1 >= session.reactivos.length}
                onClick={() => goToReactivo(currentIdx + 1)}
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
                    onClick={() => goToReactivo(idx)}
                  >
                    {idx + 1}
                  </button>
                );
              })}
            </div>
          </section>
        </div>
      </FocusLayerProvider>
    );
  }

  const safePausedIdx = pausedSnapshot
    ? Math.max(0, Math.min(pausedSnapshot.currentIdx, pausedSnapshot.session.reactivos.length - 1))
    : 0;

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
                <dt className="caption">
                  {result.detalle_ponderacion?.ponderacion_aplicada === false
                    ? 'Puntaje del examen'
                    : 'Puntaje ponderado'}
                </dt>
                <dd className="metric-value">{result.puntaje_ponderado}</dd>
              </div>
            )}
            <div className="metric-item">
              <dt className="caption">Entradas de error</dt>
              <dd className="metric-value">{result.errores_enviados_cuaderno}</dd>
            </div>
          </dl>

          {result.detalle_ponderacion?.ponderacion_aplicada === false && (
            <p className="caption">
              Sin promedio de bachillerato en tu Entrevista inicial: se muestra solo el puntaje del
              examen, sin la ponderación oficial.
            </p>
          )}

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

      {pausedSnapshot ? (
        <>
          <PausedSessionCard
            contextTitle={`${pausedSnapshot.session.institucion_nombre} · ${pausedSnapshot.session.examen_nombre}`}
            progressText={`Reactivo ${safePausedIdx + 1} de ${pausedSnapshot.session.total_reactivos} · ${Object.keys(pausedSnapshot.respuestas).length} respondidos`}
            statusText="El reloj oficial del Simulacro sigue corriendo mientras la sesión está en pausa. Puedes reanudar en el mismo reactivo o finalizar el examen."
            extraMeta={
              <span className="timer tabular-num" aria-label="Tiempo restante">
                {formatRemaining(remainingMs)}
              </span>
            }
            discardLabel="Finalizar Simulacro"
            busy={busy}
            headingRef={pausedHeadingRef}
            onResume={handleResumePaused}
            onRequestDiscard={() => focus.openGuard('finish-paused')}
          />

          <FocusConfirmDialog
            open={focus.activeGuard === 'finish-paused'}
            title="¿Finalizar Simulacro?"
            description={`Has respondido ${Object.keys(pausedSnapshot.respuestas).length} de ${pausedSnapshot.session.total_reactivos} reactivos. Al finalizar, se enviarán tus respuestas guardadas y se calificará el Simulacro.`}
            cancelLabel="Conservar en pausa"
            confirmLabel="Finalizar Simulacro"
            confirmVariant="primary"
            pending={busy}
            onConfirm={() => void handleFinish(false, pausedSnapshot)}
            onCancel={focus.closeGuard}
          />
        </>
      ) : (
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
      )}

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
