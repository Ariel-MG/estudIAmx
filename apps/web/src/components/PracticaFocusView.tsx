import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import {
  FOCUS_PAUSE_EXIT_LABEL,
  FocusLayerProvider,
  useFocusSecondaryLayer,
  useFocusSession,
} from '../hooks/useFocusSession';
import {
  ActivePracticeSnapshot,
  enqueuePendingIntento,
  generateClientIntentoId,
  getPendingIntentos,
  loadActivePracticeSnapshot,
  removePendingIntentos,
  saveActivePracticeSnapshot,
} from '../services/offlinePracticeQueue';
import { ApiClient, ApiError } from '../types/auth';
import { MateriaTaxonomiaCatalogo } from '../types/catalogo';
import { RAZONES_ERROR, RazonError } from '../types/errores';
import {
  FichaTemaResponse,
  IniciarPracticaResponse,
  RegistrarIntentoResponse,
} from '../types/practica';
import { FichaConceptoCard } from './FichaConceptoCard';
import { FocusConfirmDialog } from './FocusConfirmDialog';
import { MaiaHilo } from './MaiaHilo';
import { MathContent, SafeCuratedImage, SafeSvgStimulus } from './MathContent';
import { PausedSessionCard } from './PausedSessionCard';
import { ReactivoOpciones, estadoOpcionRevisada, feedbackNoSe } from './ReactivoOpciones';
import { contextoReactivoAcierto, contextoReactivoRevisado } from '../services/maiaContextos';

interface PracticaFocusViewProps {
  accessToken: string;
  apiClient: ApiClient;
  initialLaunch?: { temaId: string; bloqueId?: string | null } | null;
  onFocusChange: (inFocus: boolean) => void;
  onLaunchConsumed?: () => void;
}

const INACTIVITY_CAP_MS = 60_000;

