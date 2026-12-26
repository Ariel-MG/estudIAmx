import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import { generateClientIntentoId } from '../services/offlinePracticeQueue';
import { ApiClient } from '../types/auth';
import { InstitucionCatalogo, MateriaTaxonomiaCatalogo } from '../types/catalogo';
import {
  ETIQUETA_RAZON,
  EntradaErrorItem,
  ErroresFilters,
  ErroresListResponse,
  EstadoEntradaError,
  IniciarRepasoErroresResponse,
  RAZONES_ERROR,
  RazonError,
  ResponderRepasoErrorResponse,
} from '../types/errores';
import { MathContent, SafeCuratedImage, SafeSvgStimulus } from './MathContent';
import { PatronesAjustesPanel } from './PatronesAjustesPanel';
import { ReactivoOpciones, estadoOpcionRevisada, feedbackNoSe } from './ReactivoOpciones';

interface CuadernoErroresViewProps {
  accessToken: string;
  apiClient: ApiClient;
  onStartPractica?: (launch: { temaId: string; bloqueId?: string | null }) => void;
}

export function CuadernoErroresView({
  accessToken,
  apiClient,
  onStartPractica,
}: CuadernoErroresViewProps) {
  const [data, setData] = useState<ErroresListResponse | null>(null);
  const [materias, setMaterias] = useState<MateriaTaxonomiaCatalogo[]>([]);
  const [instituciones, setInstituciones] = useState<InstitucionCatalogo[]>([]);
  const [filters, setFilters] = useState<ErroresFilters>({});
  const [notaDrafts, setNotaDrafts] = useState<Record<string, string>>({});

  const [repasoQueue, setRepasoQueue] = useState<IniciarRepasoErroresResponse | null>(null);
  const [repasoIdx, setRepasoIdx] = useState(0);
  const [selectedClave, setSelectedClave] = useState('');
  const [repasoRevision, setRepasoRevision] = useState<{
    opcionElegida: string | null;
    resultado: ResponderRepasoErrorResponse;
  } | null>(null);
  const repasoFeedback = repasoRevision?.resultado ?? null;
  const answeredWithNoSe = repasoRevision?.opcionElegida === null;
  const [showSteps, setShowSteps] = useState(false);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [savingIds, setSavingIds] = useState<Record<string, boolean>>({});
  const [rowFeedback, setRowFeedback] = useState<
    Record<string, { type: 'success' | 'error'; message: string }>
  >({});
  const [expandedEntryId, setExpandedEntryId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const startRef = useRef<number>(Date.now());
  const triggerRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const matFilterId = useId();
  const temaFilterId = useId();
  const instFilterId = useId();
  const razonFilterId = useId();
  const estadoFilterId = useId();
  const radioGroupName = useId();
  const legendId = useId();
  const listBaseId = useId();

  const loadData = useCallback(
    async (activeFilters: ErroresFilters) => {
      setLoading(true);
      setError(null);
      try {
        const [errRes, matList, instList] = await Promise.all([
          apiClient.getErrores(accessToken, activeFilters),
          materias.length === 0 ? apiClient.getMateriasTaxonomia(accessToken) : Promise.resolve(materias),
          instituciones.length === 0 ? apiClient.getInstituciones(accessToken) : Promise.resolve(instituciones),
        ]);
        setData(errRes);
        if (materias.length === 0) setMaterias(matList);
        if (instituciones.length === 0) setInstituciones(instList);

        const drafts: Record<string, string> = {};
        for (const e of errRes.entradas) {
          drafts[e.id] = e.nota_breve ?? '';
        }
        setNotaDrafts(drafts);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'No se pudo cargar el Cuaderno de errores.');
      } finally {
        setLoading(false);
      }
    },
    [accessToken, apiClient, instituciones, materias],
  );

  useEffect(() => {
    void loadData(filters);
  }, [filters, loadData]);

  const allTemas = useMemo(() => {
    const source = filters.materia_id
      ? materias.filter((m) => m.id === filters.materia_id)
      : materias;
    return source.flatMap((m) => m.temas);
  }, [filters.materia_id, materias]);

  function clearRowFeedback(entradaId: string) {
    setRowFeedback((prev) => {
      if (!prev[entradaId]) return prev;
      const next = { ...prev };
      delete next[entradaId];
      return next;
    });
  }

  function closeEntryAndRestoreFocus(entradaId: string) {
    setExpandedEntryId(null);
    clearRowFeedback(entradaId);
    triggerRefs.current[entradaId]?.focus();
  }

  function handleToggleEntry(entradaId: string) {
    clearRowFeedback(entradaId);
    setExpandedEntryId((prev) => (prev === entradaId ? null : entradaId));
  }

  async function handleStartRepaso() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const queue = await apiClient.iniciarRepasoErrores(accessToken, 10);
      if (queue.items.length === 0) {
        setNotice('No hay entradas elegibles para repaso todavía (se requieren ≥24 h).');
        return;
      }
      setRepasoQueue(queue);
      setRepasoIdx(0);
      setSelectedClave('');
      setRepasoRevision(null);
      setShowSteps(false);
      startRef.current = Date.now();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo iniciar el repaso.');
    } finally {
      setBusy(false);
    }
  }

  async function handleSubmitRepaso(opcionElegida: string | null) {
    if (!repasoQueue) return;
    if (opcionElegida !== null && !opcionElegida) return;
    const item = repasoQueue.items[repasoIdx];
    const tiempoSeg = Math.max(1, Math.round((Date.now() - startRef.current) / 1000));
    const esNoSe = opcionElegida === null;

    if (esNoSe) {
      setSelectedClave('');
    }
    setBusy(true);
    setError(null);
    try {
      const res = await apiClient.responderRepasoError(accessToken, {
        entrada_error_id: item.entrada_error_id,
        reactivo_id: item.reactivo.id,
        client_intento_id: generateClientIntentoId(),
        opcion_elegida: opcionElegida,
        tiempo_activo_seg: tiempoSeg,
      });
      setRepasoRevision({ opcionElegida, resultado: res });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo registrar el intento.');
    } finally {
      setBusy(false);
    }
  }

  function handleNextRepaso() {
    if (!repasoQueue) return;
    if (repasoIdx + 1 >= repasoQueue.items.length) {
      setRepasoQueue(null);
      setRepasoRevision(null);
      setNotice('Sesión de repaso finalizada.');
      void loadData(filters);
      return;
    }
    setRepasoIdx(repasoIdx + 1);
    setSelectedClave('');
    setRepasoRevision(null);
    setShowSteps(false);
    startRef.current = Date.now();
  }

  async function handleUpdateEntrada(
    entrada: EntradaErrorItem,
    patch: { razon?: RazonError; nota_breve?: string },
  ) {
    setSavingIds((prev) => ({ ...prev, [entrada.id]: true }));
    clearRowFeedback(entrada.id);
    try {
      const updated = await apiClient.actualizarEntradaError(accessToken, entrada.id, patch);
      setData((prev) =>
        prev
          ? {
              ...prev,
              entradas: prev.entradas.map((e) => (e.id === updated.id ? updated : e)),
            }
          : prev,
      );
      if (patch.nota_breve !== undefined) {
        setNotaDrafts((prev) => ({ ...prev, [updated.id]: updated.nota_breve ?? '' }));
      }
      setRowFeedback((prev) => ({
        ...prev,
        [entrada.id]: {
          type: 'success',
          message: patch.nota_breve !== undefined ? 'Nota guardada.' : 'Razón guardada.',
        },
      }));
    } catch (err) {
      setRowFeedback((prev) => ({
        ...prev,
        [entrada.id]: {
          type: 'error',
          message: err instanceof Error ? err.message : 'No se pudo actualizar la entrada.',
        },
      }));
    } finally {
      setSavingIds((prev) => {
        const next = { ...prev };
        delete next[entrada.id];
        return next;
      });
    }
  }

  if (repasoQueue) {
    const item = repasoQueue.items[repasoIdx];
    const isLast = repasoIdx + 1 === repasoQueue.items.length;

    return (
      <div className="detail-grid">
        <div className="detail-topbar">
          <div>
            <strong>Repaso diferido</strong>
            <p className="caption tabular-num">
              Entrada {repasoIdx + 1} de {repasoQueue.items.length}
            </p>
          </div>
          <div className="badge-row">
            {item.es_variacion_equivalente && (
              <span className="state-badge planned">Variación equivalente</span>
            )}
            <button
              type="button"
              className="btn"
              onClick={() => {
                setRepasoQueue(null);
                setRepasoRevision(null);
                void loadData(filters);
              }}
            >
              Salir del repaso
            </button>
          </div>
        </div>

        {error && (
          <div className="notice-box" role="status">
            {error}
          </div>
        )}

        <article className="card reactivo-card" aria-labelledby={legendId}>
          <div className="detail-topbar">
            <span className="state-badge planned">{item.reactivo.estilo_etiqueta}</span>
            <span className="caption">{item.reactivo.examen_referencia_nombre}</span>
          </div>

          <div id={legendId} className="reactivo-enunciado">
            <MathContent text={item.reactivo.enunciado_md} />
          </div>

          {item.reactivo.estimulo_tipo === 'latex' && item.reactivo.estimulo_contenido && (
            <div className="stimulus-box">
              <MathContent text={`$$${item.reactivo.estimulo_contenido}$$`} />
            </div>
          )}

          {item.reactivo.estimulo_tipo === 'svg' && item.reactivo.estimulo_contenido && (
            <SafeSvgStimulus
              svgMarkup={item.reactivo.estimulo_contenido}
              label="Estímulo visual del reactivo"
            />
          )}

          {item.reactivo.estimulo_tipo === 'imagen_curada' && item.reactivo.estimulo_contenido && (
            <SafeCuratedImage
              src={item.reactivo.estimulo_contenido}
              alt="Imagen curada de apoyo para el reactivo"
            />
          )}

          <ReactivoOpciones
            name={radioGroupName}
            legendId={legendId}
            opciones={item.reactivo.opciones}
            seleccion={selectedClave}
            onSeleccionar={setSelectedClave}
            deshabilitado={Boolean(repasoFeedback)}
            estadoDe={(clave) =>
              estadoOpcionRevisada(
                clave,
                repasoRevision
                  ? { ...repasoRevision.resultado, opcionElegida: repasoRevision.opcionElegida }
                  : null,
              )
            }
          />

          <div className="reactivo-actions">
            {!repasoFeedback ? (
              <>
                <button
                  type="button"
                  className="btn primary"
                  disabled={busy || !selectedClave}
                  onClick={() => void handleSubmitRepaso(selectedClave)}
                >
                  Verificar respuesta
                </button>
                <button
                  type="button"
                  className="btn"
                  disabled={busy}
                  onClick={() => void handleSubmitRepaso(null)}
                >
                  No sé
                </button>
              </>
            ) : (
              <button
                type="button"
                className="btn primary"
                disabled={busy}
                onClick={handleNextRepaso}
              >
                {isLast ? 'Finalizar repaso' : 'Siguiente entrada'}
              </button>
            )}

            {repasoFeedback && (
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

          {repasoFeedback && (
            <div
              className={`notice-box ${repasoFeedback.es_correcto ? 'success' : ''}`}
              role="status"
              aria-live="polite"
            >
              <p>
                <strong>
                  {answeredWithNoSe
                    ? feedbackNoSe(repasoFeedback).titulo
                    : repasoFeedback.superada
                      ? 'Superada.'
                      : repasoFeedback.es_correcto
                        ? 'Correcto (aún pendiente).'
                        : 'Revisa este procedimiento.'}
                </strong>{' '}
                <MathContent
                  text={
                    answeredWithNoSe
                      ? feedbackNoSe(repasoFeedback).explicacion_md
                      : repasoFeedback.explicacion_elegida_md
                  }
                />
              </p>
            </div>
          )}

          {repasoFeedback && showSteps && (
            <div className="card">
              <h4>Desarrollo paso a paso</h4>
              <p className="small">
                <MathContent text={repasoFeedback.desarrollo_paso_a_paso_md} />
              </p>
            </div>
          )}
        </article>
      </div>
    );
  }

  return (
    <div className="cuaderno-root">
      {notice && (
        <div className="notice-box success" role="status">
          {notice}
        </div>
      )}

      {error && (
        <div className="notice-box" role="status">
          {error}
        </div>
      )}

      <section className="cuaderno-command" aria-label="Cola de repaso de pendientes">
        <dl className="cuaderno-stats tabular-num">
          <div className="cuaderno-stat">
            <dt>Pendientes</dt>
            <dd>{data?.total_pendientes ?? 0}</dd>
          </div>
          <div className="cuaderno-stat">
            <dt>Elegibles (≥24 h)</dt>
            <dd>{data?.total_elegibles_repaso ?? 0}</dd>
          </div>
          <div className="cuaderno-stat">
            <dt>Superadas</dt>
            <dd>{data?.total_superadas ?? 0}</dd>
          </div>
        </dl>
        <button
          type="button"
          className="btn primary"
          disabled={busy || !data || data.total_elegibles_repaso === 0}
          onClick={() => void handleStartRepaso()}
        >
          Repasar pendientes ({data?.total_elegibles_repaso ?? 0})
        </button>
      </section>

      <PatronesAjustesPanel
        mode="patrones"
        accessToken={accessToken}
        apiClient={apiClient}
        onStartPractica={onStartPractica}
      />

      <section className="cuaderno-filters" aria-label="Filtrar entradas">
        <div className="form-field">
          <label htmlFor={matFilterId}>Materia</label>
          <select
            id={matFilterId}
            value={filters.materia_id ?? ''}
            onChange={(e) =>
              setFilters((prev) => ({
                ...prev,
                materia_id: e.target.value || undefined,
                tema_id: undefined,
              }))
            }
          >
            <option value="">Todas</option>
            {materias.map((m) => (
              <option key={m.id} value={m.id}>
                {m.nombre}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor={temaFilterId}>Tema</label>
          <select
            id={temaFilterId}
            value={filters.tema_id ?? ''}
            onChange={(e) =>
              setFilters((prev) => ({ ...prev, tema_id: e.target.value || undefined }))
            }
          >
            <option value="">Todos</option>
            {allTemas.map((t) => (
              <option key={t.id} value={t.id}>
                {t.nombre}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor={instFilterId}>Institución</label>
          <select
            id={instFilterId}
            value={filters.institucion_id ?? ''}
            onChange={(e) =>
              setFilters((prev) => ({
                ...prev,
                institucion_id: e.target.value || undefined,
              }))
            }
          >
            <option value="">Todas</option>
            {instituciones.map((i) => (
              <option key={i.id} value={i.id}>
                {i.nombre_corto}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor={razonFilterId}>Razón</label>
          <select
            id={razonFilterId}
            value={filters.razon ?? ''}
            onChange={(e) =>
              setFilters((prev) => ({
                ...prev,
                razon: (e.target.value as RazonError) || undefined,
              }))
            }
          >
            <option value="">Todas</option>
            {RAZONES_ERROR.map((r) => (
              <option key={r.value} value={r.value}>
                {r.label}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor={estadoFilterId}>Estado</label>
          <select
            id={estadoFilterId}
            value={filters.estado ?? ''}
            onChange={(e) =>
              setFilters((prev) => ({
                ...prev,
                estado: (e.target.value as EstadoEntradaError) || undefined,
              }))
            }
          >
            <option value="">Todos</option>
            <option value="pendiente">Pendiente</option>
            <option value="superada">Superada</option>
          </select>
        </div>
      </section>

      {loading ? (
        <div className="card" role="status">
          <p className="muted">Cargando entradas de error…</p>
        </div>
      ) : data && data.entradas.length === 0 ? (
        <div className="card">
          <p className="muted">No hay Entradas de error con los filtros seleccionados.</p>
        </div>
      ) : (
        data && (
          <div className="cuaderno-list">
            {data.entradas.map((entrada) => {
              const isExpanded = expandedEntryId === entrada.id;
              const isSaving = Boolean(savingIds[entrada.id]);
              const hasNota = Boolean(entrada.nota_breve && entrada.nota_breve.trim().length > 0);
              const hasClassification = Boolean(entrada.razon || hasNota);
              const triggerLabel = hasClassification ? 'Editar' : 'Clasificar';
              const contextId = `${listBaseId}-ctx-${entrada.id}`;
              const panelId = `${listBaseId}-panel-${entrada.id}`;
              const notaInputId = `${listBaseId}-nota-${entrada.id}`;
              const feedback = rowFeedback[entrada.id];

              return (
                <article
                  key={entrada.id}
                  className={`cuaderno-entry${isExpanded ? ' is-expanded' : ''}`}
                  onKeyDown={(e) => {
                    if (e.key === 'Escape' && isExpanded) {
                      e.preventDefault();
                      e.stopPropagation();
                      closeEntryAndRestoreFocus(entrada.id);
                    }
                  }}
                >
                  <div className="detail-topbar">
                    <div>
                      <span id={contextId} className="caption">
                        {entrada.materia_nombre} · {entrada.tema_nombre}
                        {entrada.institucion_nombre ? ` · ${entrada.institucion_nombre}` : ''}
                      </span>
                    </div>
                    <div className="badge-row">
                      <span className="caption tabular-num">
                        Fallos: {entrada.veces_fallado}
                      </span>
                      <span
                        className={`state-badge ${
                          entrada.estado === 'superada' ? 'done' : 'pending'
                        }`}
                      >
                        {entrada.estado === 'superada' ? 'Superada' : 'Pendiente'}
                      </span>
                    </div>
                  </div>

                  <p>{entrada.reactivo_enunciado_resumen}</p>

                  <div className="cuaderno-entry-summary">
                    <div className="badge-row">
                      <span
                        className={`cuaderno-reason-pill ${
                          entrada.razon ? 'classified' : 'unclassified'
                        }`}
                      >
                        {entrada.razon ? ETIQUETA_RAZON[entrada.razon] : 'Sin clasificar'}
                      </span>
                      {hasNota && <span className="cuaderno-note-indicator">Con nota</span>}
                    </div>
                    <button
                      ref={(el) => {
                        triggerRefs.current[entrada.id] = el;
                      }}
                      type="button"
                      className="btn"
                      aria-expanded={isExpanded}
                      aria-controls={isExpanded ? panelId : undefined}
                      aria-describedby={contextId}
                      onClick={() => handleToggleEntry(entrada.id)}
                    >
                      {triggerLabel}
                    </button>
                  </div>

                  {isExpanded && (
                    <div
                      id={panelId}
                      className="cuaderno-entry-editor"
                      aria-busy={isSaving || undefined}
                    >
                      <div className="badge-row" role="group" aria-label="Razón del fallo">
                        {RAZONES_ERROR.map((r) => (
                          <button
                            key={r.value}
                            type="button"
                            className={`btn${entrada.razon === r.value ? ' primary' : ''}`}
                            aria-pressed={entrada.razon === r.value}
                            disabled={isSaving}
                            onClick={() => void handleUpdateEntrada(entrada, { razon: r.value })}
                          >
                            {r.label}
                          </button>
                        ))}
                      </div>

                      <div className="cuaderno-note-row">
                        <div className="form-field">
                          <label htmlFor={notaInputId}>Nota breve</label>
                          <input
                            id={notaInputId}
                            type="text"
                            maxLength={240}
                            disabled={isSaving}
                            value={notaDrafts[entrada.id] ?? ''}
                            onChange={(e) => {
                              const value = e.target.value;
                              setNotaDrafts((prev) => ({
                                ...prev,
                                [entrada.id]: value,
                              }));
                              clearRowFeedback(entrada.id);
                            }}
                          />
                        </div>
                        <div className="cuaderno-editor-actions">
                          <button
                            type="button"
                            className="btn"
                            disabled={isSaving}
                            onClick={() =>
                              void handleUpdateEntrada(entrada, {
                                nota_breve: notaDrafts[entrada.id] ?? '',
                              })
                            }
                          >
                            Guardar nota
                          </button>
                          <button
                            type="button"
                            className="btn text"
                            onClick={() => closeEntryAndRestoreFocus(entrada.id)}
                          >
                            Listo
                          </button>
                        </div>
                      </div>

                      {feedback && (
                        <p
                          className={`cuaderno-inline-feedback ${
                            feedback.type === 'success' ? 'is-success' : 'is-error'
                          }`}
                          role="status"
                          aria-live="polite"
                        >
                          {feedback.message}
                        </p>
                      )}
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )
      )}
    </div>
  );
}
