import { useCallback, useEffect, useId, useRef, useState } from 'react';
import {
  FOCUS_PAUSE_EXIT_LABEL,
  FocusLayerProvider,
  useFocusSession,
} from '../hooks/useFocusSession';
import { ApiClient } from '../types/auth';
import {
  CompletarDiagnosticoResponse,
  DecisionPuntoControl,
  DiagnosticoRespuestaInput,
  DiagnosticoResumenResponse,
  IniciarDiagnosticoResponse,
} from '../types/diagnostico';
import { FocusConfirmDialog } from './FocusConfirmDialog';
import { MaiaHilo } from './MaiaHilo';
import { MathContent, SafeCuratedImage, SafeSvgStimulus } from './MathContent';
import { PausedSessionCard } from './PausedSessionCard';
import { ReactivoOpciones } from './ReactivoOpciones';
import { contextoPuntoControl } from '../services/maiaContextos';

export const DIAGNOSTICO_STORAGE_KEY = 'estudiamx:diagnostico_active_block';

export interface ActiveDiagnosticoSnapshot {
  activeBlock: IniciarDiagnosticoResponse;
  currentIdx: number;
  respuestas: DiagnosticoRespuestaInput[];
  timestamp: string;
}

function saveActiveDiagnosticoSnapshot(snapshot: ActiveDiagnosticoSnapshot | null): void {
  try {
    if (!snapshot) {
      localStorage.removeItem(DIAGNOSTICO_STORAGE_KEY);
    } else {
      localStorage.setItem(DIAGNOSTICO_STORAGE_KEY, JSON.stringify(snapshot));
    }
  } catch {
    // Ignore storage errors
  }
}