export function PracticaFocusView({
  accessToken,
  apiClient,
  initialLaunch,
  onFocusChange,
  onLaunchConsumed,
}: PracticaFocusViewProps) {
  const [materias, setMaterias] = useState<MateriaTaxonomiaCatalogo[]>([]);
  const [selectedTemaId, setSelectedTemaId] = useState('');
  const [ficha, setFicha] = useState<FichaTemaResponse | null>(null);
  const [showFicha, setShowFicha] = useState(false);

  const [session, setSession] = useState<IniciarPracticaResponse | null>(null);
  const [pausedSnapshot, setPausedSnapshot] = useState<ActivePracticeSnapshot | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selectedClave, setSelectedClave] = useState('');
  const [revision, setRevision] = useState<{
    opcionElegida: string | null;
    resultado: RegistrarIntentoResponse;
  } | null>(null);
  const feedback = revision?.resultado ?? null;
  const answeredWithNoSe = revision?.opcionElegida === null;
  const [queuedNotice, setQueuedNotice] = useState<string | null>(null);
  const [showSteps, setShowSteps] = useState(false);

  const [showReportForm, setShowReportForm] = useState(false);
  const [reportMotivo, setReportMotivo] = useState('Error en enunciado o respuesta');
  const [reportNotice, setReportNotice] = useState<string | null>(null);

  const [selectedRazon, setSelectedRazon] = useState<RazonError | null>(null);
  const [errorNota, setErrorNota] = useState('');
  const [errorTagSaved, setErrorTagSaved] = useState(false);

  const [pendingCount, setPendingCount] = useState<number>(() => getPendingIntentos().length);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [summaryNotice, setSummaryNotice] = useState<string | null>(null);

  const accumulatedMsRef = useRef<number>(0);
  const lastActiveRef = useRef<number>(Date.now());
  const isPausedRef = useRef<boolean>(false);
  const pauseBtnRef = useRef<HTMLButtonElement | null>(null);
  const fichaBtnRef = useRef<HTMLButtonElement | null>(null);
  const reportBtnRef = useRef<HTMLButtonElement | null>(null);
  const pausedHeadingRef = useRef<HTMLHeadingElement | null>(null);
  const focusPausedPendingRef = useRef<boolean>(false);

  const focus = useFocusSession<'pause-exit' | 'close-paused'>({
    inFocus: Boolean(session),
    onFocusChange,
    guardPending: busy,
  });

  useFocusSecondaryLayer(
    Boolean(session) && showFicha,
    () => {
      setShowFicha(false);
      fichaBtnRef.current?.focus();
    },
    focus.layerContext,
  );

  useFocusSecondaryLayer(
    Boolean(session) && showReportForm,
    () => {
      setShowReportForm(false);
      reportBtnRef.current?.focus();
    },
    focus.layerContext,
  );

  const temaSelectId = useId();
  const radioGroupName = useId();
  const legendId = useId();
  const reportInputId = useId();

  const allTemas = useMemo(
    () =>
      materias.flatMap((m) =>
        m.temas.map((t) => ({ id: t.id, label: `${m.nombre} · ${t.nombre}` })),
      ),
    [materias],
  );

  const syncPending = useCallback(async () => {
    const pending = getPendingIntentos();
    if (pending.length === 0) {
      setPendingCount(0);
      return;
    }
    try {
      await apiClient.sincronizarIntentosPractica(accessToken, pending);
      removePendingIntentos(pending.map((p) => p.client_intento_id));
      setPendingCount(0);
      setSummaryNotice(`Sincronizados ${pending.length} intentos pendientes.`);
    } catch {
      // Keep queued if still offline
    }
  }, [accessToken, apiClient]);

  const snapshotRestoredRef = useRef(false);

  useEffect(() => {
    if (snapshotRestoredRef.current) return;
    snapshotRestoredRef.current = true;
    const snap = loadActivePracticeSnapshot();
    if (snap && snap.session.reactivos.length > 0 && !initialLaunch) {
      setPausedSnapshot({
        session: snap.session,
        currentIndex: Math.max(0, Math.min(snap.currentIndex, snap.session.reactivos.length - 1)),
      });
    }
  }, [initialLaunch]);

  useEffect(() => {
    if (!session && pausedSnapshot && focusPausedPendingRef.current) {
      focusPausedPendingRef.current = false;
      pausedHeadingRef.current?.focus();
    }
  }, [pausedSnapshot, session]);

  useEffect(() => {
    let active = true;
    void apiClient
      .getMateriasTaxonomia(accessToken)
      .then((list) => {
        if (!active) return;
        setMaterias(list);
        const firstTema = list[0]?.temas[0]?.id ?? '';
        if (firstTema) {
          setSelectedTemaId((prev) => prev || firstTema);
        }
      })
      .catch(() => {});

    const handleOnline = () => {
      void syncPending();
    };
    window.addEventListener('online', handleOnline);
    return () => {
      active = false;
      window.removeEventListener('online', handleOnline);
    };
  }, [accessToken, apiClient, syncPending]);

  const startSession = useCallback(
    async (temaId: string, bloqueId?: string | null) => {
      if (!temaId) return;
      setBusy(true);
      setError(null);
      setSummaryNotice(null);
      setQueuedNotice(null);
      setReportNotice(null);
      setRevision(null);
      setSelectedClave('');
      setShowSteps(false);
      setShowReportForm(false);
      setShowFicha(false);

      try {
        const res = await apiClient.iniciarPractica(accessToken, {
          tema_id: temaId,
          bloque_id: bloqueId ?? undefined,
        });
        if (res.reactivos.length === 0) {
          setError('No hay reactivos publicados disponibles para este Tema.');
          return;
        }
        setPausedSnapshot(null);
        setSession(res);
        setCurrentIdx(0);
        accumulatedMsRef.current = 0;
        lastActiveRef.current = Date.now();
        isPausedRef.current = false;
        saveActivePracticeSnapshot({ session: res, currentIndex: 0 });
      } catch (err) {
        setError(err instanceof Error ? err.message : 'No se pudo iniciar la práctica.');
      } finally {
        setBusy(false);
      }
    },
    [accessToken, apiClient],
  );

  useEffect(() => {
    if (initialLaunch?.temaId) {
      setSelectedTemaId(initialLaunch.temaId);
      void startSession(initialLaunch.temaId, initialLaunch.bloqueId);
      onLaunchConsumed?.();
    }
  }, [initialLaunch, onLaunchConsumed, startSession]);

  // Pause silent timer when tab is hidden
  useEffect(() => {
    if (!session) return;
    const handleVisibility = () => {
      const now = Date.now();
      if (document.hidden) {
        if (!isPausedRef.current) {
          const delta = Math.min(now - lastActiveRef.current, INACTIVITY_CAP_MS);
          accumulatedMsRef.current += delta;
          isPausedRef.current = true;
        }
      } else {
        lastActiveRef.current = now;
        isPausedRef.current = false;
      }
    };
    document.addEventListener('visibilitychange', handleVisibility);
    return () => {
      document.removeEventListener('visibilitychange', handleVisibility);
    };
  }, [session]);

  const handlePauseAndExit = useCallback(() => {
    if (!session) return;
    const snap: ActivePracticeSnapshot = { session, currentIndex: currentIdx };
    saveActivePracticeSnapshot(snap);
    focus.closeGuard();
    focusPausedPendingRef.current = true;
    setPausedSnapshot(snap);
    setSession(null);
    setRevision(null);
    setSelectedClave('');
    setQueuedNotice(null);
    setShowSteps(false);
    setShowReportForm(false);
    setShowFicha(false);
    setError(null);
  }, [currentIdx, focus, session]);

  const handleResumePaused = useCallback(() => {
    if (!pausedSnapshot) return;
    const nextIdx = Math.max(
      0,
      Math.min(pausedSnapshot.currentIndex, pausedSnapshot.session.reactivos.length - 1),
    );
    setSession(pausedSnapshot.session);
    setCurrentIdx(nextIdx);
    setPausedSnapshot(null);
    setSelectedClave('');
    setRevision(null);
    setQueuedNotice(null);
    setShowSteps(false);
    setShowReportForm(false);
    setShowFicha(false);
    setError(null);
    setSummaryNotice(null);
    accumulatedMsRef.current = 0;
    lastActiveRef.current = Date.now();
    isPausedRef.current = false;
  }, [pausedSnapshot]);

  const handleCloseSession = useCallback(
    async (targetSession: IniciarPracticaResponse, completada: boolean) => {
      setBusy(true);
      try {
        await apiClient.cerrarPractica(accessToken, targetSession.practica_sesion_id, completada);
      } catch {
        // Closing early never penalizes even if offline
      } finally {
        saveActivePracticeSnapshot(null);
        focus.closeGuard();
        setPausedSnapshot(null);
        setSession(null);
        setRevision(null);
        setSelectedClave('');
        setShowFicha(false);
        setBusy(false);
        setSummaryNotice(
          completada
            ? 'Práctica completada. Tu Dominio de tema ha sido actualizado.'
            : 'Sesión guardada sin penalización. Tus intentos registrados se conservan.',
        );
      }
    },
    [accessToken, apiClient, focus],
  );

  async function handleToggleFicha(temaIdTarget: string) {
    if (showFicha) {
      setShowFicha(false);
      return;
    }
    if (ficha && ficha.tema_id === temaIdTarget) {
      setShowFicha(true);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const loaded = await apiClient.getFichaTema(accessToken, temaIdTarget);
      setFicha(loaded);
      setShowFicha(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cargar la Ficha de concepto.');
    } finally {
      setBusy(false);
    }
  }

  function getActiveSeconds(): number {
    const now = Date.now();
    const extra = isPausedRef.current
      ? 0
      : Math.min(now - lastActiveRef.current, INACTIVITY_CAP_MS);
    return Math.max(1, Math.round((accumulatedMsRef.current + extra) / 1000));
  }

  async function handleSubmitIntento(opcionElegida: string | null) {
    if (!session) return;
    if (opcionElegida !== null && !opcionElegida) return;
    const reactivo = session.reactivos[currentIdx];
    const clientIntentoId = generateClientIntentoId();
    const tiempoActivoSeg = getActiveSeconds();
    const esNoSe = opcionElegida === null;

    if (esNoSe) {
      setSelectedClave('');
    }
    setBusy(true);
    setError(null);
    setQueuedNotice(null);

    try {
      const res = await apiClient.registrarIntentoPractica(
        accessToken,
        session.practica_sesion_id,
        {
          client_intento_id: clientIntentoId,
          reactivo_id: reactivo.id,
          opcion_elegida: opcionElegida,
          tiempo_activo_seg: tiempoActivoSeg,
        },
      );
      setRevision({ opcionElegida, resultado: res });
      if (esNoSe) {
        setSelectedRazon('no_sabia_concepto');
        setErrorTagSaved(true);
      } else {
        setSelectedRazon(res.atasco_tiempo ? 'falta_tiempo_atasco' : null);
        setErrorTagSaved(false);
      }
      setErrorNota('');
    } catch (err) {
      if (err instanceof ApiError && err.status >= 400 && err.status < 500) {
        setError(err.detail);
      } else {
        enqueuePendingIntento({
          practica_sesion_id: session.practica_sesion_id,
          client_intento_id: clientIntentoId,
          reactivo_id: reactivo.id,
          opcion_elegida: opcionElegida,
          tiempo_activo_seg: tiempoActivoSeg,
        });
        setPendingCount(getPendingIntentos().length);
        setQueuedNotice(
          'Sin conexión: intento guardado localmente para sincronizar al recuperar señal.',
        );
      }
    } finally {
      setBusy(false);
    }
  }

  function handleNextReactivo() {
    if (!session) return;
    if (currentIdx + 1 >= session.reactivos.length) {
      void handleCloseSession(session, true);
      return;
    }
    const nextIdx = currentIdx + 1;
    setCurrentIdx(nextIdx);
    setSelectedClave('');
    setRevision(null);
    setQueuedNotice(null);
    setShowSteps(false);
    setShowReportForm(false);
    setReportNotice(null);
    setSelectedRazon(null);
    setErrorNota('');
    setErrorTagSaved(false);
    accumulatedMsRef.current = 0;
    lastActiveRef.current = Date.now();
    isPausedRef.current = false;
    saveActivePracticeSnapshot({ session, currentIndex: nextIdx });
  }

  async function handleSaveErrorTag(razonOverride?: RazonError) {
    if (!feedback?.entrada_error_id) return;
    const razonToSave = razonOverride ?? selectedRazon ?? undefined;
    if (razonOverride) {
      setSelectedRazon(razonOverride);
    }
    setBusy(true);
    try {
      await apiClient.actualizarEntradaError(accessToken, feedback.entrada_error_id, {
        razon: razonToSave,
        nota_breve: errorNota.trim() || undefined,
      });
      setErrorTagSaved(true);
    } catch {
      // Non-blocking
    } finally {
      setBusy(false);
    }
  }

  async function handleReportSubmit() {
    if (!session) return;
    const reactivo = session.reactivos[currentIdx];
    setBusy(true);
    setError(null);
    try {
      await apiClient.reportarReactivo(accessToken, reactivo.id, reportMotivo.trim() || 'Error');
      setShowReportForm(false);
      setReportNotice('Reactivo enviado a cuarentena para revisión.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo enviar el reporte.');
    } finally {
      setBusy(false);
    }
  }

  if (session) {
    const reactivo = session.reactivos[currentIdx];
    const isLast = currentIdx + 1 === session.reactivos.length;
    const canAdvance = Boolean(feedback || queuedNotice);

    return (
      <FocusLayerProvider value={focus.layerContext}>
        <div className="detail-grid">
          <div className="detail-topbar">
            <div>
              <strong>{session.tema_nombre}</strong>
              <p className="caption tabular-num">
                Reactivo {currentIdx + 1} de {session.reactivos.length}
              </p>
            </div>
            <div className="badge-row">
              {session.ficha_disponible && (
                <button
                  ref={fichaBtnRef}
                  type="button"
                  className="btn"
                  disabled={busy}
                  aria-expanded={showFicha}
                  onClick={() => void handleToggleFicha(session.tema_id)}
                >
                  {showFicha ? 'Ocultar Ficha' : 'Ver Ficha de concepto'}
                </button>
              )}
              <button
                ref={pauseBtnRef}
                type="button"
                className="btn"
                disabled={busy}
                onClick={() => focus.requestPauseExit()}
              >
                {FOCUS_PAUSE_EXIT_LABEL}
              </button>
            </div>
          </div>

          <FocusConfirmDialog
            open={focus.activeGuard === 'pause-exit'}
            title="¿Pausar y salir de Foco?"
            description="Tu avance se conserva localmente para retomar exactamente en este reactivo sin penalización."
            cancelLabel="Seguir en la práctica"
            confirmLabel="Pausar y salir"
            returnFocusRef={pauseBtnRef}
            onConfirm={handlePauseAndExit}
            onCancel={focus.closeGuard}
          />

        {error && (
          <div className="notice-box" role="status">
            {error}
          </div>
        )}

        {showFicha && ficha && <FichaConceptoCard ficha={ficha} accessToken={accessToken} maiaStream={apiClient.streamMaiaHilo} />}

        <article className="card reactivo-card" aria-labelledby={legendId}>
          <div className="detail-topbar">
            <span className="state-badge planned">{reactivo.estilo_etiqueta}</span>
            <button
              ref={reportBtnRef}
              type="button"
              className="btn text"
              aria-expanded={showReportForm}
              onClick={() => setShowReportForm((prev) => !prev)}
            >
              Reportar error
            </button>
          </div>

          {showReportForm && (
            <div className="card detail-grid">
              <div className="form-field">
                <label htmlFor={reportInputId}>Motivo del reporte</label>
                <input
                  id={reportInputId}
                  type="text"
                  value={reportMotivo}
                  onChange={(e) => setReportMotivo(e.target.value)}
                />
              </div>
              <div className="block-actions">
                <button
                  type="button"
                  className="btn primary"
                  disabled={busy}
                  onClick={() => void handleReportSubmit()}
                >
                  Enviar reporte
                </button>
              </div>
            </div>
          )}

          {reportNotice && (
            <div className="notice-box info" role="status">
              {reportNotice}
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

          <ReactivoOpciones
            name={radioGroupName}
            legendId={legendId}
            opciones={reactivo.opciones}
            seleccion={selectedClave}
            onSeleccionar={setSelectedClave}
            deshabilitado={canAdvance}
            estadoDe={(clave) =>
              estadoOpcionRevisada(
                clave,
                revision
                  ? { ...revision.resultado, opcionElegida: revision.opcionElegida }
                  : null,
              )
            }
          />

          <div className="reactivo-actions">
            {!canAdvance ? (
              <>
                <button
                  type="button"
                  className="btn primary"
                  disabled={busy || !selectedClave}
                  onClick={() => void handleSubmitIntento(selectedClave)}
                >
                  Verificar respuesta
                </button>
                <button
                  type="button"
                  className="btn"
                  disabled={busy}
                  onClick={() => void handleSubmitIntento(null)}
                >
                  No sé
                </button>
              </>
            ) : (
              <button
                type="button"
                className="btn primary"
                disabled={busy}
                onClick={handleNextReactivo}
              >
                {isLast ? 'Finalizar práctica' : 'Siguiente reactivo'}
              </button>
            )}

            {feedback && (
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

          {queuedNotice && (
            <div className="notice-box info" role="status" aria-live="polite">
              {queuedNotice}
            </div>
          )}

          {feedback && (
            <div
              className={`notice-box ${feedback.es_correcto ? 'success' : ''}`}
              role="status"
              aria-live="polite"
            >
              <p>
                <strong>
                  {answeredWithNoSe
                    ? feedbackNoSe(feedback).titulo
                    : feedback.es_correcto
                      ? 'Correcto.'
                      : 'Revisa este procedimiento.'}
                </strong>{' '}
                <MathContent
                  text={
                    answeredWithNoSe
                      ? feedbackNoSe(feedback).explicacion_md
                      : feedback.explicacion_elegida_md
                  }
                />
              </p>
              {feedback.atasco_tiempo && (
                <p className="caption">
                  Atasco de tiempo registrado (≥2× tiempo objetivo). Practicar el ritmo ayudará a
                  agilizar este tema.
                </p>
              )}
            </div>
          )}

          {revision && (
            <MaiaHilo
              key={
                revision.resultado.es_correcto && revision.opcionElegida !== null
                  ? `${reactivo.id}-acierto`
                  : `${reactivo.id}-revision`
              }
              accessToken={accessToken}
              stream={apiClient.streamMaiaHilo}
              contexto={
                revision.resultado.es_correcto && revision.opcionElegida !== null
                  ? contextoReactivoAcierto(
                      reactivo,
                      ficha?.tema_nombre ?? reactivo.estilo_etiqueta ?? 'Reactivo',
                      revision.opcionElegida,
                      revision.resultado,
                    )
                  : contextoReactivoRevisado(
                      reactivo,
                      ficha?.tema_nombre ?? reactivo.estilo_etiqueta ?? 'Reactivo',
                      revision.opcionElegida,
                      revision.resultado,
                    )
              }
            />
          )}

          {feedback && feedback.entrada_error_id && (
            <div className="card detail-grid">
              <div className="detail-topbar">
                <h4>Etiquetar en Cuaderno de errores</h4>
                {errorTagSaved && <span className="state-badge done">Guardado</span>}
              </div>
              <div className="badge-row" role="group" aria-label="Razón del error">
                {RAZONES_ERROR.map((r) => (
                  <button
                    key={r.value}
                    type="button"
                    className={`btn${selectedRazon === r.value ? ' primary' : ''}`}
                    aria-pressed={selectedRazon === r.value}
                    disabled={busy}
                    onClick={() => void handleSaveErrorTag(r.value)}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
              <div className="selector-grid">
                <div className="form-field">
                  <label htmlFor="practica-error-nota">Nota breve (opcional)</label>
                  <input
                    id="practica-error-nota"
                    type="text"
                    maxLength={240}
                    placeholder="Ej. Olvidé cambiar el signo"
                    value={errorNota}
                    onChange={(e) => {
                      setErrorNota(e.target.value);
                      setErrorTagSaved(false);
                    }}
                  />
                </div>
                <div style={{ display: 'flex', alignItems: 'end' }}>
                  <button
                    type="button"
                    className="btn"
                    disabled={busy}
                    onClick={() => void handleSaveErrorTag()}
                  >
                    Guardar nota
                  </button>
                </div>
              </div>
            </div>
          )}

          {feedback && showSteps && (
            <div className="card">
              <h4>Desarrollo paso a paso</h4>
              <p className="small">
                <MathContent text={feedback.desarrollo_paso_a_paso_md} />
              </p>
            </div>
          )}
        </article>
        </div>
      </FocusLayerProvider>
    );
  }

  return (
    <div className="detail-grid">
      {summaryNotice && (
        <div className="notice-box success" role="status">
          {summaryNotice}
        </div>
      )}

      {error && (
        <div className="notice-box" role="status">
          {error}
        </div>
      )}

      {pendingCount > 0 && (
        <div className="notice-box info" role="status">
          <p className="tabular-num">
            Tienes {pendingCount} intento(s) guardado(s) localmente pendientes de sincronizar.
          </p>
          <button
            type="button"
            className="btn primary"
            disabled={busy}
            onClick={() => void syncPending()}
          >
            Sincronizar pendientes
          </button>
        </div>
      )}

      {pausedSnapshot ? (
        <>
          <PausedSessionCard
            contextTitle={pausedSnapshot.session.tema_nombre}
            progressText={`Reactivo ${
              Math.max(
                0,
                Math.min(pausedSnapshot.currentIndex, pausedSnapshot.session.reactivos.length - 1),
              ) + 1
            } de ${pausedSnapshot.session.reactivos.length}`}
            statusText="Tu avance está guardado localmente. Puedes reanudar en el mismo reactivo o cerrar la sesión."
            discardLabel="Cerrar sesión"
            discardAriaLabel="Cerrar sesión de práctica"
            busy={busy}
            headingRef={pausedHeadingRef}
            onResume={handleResumePaused}
            onRequestDiscard={() => focus.openGuard('close-paused')}
          />

          <FocusConfirmDialog
            open={focus.activeGuard === 'close-paused'}
            title="¿Cerrar esta sesión de práctica?"
            description="La sesión se cerrará como parcial en el servidor. Los intentos que ya verificaste se conservan sin penalización."
            cancelLabel="Conservar en pausa"
            confirmLabel="Cerrar sesión de práctica"
            confirmVariant="warning"
            pending={busy}
            onConfirm={() => void handleCloseSession(pausedSnapshot.session, false)}
            onCancel={focus.closeGuard}
          />
        </>
      ) : (
        <>
          <section className="card detail-grid" aria-labelledby="practica-launcher-heading">
            <h3 id="practica-launcher-heading">Sesión de estudio focalizada</h3>
            <p className="small muted">
              Elige un Tema para consultar su Ficha de concepto o iniciar una Práctica en Modo foco.
            </p>

            <div className="form-field">
              <label htmlFor={temaSelectId}>Tema de estudio</label>
              <select
                id={temaSelectId}
                value={selectedTemaId}
                onChange={(e) => {
                  setSelectedTemaId(e.target.value);
                  setShowFicha(false);
                }}
                disabled={allTemas.length === 0}
              >
                {allTemas.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="block-actions">
              <button
                type="button"
                className="btn"
                disabled={busy || !selectedTemaId}
                onClick={() => void handleToggleFicha(selectedTemaId)}
              >
                {showFicha ? 'Ocultar Ficha de concepto' : 'Consultar Ficha de concepto'}
              </button>
              <button
                type="button"
                className="btn primary"
                disabled={busy || !selectedTemaId}
                onClick={() => void startSession(selectedTemaId, null)}
              >
                Iniciar práctica en modo foco
              </button>
            </div>
          </section>

          {showFicha && ficha && (
            <FichaConceptoCard
              ficha={ficha}
              accessToken={accessToken}
              maiaStream={apiClient.streamMaiaHilo}
            />
          )}
        </>
      )}
    </div>
  );
}
