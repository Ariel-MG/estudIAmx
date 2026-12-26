import React, { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import { ApiClient } from '../types/auth';
import {
  AreaCatalogo,
  CarreraCatalogo,
  ExamenDetalleCatalogo,
  InstitucionCatalogo,
  MateriaTaxonomiaCatalogo,
  ReglasPonderacion,
} from '../types/catalogo';
import { GuiaPracticaDetail, hasGuiaPracticaContent } from './GuiaPracticaDetail';

interface CatalogoExplorerProps {
  accessToken: string;
  apiClient: ApiClient;
}

type CatalogTab = 'examenes' | 'materias';

function formatPonderacion(reglas: ReglasPonderacion): string {
  if (reglas.tipo === 'ponderado_bachillerato') {
    const examenPct = Math.round((reglas.peso_examen ?? 0.7) * 100);
    const promedioPct = Math.round((reglas.peso_promedio ?? 0.3) * 100);
    const base = `${examenPct}% examen + ${promedioPct}% promedio de bachillerato`;
    if (typeof reglas.promedio_minimo === 'number') {
      return `${base} (mín. ${reglas.promedio_minimo.toFixed(1)})`;
    }
    return base;
  }
  if (reglas.tipo === 'aciertos_directos') {
    return '100% aciertos del examen';
  }
  if (reglas.tipo === 'etapas_eliminatorias') {
    return 'Etapas eliminatorias';
  }
  return reglas.tipo;
}

export function CatalogoExplorer({ accessToken, apiClient }: CatalogoExplorerProps) {
  const [activeTab, setActiveTab] = useState<CatalogTab>('examenes');

  const [instituciones, setInstituciones] = useState<InstitucionCatalogo[]>([]);
  const [selectedInstId, setSelectedInstId] = useState<string>('');

  const [areas, setAreas] = useState<AreaCatalogo[]>([]);
  const [selectedAreaId, setSelectedAreaId] = useState<string>('');

  const [carreras, setCarreras] = useState<CarreraCatalogo[]>([]);
  const [selectedCarreraId, setSelectedCarreraId] = useState<string>('');

  const [examen, setExamen] = useState<ExamenDetalleCatalogo | null>(null);
  const [loadingExam, setLoadingExam] = useState<boolean>(true);
  const [examError, setExamError] = useState<string | null>(null);

  const [materias, setMaterias] = useState<MateriaTaxonomiaCatalogo[] | null>(null);
  const [loadingMaterias, setLoadingMaterias] = useState<boolean>(false);
  const [materiasError, setMateriasError] = useState<string | null>(null);

  const tabExamenesRef = useRef<HTMLButtonElement>(null);
  const tabMateriasRef = useRef<HTMLButtonElement>(null);

  const areaSelectId = useId();
  const carreraSelectId = useId();
  const examTabId = useId();
  const materiasTabId = useId();

  const loadInstituciones = useCallback(async () => {
    setLoadingExam(true);
    setExamError(null);
    try {
      const list = await apiClient.getInstituciones(accessToken);
      setInstituciones(list);
      if (list.length > 0) {
        setSelectedInstId((prev) => (list.some((i) => i.id === prev) ? prev : list[0].id));
      } else {
        setSelectedInstId('');
        setAreas([]);
        setCarreras([]);
        setExamen(null);
        setLoadingExam(false);
      }
    } catch (err) {
      setExamError(err instanceof Error ? err.message : 'No se pudo cargar el catálogo.');
      setLoadingExam(false);
    }
  }, [accessToken, apiClient]);

  useEffect(() => {
    void loadInstituciones();
  }, [loadInstituciones]);

  useEffect(() => {
    if (!selectedInstId) {
      return;
    }
    let cancelled = false;
    setLoadingExam(true);
    setExamError(null);
    void apiClient
      .getAreas(accessToken, selectedInstId)
      .then((list) => {
        if (cancelled) return;
        setAreas(list);
        if (list.length > 0) {
          setSelectedAreaId(list[0].id);
        } else {
          setSelectedAreaId('');
          setCarreras([]);
          setSelectedCarreraId('');
          setExamen(null);
          setLoadingExam(false);
        }
      })
      .catch((err) => {
        if (cancelled) return;
        setExamError(err instanceof Error ? err.message : 'No se pudieron cargar las áreas.');
        setLoadingExam(false);
      });
    return () => {
      cancelled = true;
    };
  }, [accessToken, apiClient, selectedInstId]);

  useEffect(() => {
    if (!selectedAreaId) {
      return;
    }
    let cancelled = false;
    setLoadingExam(true);
    setExamError(null);
    void apiClient
      .getCarreras(accessToken, selectedAreaId)
      .then((list) => {
        if (cancelled) return;
        setCarreras(list);
        if (list.length > 0) {
          setSelectedCarreraId(list[0].id);
        } else {
          setSelectedCarreraId('');
          setExamen(null);
          setLoadingExam(false);
        }
      })
      .catch((err) => {
        if (cancelled) return;
        setExamError(err instanceof Error ? err.message : 'No se pudieron cargar las carreras.');
        setLoadingExam(false);
      });
    return () => {
      cancelled = true;
    };
  }, [accessToken, apiClient, selectedAreaId]);

  useEffect(() => {
    if (!selectedCarreraId) {
      return;
    }
    let cancelled = false;
    setLoadingExam(true);
    setExamError(null);
    void apiClient
      .getExamenDetalle(accessToken, selectedCarreraId)
      .then((detail) => {
        if (cancelled) return;
        setExamen(detail);
        setLoadingExam(false);
      })
      .catch((err) => {
        if (cancelled) return;
        setExamError(err instanceof Error ? err.message : 'No se pudo cargar el examen.');
        setLoadingExam(false);
      });
    return () => {
      cancelled = true;
    };
  }, [accessToken, apiClient, selectedCarreraId]);

  const loadMaterias = useCallback(async () => {
    setLoadingMaterias(true);
    setMateriasError(null);
    try {
      const list = await apiClient.getMateriasTaxonomia(accessToken);
      setMaterias(list);
    } catch (err) {
      setMateriasError(err instanceof Error ? err.message : 'No se pudieron cargar las materias.');
    } finally {
      setLoadingMaterias(false);
    }
  }, [accessToken, apiClient]);

  useEffect(() => {
    if (activeTab === 'materias' && materias === null && !loadingMaterias) {
      void loadMaterias();
    }
  }, [activeTab, loadMaterias, loadingMaterias, materias]);

  function handleTabKeyDown(event: React.KeyboardEvent<HTMLDivElement>) {
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      event.preventDefault();
      if (activeTab === 'examenes') {
        setActiveTab('materias');
        tabMateriasRef.current?.focus();
      } else {
        setActiveTab('examenes');
        tabExamenesRef.current?.focus();
      }
    }
  }

  const selectedCarreraObj = useMemo(
    () => carreras.find((c) => c.id === selectedCarreraId) ?? null,
    [carreras, selectedCarreraId],
  );

  return (
    <div className="catalog-explorer">
      <div
        className="tablist"
        role="tablist"
        aria-label="Vistas del catálogo académico"
        onKeyDown={handleTabKeyDown}
      >
        <button
          ref={tabExamenesRef}
          id={examTabId}
          type="button"
          role="tab"
          aria-selected={activeTab === 'examenes'}
          tabIndex={activeTab === 'examenes' ? 0 : -1}
          onClick={() => setActiveTab('examenes')}
        >
          Exámenes de admisión
        </button>
        <button
          ref={tabMateriasRef}
          id={materiasTabId}
          type="button"
          role="tab"
          aria-selected={activeTab === 'materias'}
          tabIndex={activeTab === 'materias' ? 0 : -1}
          onClick={() => setActiveTab('materias')}
        >
          Materias y Temas canónicos
        </button>
      </div>

      <div role="tabpanel" aria-labelledby={examTabId} hidden={activeTab !== 'examenes'}>
        {activeTab === 'examenes' && (
          <div className="detail-grid">
            <div className="catalog-banner">
              <div className="catalog-inst-tabs" role="group" aria-label="Institución">
                {instituciones.map((inst) => (
                  <button
                    key={inst.id}
                    type="button"
                    className={`catalog-inst-tab${selectedInstId === inst.id ? ' active' : ''}`}
                    aria-pressed={selectedInstId === inst.id}
                    onClick={() => setSelectedInstId(inst.id)}
                  >
                    {inst.nombre_corto}
                  </button>
                ))}
              </div>
              <div className="catalog-selects">
                <div className="form-field">
                  <label htmlFor={areaSelectId}>Área / División</label>
                  <select
                    id={areaSelectId}
                    value={selectedAreaId}
                    onChange={(e) => setSelectedAreaId(e.target.value)}
                    disabled={areas.length === 0}
                  >
                    {areas.map((area) => (
                      <option key={area.id} value={area.id}>
                        {area.nombre}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-field">
                  <label htmlFor={carreraSelectId}>Carrera</label>
                  <select
                    id={carreraSelectId}
                    value={selectedCarreraId}
                    onChange={(e) => setSelectedCarreraId(e.target.value)}
                    disabled={carreras.length === 0}
                  >
                    {carreras.map((carrera) => (
                      <option key={carrera.id} value={carrera.id}>
                        {carrera.nombre}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {examError && (
              <div className="notice-box" role="status">
                <p>{examError}</p>
                <button type="button" className="btn" onClick={() => void loadInstituciones()}>
                  Reintentar
                </button>
              </div>
            )}

            {loadingExam && !examError && (
              <div className="card" role="status" aria-live="polite">
                <p className="muted">Cargando estructura del examen…</p>
              </div>
            )}

            {!loadingExam && !examError && examen && (
              <article className="catalog-sheet">
                <div className="catalog-sheet-head">
                  <div>
                    <h3>{examen.nombre}</h3>
                    <p className="small muted">
                      {examen.institucion_nombre} · {examen.area_nombre} · {examen.carrera_nombre}
                    </p>
                  </div>
                  <div className="catalog-chips tabular-num">
                    <span className="catalog-chip">{examen.duracion_minutos} min</span>
                    <span className="catalog-chip">
                      <span>{examen.total_reactivos}</span> reactivos
                    </span>
                    <span className="catalog-chip">
                      {examen.num_incisos} incisos (A–{String.fromCharCode(64 + examen.num_incisos)})
                    </span>
                    <span className="catalog-chip">
                      {formatPonderacion(examen.reglas_ponderacion)}
                    </span>
                  </div>
                </div>

                {selectedCarreraObj?.nota_admision && (
                  <div className="notice-box info">{selectedCarreraObj.nota_admision}</div>
                )}

                {examen.secciones_teoricas.map((seccion) => {
                  const captionId = `sec-caption-${seccion.id}`;
                  const seccionDesc = seccion.descripcion?.trim() || null;
                  return (
                    <div key={seccion.id} className="detail-grid">
                      <h4>{seccion.nombre}</h4>
                      {seccionDesc && (
                        <p className="small muted catalog-section-note">{seccionDesc}</p>
                      )}
                      <div
                        tabIndex={0}
                        role="region"
                        aria-labelledby={captionId}
                        className="table-wrapper"
                      >
                        <table className="catalog-table">
                          <caption id={captionId} className="visually-hidden">
                            Distribución de materias en {seccion.nombre}
                          </caption>
                          <thead>
                            <tr>
                              <th scope="col">Materia</th>
                              <th scope="col" className="num-col">Reactivos</th>
                              <th scope="col" className="num-col">Peso</th>
                            </tr>
                          </thead>
                          <tbody>
                            {seccion.materias.map((mat) => (
                              <tr key={mat.materia_id}>
                                <th scope="row">{mat.materia_nombre}</th>
                                <td className="num-col tabular-num">{mat.num_reactivos}</td>
                                <td className="num-col tabular-num">{mat.peso_porcentaje}%</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  );
                })}

                {examen.componentes_practicos.length > 0 && (
                  <div className="catalog-practical-box">
                    <div className="catalog-practical-head">
                      <h4>Componentes prácticos</h4>
                      <span className="caption tabular-num">
                        {examen.componentes_practicos.length} etapas
                      </span>
                    </div>
                    <ul className="catalog-practical-list">
                      {examen.componentes_practicos.map((comp) => {
                        const hasGuia = hasGuiaPracticaContent(comp.guia_practica);
                        return (
                          <li key={comp.id} className="catalog-practical-item">
                            <div className="catalog-practical-item-top">
                              <strong>{comp.nombre}</strong>
                              <span
                                className={`catalog-practical-tag${comp.obligatorio ? '' : ' optional'}`}
                              >
                                {comp.obligatorio ? 'Obligatorio' : 'Opcional'}
                              </span>
                            </div>
                            {comp.descripcion.trim() && (
                              <p className="small muted">{comp.descripcion}</p>
                            )}
                            {hasGuia && (
                              <div className="catalog-practical-guide">
                                <GuiaPracticaDetail guia={comp.guia_practica!} />
                              </div>
                            )}
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                )}
              </article>
            )}
          </div>
        )}
      </div>

      <div role="tabpanel" aria-labelledby={materiasTabId} hidden={activeTab !== 'materias'}>
        {activeTab === 'materias' && (
          <div className="detail-grid">
            {materiasError && (
              <div className="notice-box" role="status">
                <p>{materiasError}</p>
                <button type="button" className="btn" onClick={() => void loadMaterias()}>
                  Reintentar
                </button>
              </div>
            )}

            {loadingMaterias && !materiasError && (
              <div className="card" role="status" aria-live="polite">
                <p className="muted">Cargando taxonomía canónica…</p>
              </div>
            )}

            {!loadingMaterias && !materiasError && materias && materias.length === 0 && (
              <div className="card">
                <p className="muted">No hay materias registradas en el catálogo.</p>
              </div>
            )}

            {!loadingMaterias &&
              !materiasError &&
              materias &&
              materias.map((materia) => {
                const temaById = new Map(materia.temas.map((t) => [t.id, t.nombre]));
                return (
                  <article key={materia.id} className="card detail-grid">
                    <div className="detail-topbar">
                      <h3>{materia.nombre}</h3>
                      <div className="badge-row">
                        {materia.examenes_que_la_comparten.map((exName) => (
                          <span key={exName} className="state-badge planned">
                            {exName}
                          </span>
                        ))}
                      </div>
                    </div>

                    {materia.temas.length > 0 ? (
                      <ul className="tema-list">
                        {materia.temas.map((tema) => {
                          const prereqNames = tema.prerrequisito_ids
                            .map((id) => temaById.get(id))
                            .filter((n): n is string => Boolean(n));
                          return (
                            <li key={tema.id} className="tema-item">
                              <span>{tema.nombre}</span>
                              {prereqNames.length > 0 && (
                                <span className="caption">
                                  Prerrequisito: {prereqNames.join(', ')}
                                </span>
                              )}
                            </li>
                          );
                        })}
                      </ul>
                    ) : (
                      <p className="small muted">Sin temas registrados.</p>
                    )}
                  </article>
                );
              })}
          </div>
        )}
      </div>
    </div>
  );
}
