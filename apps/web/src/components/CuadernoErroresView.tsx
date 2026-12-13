import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import { generateClientIntentoId } from '../services/offlinePracticeQueue';
import { ApiClient } from '../types/auth';
import { InstitucionCatalogo, MateriaTaxonomiaCatalogo } from '../types/catalogo';
import {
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
  const [repasoFeedback, setRepasoFeedback] = useState<ResponderRepasoErrorResponse | null>(null);
  const [showSteps, setShowSteps] = useState(false);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const startRef = useRef<number>(Date.now());
  const matFilterId = useId();
  const temaFilterId = useId();
  const instFilterId = useId();
  const razonFilterId = useId();
  const estadoFilterId = useId();
  const radioGroupName = useId();
  const legendId = useId();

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
      setRepasoFeedback(null);
      setShowSteps(false);
      startRef.current = Date.now();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo iniciar el repaso.');
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyRepaso() {
    if (!repasoQueue || !selectedClave) return;
    const item = repasoQueue.items[repasoIdx];
    const tiempoSeg = Math.max(1, Math.round((Date.now() - startRef.current) / 1000));

    setBusy(true);
    setError(null);
    try {
      const res = await apiClient.responderRepasoError(accessToken, {
        entrada_error_id: item.entrada_error_id,
        reactivo_id: item.reactivo.id,
        client_intento_id: generateClientIntentoId(),
        opcion_elegida: selectedClave,
        tiempo_activo_seg: tiempoSeg,
      });
      setRepasoFeedback(res);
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
      setRepasoFeedback(null);
      setNotice('Sesión de repaso finalizada.');
      void loadData(filters);
      return;
    }
    setRepasoIdx(repasoIdx + 1);
    setSelectedClave('');
    setRepasoFeedback(null);
    setShowSteps(false);
    startRef.current = Date.now();
  }

  async function handleUpdateEntrada(
    entrada: EntradaErrorItem,
    patch: { razon?: RazonError; nota_breve?: string },
  ) {
    setBusy(true);
    setError(null);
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
      setNotice('Entrada de error actualizada.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo actualizar la entrada.');
    } finally {
      setBusy(false);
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
                setRepasoFeedback(null);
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

          <fieldset className="reactivo-options" aria-labelledby={legendId}>
            <legend className="visually-hidden">Opciones de respuesta</legend>
            {item.reactivo.opciones.map((op) => {
              const checked = selectedClave === op.clave;
              let stateClass = '';
              if (repasoFeedback && checked) {
                stateClass = repasoFeedback.es_correcto ? ' correct' : ' incorrect';
              }
              return (
                <label key={op.clave} className={`reactivo-choice${stateClass}`}>
                  <input
                    type="radio"
                    name={radioGroupName}
                    value={op.clave}
                    aria-label={`Opción ${op.clave}`}
                    checked={checked}
                    disabled={Boolean(repasoFeedback)}
                    onChange={() => setSelectedClave(op.clave)}
                  />
                  <span className="reactivo-letter">{op.clave}</span>
                  <span>
                    <MathContent text={op.texto_md} />
                  </span>
                </label>
              );
            })}
          </fieldset>

          <div className="reactivo-actions">
            {!repasoFeedback ? (
              <button
                type="button"
                className="btn primary"
                disabled={busy || !selectedClave}
                onClick={() => void handleVerifyRepaso()}
              >
                Verificar respuesta
              </button>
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
                  {repasoFeedback.superada
                    ? 'Superada.'
                    : repasoFeedback.es_correcto
                      ? 'Correcto (aún pendiente).'
                      : 'Revisa este procedimiento.'}
                </strong>{' '}
                <MathContent text={repasoFeedback.explicacion_elegida_md} />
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
    <div className="detail-grid">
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

      <section className="card detail-grid" aria-labelledby="repaso-action-heading">
        <div className="detail-topbar">
          <div>
            <h3 id="repaso-action-heading">Repasar pendientes</h3>
            {data && (
              <p className="small muted tabular-num">
                Pendientes: {data.total_pendientes} · Elegibles (≥24 h):{' '}
                {data.total_elegibles_repaso} · Superadas: {data.total_superadas}
              </p>
            )}
          </div>
          <button
            type="button"
            className="btn primary"
            disabled={busy || !data || data.total_elegibles_repaso === 0}
            onClick={() => void handleStartRepaso()}
          >
            Repasar pendientes ({data?.total_elegibles_repaso ?? 0})
          </button>
        </div>
      </section>

      <PatronesAjustesPanel
        mode="patrones"
        accessToken={accessToken}
        apiClient={apiClient}
        onStartPractica={onStartPractica}
      />

      <section className="card detail-grid" aria-labelledby="filtros-errores-heading">
        <h3 id="filtros-errores-heading">Filtrar entradas</h3>
        <div className="selector-grid">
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
          <div className="detail-grid">
            {data.entradas.map((entrada) => (
              <article key={entrada.id} className="card detail-grid">
                <div className="detail-topbar">
                  <div>
                    <span className="caption">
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

                <div className="badge-row" role="group" aria-label="Razón del fallo">
                  {RAZONES_ERROR.map((r) => (
                    <button
                      key={r.value}
                      type="button"
                      className={`btn${entrada.razon === r.value ? ' primary' : ''}`}
                      disabled={busy}
                      onClick={() => void handleUpdateEntrada(entrada, { razon: r.value })}
                    >
                      {r.label}
                    </button>
                  ))}
                </div>

                <div className="selector-grid">
                  <div className="form-field">
                    <label htmlFor={`nota-${entrada.id}`}>Nota breve</label>
                    <input
                      id={`nota-${entrada.id}`}
                      type="text"
                      maxLength={240}
                      value={notaDrafts[entrada.id] ?? ''}
                      onChange={(e) =>
                        setNotaDrafts((prev) => ({ ...prev, [entrada.id]: e.target.value }))
                      }
                    />
                  </div>
                  <div style={{ display: 'flex', alignItems: 'end' }}>
                    <button
                      type="button"
                      className="btn"
                      disabled={busy}
                      onClick={() =>
                        void handleUpdateEntrada(entrada, {
                          nota_breve: notaDrafts[entrada.id] ?? '',
                        })
                      }
                    >
                      Guardar nota
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )
      )}
    </div>
  );
}