function loadActiveDiagnosticoSnapshot(): ActiveDiagnosticoSnapshot | null {
  try {
    const raw = localStorage.getItem(DIAGNOSTICO_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<ActiveDiagnosticoSnapshot> | null;
    if (
      !parsed ||
      !parsed.activeBlock ||
      !Array.isArray(parsed.activeBlock.reactivos) ||
      parsed.activeBlock.reactivos.length === 0
    ) {
      return null;
    }
    const maxIdx = parsed.activeBlock.reactivos.length - 1;
    const rawIdx = typeof parsed.currentIdx === 'number' && Number.isFinite(parsed.currentIdx) ? parsed.currentIdx : 0;
    return {
      activeBlock: parsed.activeBlock,
      currentIdx: Math.max(0, Math.min(rawIdx, maxIdx)),
      respuestas: Array.isArray(parsed.respuestas) ? parsed.respuestas : [],
      timestamp: typeof parsed.timestamp === 'string' ? parsed.timestamp : new Date().toISOString(),
    };
  } catch {
    return null;
  }
}

interface DiagnosticoViewProps {
  accessToken: string;
  apiClient: ApiClient;
  onFocusChange: (inFocus: boolean) => void;
}

const ESTADO_MATERIA_LABELS = {
  pendiente: { label: 'Pendiente', className: 'pending' },
  en_curso: { label: 'En curso', className: 'planned' },
  completado: { label: 'Completado', className: 'done' },
} as const;

const DECISION_LABELS: Array<{ value: DecisionPuntoControl; label: string }> = [
  { value: 'mantener_igual', label: 'Mantener igual' },
  { value: 'reasignar_horas', label: 'Reasignar horas' },
  { value: 'bajar_a_secundario', label: 'Bajar a Secundario' },
  { value: 'pausar_o_retirar', label: 'Pausar o retirar' },
];

export function DiagnosticoView({ accessToken, apiClient, onFocusChange }: DiagnosticoViewProps) {
  const [resumen, setResumen] = useState<DiagnosticoResumenResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [activeBlock, setActiveBlock] = useState<IniciarDiagnosticoResponse | null>(null);
  const [pausedSnapshot, setPausedSnapshot] = useState<ActiveDiagnosticoSnapshot | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selectedChoice, setSelectedChoice] = useState<string>('');
  const [respuestas, setRespuestas] = useState<DiagnosticoRespuestaInput[]>([]);
  const [completedSummary, setCompletedSummary] = useState<CompletarDiagnosticoResponse | null>(
    null,
  );

  const questionStartRef = useRef<number>(Date.now());
  const pauseBtnRef = useRef<HTMLButtonElement | null>(null);
  const pausedHeadingRef = useRef<HTMLHeadingElement | null>(null);
  const focusPausedPendingRef = useRef<boolean>(false);
  const snapshotRestoredRef = useRef<boolean>(false);
  const radioGroupName = useId();
  const legendId = useId();

  const focus = useFocusSession<'pause-exit' | 'discard-paused'>({
    inFocus: Boolean(activeBlock),
    onFocusChange,
    guardPending: busy,
  });

  const loadResumen = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.getDiagnosticoResumen(accessToken);
      setResumen(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cargar el Diagnóstico.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, apiClient]);

  useEffect(() => {
    void loadResumen();
  }, [loadResumen]);

  useEffect(() => {
    if (snapshotRestoredRef.current) return;
    snapshotRestoredRef.current = true;
    const snap = loadActiveDiagnosticoSnapshot();
    if (snap) {
      setPausedSnapshot(snap);
    }
  }, []);

  useEffect(() => {
    if (!activeBlock && pausedSnapshot && focusPausedPendingRef.current) {
      focusPausedPendingRef.current = false;
      pausedHeadingRef.current?.focus();
    }
  }, [activeBlock, pausedSnapshot]);

  const handlePauseAndExit = useCallback(() => {
    if (!activeBlock) return;
    const snap: ActiveDiagnosticoSnapshot = {
      activeBlock,
      currentIdx,
      respuestas,
      timestamp: new Date().toISOString(),
    };
    saveActiveDiagnosticoSnapshot(snap);
    focus.closeGuard();
    focusPausedPendingRef.current = true;
    setPausedSnapshot(snap);
    setActiveBlock(null);
    setSelectedChoice('');
    setError(null);
  }, [activeBlock, currentIdx, focus, respuestas]);

  const handleResumePaused = useCallback(() => {
    if (!pausedSnapshot) return;
    const maxIdx = pausedSnapshot.activeBlock.reactivos.length - 1;
    const nextIdx = Math.max(0, Math.min(pausedSnapshot.currentIdx, maxIdx));
    setActiveBlock(pausedSnapshot.activeBlock);
    setCurrentIdx(nextIdx);
    setRespuestas(pausedSnapshot.respuestas);
    setPausedSnapshot(null);
    setSelectedChoice('');
    setError(null);
    setNotice(null);
    questionStartRef.current = Date.now();
  }, [pausedSnapshot]);

  const handleDiscardPaused = useCallback(() => {
    saveActiveDiagnosticoSnapshot(null);
    focus.closeGuard();
    setPausedSnapshot(null);
    setActiveBlock(null);
    setCurrentIdx(0);
    setRespuestas([]);
    setSelectedChoice('');
    setNotice('Mini-bloque descartado. Puedes iniciar uno nuevo cuando lo necesites.');
  }, [focus]);

  async function handleStartMateria(materiaId: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    setCompletedSummary(null);
    try {
      const block = await apiClient.iniciarDiagnosticoMateria(accessToken, materiaId);
      if (block.reactivos.length === 0) {
        setError('No hay reactivos disponibles para esta Materia.');
        return;
      }
      setActiveBlock(block);
      setCurrentIdx(0);
      setSelectedChoice('');
      setRespuestas([]);
      questionStartRef.current = Date.now();
      saveActiveDiagnosticoSnapshot({
        activeBlock: block,
        currentIdx: 0,
        respuestas: [],
        timestamp: new Date().toISOString(),
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo iniciar el mini-bloque.');
    } finally {
      setBusy(false);
    }
  }

  async function advanceOrFinish(saltado: boolean) {
    if (!activeBlock) return;
    const currentReactivo = activeBlock.reactivos[currentIdx];
    const elapsedSec = Math.max(1, Math.round((Date.now() - questionStartRef.current) / 1000));

    const entry: DiagnosticoRespuestaInput = {
      reactivo_id: currentReactivo.id,
      opcion_elegida: saltado ? undefined : selectedChoice,
      saltado,
      tiempo_seg: elapsedSec,
    };

    const nextRespuestas = [...respuestas, entry];
    if (currentIdx + 1 < activeBlock.reactivos.length) {
      const nextIdx = currentIdx + 1;
      setRespuestas(nextRespuestas);
      setCurrentIdx(nextIdx);
      setSelectedChoice('');
      questionStartRef.current = Date.now();
      saveActiveDiagnosticoSnapshot({
        activeBlock,
        currentIdx: nextIdx,
        respuestas: nextRespuestas,
        timestamp: new Date().toISOString(),
      });
      return;
    }

    setBusy(true);
    setError(null);
    try {
      const summary = await apiClient.completarDiagnosticoBloque(
        accessToken,
        activeBlock.diagnostico_bloque_id,
        nextRespuestas,
      );
      saveActiveDiagnosticoSnapshot(null);
      setActiveBlock(null);
      setCurrentIdx(0);
      setRespuestas([]);
      setSelectedChoice('');
      setCompletedSummary(summary);
      await loadResumen();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar el Diagnóstico.');
    } finally {
      setBusy(false);
    }
  }

  async function handleScheduleCheckpoint(objetivoId: string, fechaSugerida: string) {
    setBusy(true);
    setError(null);
    try {
      await apiClient.crearPuntoControl(accessToken, {
        objetivo_id: objetivoId,
        fecha_programada: fechaSugerida,
      });
      setNotice(`Punto de control agendado para ${fechaSugerida}.`);
      await loadResumen();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo agendar el Punto de control.');
    } finally {
      setBusy(false);
    }
  }

  async function handleResolveCheckpoint(
    puntoControlId: string,
    decision: DecisionPuntoControl,
  ) {
    setBusy(true);
    setError(null);
    try {
      await apiClient.resolverPuntoControl(accessToken, puntoControlId, decision);
      setNotice('Decisión registrada y Plan de estudio actualizado.');
      await loadResumen();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo resolver el Punto de control.');
    } finally {
      setBusy(false);
    }
  }

  if (loading && !activeBlock && !pausedSnapshot) {
    return (
      <div className="card" role="status" aria-live="polite">
        <p className="muted">Cargando Diagnóstico por Materia…</p>
      </div>
    );
  }

  if (activeBlock) {
    const reactivo = activeBlock.reactivos[currentIdx];
    const isLast = currentIdx + 1 === activeBlock.reactivos.length;

    return (
      <FocusLayerProvider value={focus.layerContext}>
        <div className="detail-grid">
          <div className="detail-topbar">
            <span className="caption">
              {activeBlock.materia_nombre} · Reactivo{' '}
              <span className="tabular-num">
                {currentIdx + 1} de {activeBlock.reactivos.length}
              </span>
            </span>
            <div className="badge-row">
              <span className="state-badge planned">Diagnóstico sin cronómetro</span>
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
            description="Tu avance y respuestas del mini-bloque se conservan localmente para retomar exactamente en este reactivo."
            cancelLabel="Seguir en el diagnóstico"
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

        <article className="card reactivo-card" aria-labelledby={legendId}>
          <div className="detail-topbar">
            <span className="caption">{reactivo.tema_nombre}</span>
            <span className="caption">{reactivo.examen_referencia_nombre}</span>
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
            seleccion={selectedChoice}
            onSeleccionar={setSelectedChoice}
          />

          <div className="detail-topbar">
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => void advanceOrFinish(true)}
            >
              No la sé / Saltar
            </button>

            <button
              type="button"
              className="btn primary"
              disabled={busy || !selectedChoice}
              onClick={() => void advanceOrFinish(false)}
            >
              {isLast ? 'Finalizar bloque' : 'Siguiente'}
            </button>
          </div>
        </article>
        </div>
      </FocusLayerProvider>
    );
  }

  return (
    <div className="detail-grid">
      {error && (
        <div className="notice-box" role="status">
          {error}
        </div>
      )}

      {notice && (
        <div className="notice-box success" role="status">
          {notice}
        </div>
      )}

      {pausedSnapshot && (
        <>
          <PausedSessionCard
            contextTitle={pausedSnapshot.activeBlock.materia_nombre}
            progressText={`Reactivo ${
              Math.max(
                0,
                Math.min(
                  pausedSnapshot.currentIdx,
                  pausedSnapshot.activeBlock.reactivos.length - 1,
                ),
              ) + 1
            } de ${pausedSnapshot.activeBlock.reactivos.length}`}
            statusText="Tu avance y respuestas están guardados localmente. Puedes reanudar en el mismo reactivo o descartar el mini-bloque."
            discardLabel="Descartar"
            busy={busy}
            headingRef={pausedHeadingRef}
            onResume={handleResumePaused}
            onRequestDiscard={() => focus.openGuard('discard-paused')}
          />

          <FocusConfirmDialog
            open={focus.activeGuard === 'discard-paused'}
            title="¿Descartar este mini-bloque de diagnóstico?"
            description="Se borrará el avance guardado localmente para este mini-bloque y podrás iniciar uno nuevo cuando quieras."
            cancelLabel="Conservar en pausa"
            confirmLabel="Descartar mini-bloque"
            confirmVariant="warning"
            pending={busy}
            onConfirm={handleDiscardPaused}
            onCancel={focus.closeGuard}
          />
        </>
      )}

      {completedSummary && (
        <section className="card detail-grid" aria-labelledby="diag-summary-heading">
          <div className="detail-topbar">
            <h3 id="diag-summary-heading">Resumen del mini-bloque</h3>
            <span className="state-badge done">Calibrado</span>
          </div>
          <p className="tabular-num">
            Aciertos: {completedSummary.aciertos} / {completedSummary.total} · Saltados:{' '}
            {completedSummary.saltados} · Tiempo total: {completedSummary.tiempo_total_seg} s
          </p>
          <p className="caption">
            Los intentos del Diagnóstico calibran tu Dominio de tema y no generan Entradas de error.
          </p>
          <ul className="tema-list">
            {completedSummary.resumen_temas.map((t) => (
              <li key={t.tema_id} className="tema-item">
                <div className="detail-topbar">
                  <strong>{t.tema_nombre}</strong>
                  <span className="caption tabular-num">
                    Dominio inicial: {Math.round(t.dominio_nuevo * 100)}% ({t.aciertos}/{t.total})
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      {resumen && (
        <>
          <section className="card detail-grid" aria-labelledby="diag-materias-heading">
            <div>
              <h3 id="diag-materias-heading">Mini-bloques por Materia canónica</h3>
              <p className="small muted">
                Evalúa cada Materia compartida (~10–15 min) sin bloquear tu Plan de estudio.
              </p>
            </div>

            <ul className="practical-list">
              {resumen.materias.map((mat) => {
                const badge = ESTADO_MATERIA_LABELS[mat.estado];
                return (
                  <li key={mat.materia_id} className="practical-item">
                    <div className="detail-topbar">
                      <div>
                        <strong>{mat.materia_nombre}</strong>
                        <div className="badge-row" style={{ marginTop: 4 }}>
                          {mat.examenes_que_la_comparten.map((ex) => (
                            <span key={ex} className="caption">
                              {ex}
                            </span>
                          ))}
                        </div>
                      </div>
                      <div className="badge-row">
                        {mat.dominio_promedio !== null && (
                          <span className="caption tabular-num">
                            Dominio: {Math.round(mat.dominio_promedio * 100)}%
                          </span>
                        )}
                        <span className={`state-badge ${badge.className}`}>{badge.label}</span>
                        <button
                          type="button"
                          className="btn primary"
                          disabled={busy || Boolean(pausedSnapshot) || mat.reactivos_disponibles === 0}
                          onClick={() => void handleStartMateria(mat.materia_id)}
                        >
                          {mat.estado === 'completado' ? 'Repetir bloque' : 'Iniciar bloque'}
                        </button>
                      </div>
                    </div>
                  </li>
                );
              })}
            </ul>
          </section>

          {resumen.reportes_objetivos.length > 0 && (
            <section className="card detail-grid" aria-labelledby="diag-reportes-heading">
              <h3 id="diag-reportes-heading">Reporte honesto y Puntos de control</h3>
              <ul className="practical-list">
                {resumen.reportes_objetivos.map((rep) => (
                  <li key={rep.objetivo_id} className="practical-item">
                    <div className="detail-topbar">
                      <strong>
                        {rep.institucion_nombre} · {rep.carrera_nombre}
                      </strong>
                      <span
                        className={`state-badge ${
                          rep.brecha_critica ? 'pending' : rep.completo ? 'done' : 'planned'
                        }`}
                      >
                        {rep.brecha_critica
                          ? 'Brecha crítica'
                          : rep.completo
                            ? 'Diagnóstico completo'
                            : 'En progreso'}
                      </span>
                    </div>
                    <p className="small">{rep.resumen_honesto}</p>

                    {(rep.completo || rep.punto_control) && (
                      <MaiaHilo
                        accessToken={accessToken}
                        stream={apiClient.streamMaiaHilo}
                        contexto={contextoPuntoControl(rep, resumen.materias)}
                      />
                    )}

                    {rep.brecha_critica &&
                      !rep.punto_control &&
                      rep.punto_control_sugerido_fecha && (
                        <div className="block-actions">
                          <button
                            type="button"
                            className="btn primary"
                            disabled={busy}
                            onClick={() =>
                              void handleScheduleCheckpoint(
                                rep.objetivo_id,
                                rep.punto_control_sugerido_fecha!,
                              )
                            }
                          >
                            Agendar Punto de control ({rep.punto_control_sugerido_fecha})
                          </button>
                        </div>
                      )}

                    {rep.punto_control && rep.punto_control.estado === 'pendiente' && (
                      <div className="notice-box info">
                        <p>
                          Punto de control programado para{' '}
                          <strong className="tabular-num">
                            {rep.punto_control.fecha_programada}
                          </strong>
                          . Elige una decisión voluntaria:
                        </p>
                        <div className="block-actions">
                          {DECISION_LABELS.map((d) => (
                            <button
                              key={d.value}
                              type="button"
                              className="btn"
                              disabled={busy}
                              onClick={() =>
                                void handleResolveCheckpoint(rep.punto_control!.id, d.value)
                              }
                            >
                              {d.label}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
