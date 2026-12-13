import React, { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import firmaClaro from '../assets/logos/claro/estudIAmx-firma.svg';
import firmaOscuro from '../assets/logos/oscuro/estudIAmx-firma.svg';
import { ApiClient, TemaPreferido } from '../types/auth';
import {
  AreaCatalogo,
  CarreraCatalogo,
  InstitucionCatalogo,
  MateriaTaxonomiaCatalogo,
} from '../types/catalogo';
import {
  DisponibilidadRanura,
  EntrevistaResponse,
  NivelAutopercepcion,
  ObjetivoAdmisionItem,
  PrioridadObjetivo,
} from '../types/entrevista';
import { MaiaHilo } from './MaiaHilo';
import { Icon } from './Icon';

interface EntrevistaInicialProps {
  mode: 'onboarding' | 'edit';
  accessToken: string;
  apiClient: ApiClient;
  theme?: TemaPreferido;
  onToggleTheme?: () => void;
  onSignOut?: () => Promise<void>;
  onSaved: (response: EntrevistaResponse) => void;
}

const DIAS_SEMANA = [
  'Lunes',
  'Martes',
  'Miércoles',
  'Jueves',
  'Viernes',
  'Sábado',
  'Domingo',
];

const DEFAULT_VENTANA_INICIO = '2027-06-01';
const DEFAULT_VENTANA_FIN = '2027-07-15';
const DEFAULT_FECHA_ESTIMADA = '2027-06-15';

function buildDefaultDisponibilidad(existing: DisponibilidadRanura[]): DisponibilidadRanura[] {
  const byKey = new Map(existing.map((d) => [`${d.dia_semana}:${d.tipo_ranura}`, d]));
  const result: DisponibilidadRanura[] = [];
  for (let dia = 0; dia < 7; dia += 1) {
    const corta = byKey.get(`${dia}:corta`);
    result.push({
      dia_semana: dia,
      tipo_ranura: 'corta',
      duracion_minutos: corta?.duracion_minutos ?? 25,
      cantidad_ranuras: corta?.cantidad_ranuras ?? (dia < 5 ? 1 : 0),
    });
    const larga = byKey.get(`${dia}:larga`);
    result.push({
      dia_semana: dia,
      tipo_ranura: 'larga',
      duracion_minutos: larga?.duracion_minutos ?? 60,
      cantidad_ranuras: larga?.cantidad_ranuras ?? (dia >= 5 ? 1 : 0),
    });
  }
  return result;
}

export function EntrevistaInicial({
  mode,
  accessToken,
  apiClient,
  theme = 'claro',
  onToggleTheme,
  onSignOut,
  onSaved,
}: EntrevistaInicialProps) {
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const [instituciones, setInstituciones] = useState<InstitucionCatalogo[]>([]);
  const [selectedInstId, setSelectedInstId] = useState('');
  const [areas, setAreas] = useState<AreaCatalogo[]>([]);
  const [selectedAreaId, setSelectedAreaId] = useState('');
  const [carreras, setCarreras] = useState<CarreraCatalogo[]>([]);
  const [selectedCarreraId, setSelectedCarreraId] = useState('');
  const [selectedPrioridad, setSelectedPrioridad] = useState<PrioridadObjetivo>('principal');

  const [objetivos, setObjetivos] = useState<ObjetivoAdmisionItem[]>([]);
  const [tienePracticos, setTienePracticos] = useState(false);
  const [cuotaPracticaMin, setCuotaPracticaMin] = useState<number>(120);
  const [disponibilidad, setDisponibilidad] = useState<DisponibilidadRanura[]>(() =>
    buildDefaultDisponibilidad([]),
  );
  const [promedioStr, setPromedioStr] = useState<string>('');
  const [materias, setMaterias] = useState<MateriaTaxonomiaCatalogo[]>([]);
  const [autopercepcionMap, setAutopercepcionMap] = useState<Record<string, NivelAutopercepcion>>(
    {},
  );
  const [contextoAbierto, setContextoAbierto] = useState<string>('');

  const stepHeadingRef = useRef<HTMLHeadingElement>(null);
  const instId = useId();
  const areaId = useId();
  const carreraId = useId();
  const prioridadId = useId();
  const cuotaId = useId();
  const promedioId = useId();
  const contextoId = useId();

  const loadInitial = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [entrevista, instList, matList] = await Promise.all([
        apiClient.getEntrevista(accessToken),
        apiClient.getInstituciones(accessToken),
        apiClient.getMateriasTaxonomia(accessToken),
      ]);
      setInstituciones(instList);
      if (instList.length > 0) {
        setSelectedInstId(instList[0].id);
      }
      setMaterias(matList);

      setObjetivos(entrevista.objetivos);
      setTienePracticos(entrevista.tiene_componentes_practicos);
      setCuotaPracticaMin(
        entrevista.cuota_practica_semanal_min > 0 ? entrevista.cuota_practica_semanal_min : 120,
      );
      setDisponibilidad(buildDefaultDisponibilidad(entrevista.disponibilidad));
      setPromedioStr(
        entrevista.promedio_bachillerato !== null ? String(entrevista.promedio_bachillerato) : '',
      );
      setContextoAbierto(entrevista.contexto_abierto ?? '');

      const nextAuto: Record<string, NivelAutopercepcion> = {};
      for (const m of matList) {
        nextAuto[m.id] = 'regular';
      }
      for (const item of entrevista.autopercepcion) {
        nextAuto[item.materia_id] = item.nivel;
      }
      setAutopercepcionMap(nextAuto);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cargar la entrevista.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, apiClient]);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  useEffect(() => {
    if (!selectedInstId) return;
    let cancelled = false;
    void apiClient.getAreas(accessToken, selectedInstId).then((list) => {
      if (cancelled) return;
      setAreas(list);
      setSelectedAreaId(list[0]?.id ?? '');
    });
    return () => {
      cancelled = true;
    };
  }, [accessToken, apiClient, selectedInstId]);

  useEffect(() => {
    if (!selectedAreaId) return;
    let cancelled = false;
    void apiClient.getCarreras(accessToken, selectedAreaId).then((list) => {
      if (cancelled) return;
      setCarreras(list);
      setSelectedCarreraId(list[0]?.id ?? '');
    });
    return () => {
      cancelled = true;
    };
  }, [accessToken, apiClient, selectedAreaId]);

  const goToStep = useCallback((nextStep: 1 | 2 | 3) => {
    setError(null);
    setStep(nextStep);
    queueMicrotask(() => {
      stepHeadingRef.current?.focus();
    });
  }, []);

  async function handleAddObjetivo() {
    if (!selectedCarreraId) return;
    if (objetivos.some((o) => o.carrera_id === selectedCarreraId)) {
      setError('Esa Carrera ya está agregada en tus Objetivos de admisión.');
      return;
    }

    const inst = instituciones.find((i) => i.id === selectedInstId);
    const area = areas.find((a) => a.id === selectedAreaId);
    const carrera = carreras.find((c) => c.id === selectedCarreraId);
    if (!carrera) return;

    setError(null);
    try {
      const detalle = await apiClient.getExamenDetalle(accessToken, carrera.id);
      if (detalle.componentes_practicos.length > 0) {
        setTienePracticos(true);
      }
    } catch {
      // Non-blocking if detail lookup fails
    }

    setObjetivos((prev) => [
      ...prev,
      {
        carrera_id: carrera.id,
        carrera_nombre: carrera.nombre,
        institucion_nombre: inst?.nombre_corto ?? inst?.nombre ?? '',
        area_nombre: area?.nombre ?? '',
        prioridad: selectedPrioridad,
        estado: 'activo',
        ventana_inicio: DEFAULT_VENTANA_INICIO,
        ventana_fin: DEFAULT_VENTANA_FIN,
        fecha_examen_estimada: DEFAULT_FECHA_ESTIMADA,
      },
    ]);
  }

  function handleUpdateObjetivo(
    carreraIdTarget: string,
    patch: Partial<ObjetivoAdmisionItem>,
  ) {
    setObjetivos((prev) =>
      prev.map((o) => (o.carrera_id === carreraIdTarget ? { ...o, ...patch } : o)),
    );
  }

  function handleRemoveObjetivo(carreraIdTarget: string) {
    setObjetivos((prev) => prev.filter((o) => o.carrera_id !== carreraIdTarget));
  }

  function handleUpdateRanura(
    dia: number,
    tipo: 'corta' | 'larga',
    field: 'duracion_minutos' | 'cantidad_ranuras',
    value: number,
  ) {
    setDisponibilidad((prev) =>
      prev.map((r) =>
        r.dia_semana === dia && r.tipo_ranura === tipo ? { ...r, [field]: value } : r,
      ),
    );
  }

  function handleNextFromStep1() {
    const activeCount = objetivos.filter((o) => o.estado === 'activo').length;
    if (activeCount === 0) {
      setError('Agrega al menos un Objetivo de admisión activo para continuar.');
      return;
    }
    goToStep(2);
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setSavedNotice(null);

    const activeCount = objetivos.filter((o) => o.estado === 'activo').length;
    if (activeCount === 0) {
      setError('Agrega al menos un Objetivo de admisión activo.');
      return;
    }

    let promedioVal: number | null = null;
    if (promedioStr.trim().length > 0) {
      const parsed = Number(promedioStr);
      if (Number.isNaN(parsed) || parsed < 6 || parsed > 10) {
        setError('El promedio de bachillerato debe estar entre 6.0 y 10.0.');
        return;
      }
      promedioVal = parsed;
    }

    setSaving(true);
    try {
      const response = await apiClient.saveEntrevista(accessToken, {
        cuota_practica_semanal_min: tienePracticos ? cuotaPracticaMin : 0,
        promedio_bachillerato: promedioVal,
        contexto_abierto: contextoAbierto.trim() ? contextoAbierto.trim() : null,
        objetivos: objetivos.map((o) => ({
          carrera_id: o.carrera_id,
          prioridad: o.prioridad,
          estado: o.estado,
          ventana_inicio: o.ventana_inicio,
          ventana_fin: o.ventana_fin,
          fecha_examen_estimada: o.fecha_examen_estimada,
        })),
        disponibilidad,
        autopercepcion: materias.map((m) => ({
          materia_id: m.id,
          nivel: autopercepcionMap[m.id] ?? 'regular',
        })),
      });
      setSavedNotice('Entrevista y Objetivos de admisión guardados.');
      onSaved(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar la entrevista.');
    } finally {
      setSaving(false);
    }
  }

  const applicableMaterias = useMemo(() => materias, [materias]);

  const content = (
    <div className="detail-grid">
      <nav aria-label="Progreso de entrevista" className="progress-nav">
        <ol className="progress-steps">
          <li aria-current={step === 1 ? 'step' : undefined}>
            <button type="button" className="btn text" onClick={() => goToStep(1)}>
              1. Objetivos
            </button>
          </li>
          <li aria-current={step === 2 ? 'step' : undefined}>
            <button type="button" className="btn text" onClick={() => goToStep(2)}>
              2. Disponibilidad
            </button>
          </li>
          <li aria-current={step === 3 ? 'step' : undefined}>
            <button type="button" className="btn text" onClick={() => goToStep(3)}>
              3. Autopercepción
            </button>
          </li>
        </ol>
      </nav>

      {error && (
        <div className="notice-box" role="status" aria-live="polite">
          {error}
        </div>
      )}

      {savedNotice && (
        <div className="notice-box success" role="status" aria-live="polite">
          {savedNotice}
        </div>
      )}

      {loading ? (
        <div className="card" role="status">
          <p className="muted">Cargando entrevista inicial…</p>
        </div>
      ) : (
        <form onSubmit={(e) => void handleSubmit(e)} className="detail-grid" noValidate>
          {step === 1 && (
            <section className="card detail-grid" aria-labelledby="step1-heading">
              <h2 id="step1-heading" ref={stepHeadingRef} tabIndex={-1}>
                Paso 1 · Objetivos de admisión
              </h2>
              <p className="small muted">
                Elige las carreras a las que presentarás examen y su prioridad.
              </p>

              <div className="selector-grid">
                <div className="form-field">
                  <label htmlFor={instId}>Institución</label>
                  <select
                    id={instId}
                    value={selectedInstId}
                    onChange={(e) => setSelectedInstId(e.target.value)}
                  >
                    {instituciones.map((inst) => (
                      <option key={inst.id} value={inst.id}>
                        {inst.nombre_corto} — {inst.nombre}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-field">
                  <label htmlFor={areaId}>Área / División</label>
                  <select
                    id={areaId}
                    value={selectedAreaId}
                    onChange={(e) => setSelectedAreaId(e.target.value)}
                  >
                    {areas.map((area) => (
                      <option key={area.id} value={area.id}>
                        {area.nombre}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-field">
                  <label htmlFor={carreraId}>Carrera</label>
                  <select
                    id={carreraId}
                    value={selectedCarreraId}
                    onChange={(e) => setSelectedCarreraId(e.target.value)}
                  >
                    {carreras.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.nombre}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="detail-topbar">
                <div className="form-field" style={{ marginBottom: 0, minWidth: 180 }}>
                  <label htmlFor={prioridadId}>Prioridad</label>
                  <select
                    id={prioridadId}
                    value={selectedPrioridad}
                    onChange={(e) => setSelectedPrioridad(e.target.value as PrioridadObjetivo)}
                  >
                    <option value="principal">Principal (~75%)</option>
                    <option value="secundario">Secundario (~25%)</option>
                  </select>
                </div>

                <button type="button" className="btn" onClick={() => void handleAddObjetivo()}>
                  Agregar objetivo
                </button>
              </div>

              {objetivos.length > 0 && (
                <ul className="practical-list" aria-label="Objetivos seleccionados">
                  {objetivos.map((obj) => (
                    <li key={obj.carrera_id} className="practical-item">
                      <div className="detail-topbar">
                        <div>
                          <strong>{obj.carrera_nombre ?? obj.carrera_id}</strong>
                          <p className="caption">
                            {obj.institucion_nombre} {obj.area_nombre ? `· ${obj.area_nombre}` : ''}
                          </p>
                        </div>
                        <button
                          type="button"
                          className="btn text"
                          onClick={() => handleRemoveObjetivo(obj.carrera_id)}
                        >
                          Quitar
                        </button>
                      </div>

                      <div className="selector-grid">
                        <div className="form-field">
                          <label htmlFor={`prio-${obj.carrera_id}`}>Prioridad</label>
                          <select
                            id={`prio-${obj.carrera_id}`}
                            value={obj.prioridad}
                            onChange={(e) =>
                              handleUpdateObjetivo(obj.carrera_id, {
                                prioridad: e.target.value as PrioridadObjetivo,
                              })
                            }
                          >
                            <option value="principal">Principal</option>
                            <option value="secundario">Secundario</option>
                          </select>
                        </div>

                        <div className="form-field">
                          <label htmlFor={`fecha-${obj.carrera_id}`}>Fecha estimada</label>
                          <input
                            id={`fecha-${obj.carrera_id}`}
                            type="date"
                            value={obj.fecha_examen_estimada ?? DEFAULT_FECHA_ESTIMADA}
                            onChange={(e) =>
                              handleUpdateObjetivo(obj.carrera_id, {
                                fecha_examen_estimada: e.target.value,
                              })
                            }
                          />
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              )}

              <div className="detail-topbar">
                <span />
                <button type="button" className="btn primary" onClick={handleNextFromStep1}>
                  Continuar a disponibilidad
                </button>
              </div>
            </section>
          )}

          {step === 2 && (
            <section className="card detail-grid" aria-labelledby="step2-heading">
              <h2 id="step2-heading" ref={stepHeadingRef} tabIndex={-1}>
                Paso 2 · Disponibilidad semanal
              </h2>
              <p className="small muted">
                Diferencia tus huecos cortos (~20–30 min) y bloques largos (45–90 min).
              </p>

              <div className="availability-list">
                {DIAS_SEMANA.map((diaNombre, idx) => {
                  const corta = disponibilidad.find(
                    (r) => r.dia_semana === idx && r.tipo_ranura === 'corta',
                  );
                  const larga = disponibilidad.find(
                    (r) => r.dia_semana === idx && r.tipo_ranura === 'larga',
                  );
                  return (
                    <div key={diaNombre} className="practical-item">
                      <strong>{diaNombre}</strong>
                      <div className="selector-grid">
                        <div className="form-field">
                          <label htmlFor={`corta-cant-${idx}`}>Huecos cortos (25 min)</label>
                          <input
                            id={`corta-cant-${idx}`}
                            type="number"
                            min={0}
                            max={6}
                            value={corta?.cantidad_ranuras ?? 0}
                            onChange={(e) =>
                              handleUpdateRanura(
                                idx,
                                'corta',
                                'cantidad_ranuras',
                                Number(e.target.value),
                              )
                            }
                          />
                        </div>
                        <div className="form-field">
                          <label htmlFor={`larga-cant-${idx}`}>Bloques largos (60 min)</label>
                          <input
                            id={`larga-cant-${idx}`}
                            type="number"
                            min={0}
                            max={4}
                            value={larga?.cantidad_ranuras ?? 0}
                            onChange={(e) =>
                              handleUpdateRanura(
                                idx,
                                'larga',
                                'cantidad_ranuras',
                                Number(e.target.value),
                              )
                            }
                          />
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>

              {tienePracticos && (
                <div className="form-field">
                  <label htmlFor={cuotaId}>
                    Cuota semanal prioritaria para Componentes prácticos (min)
                  </label>
                  <input
                    id={cuotaId}
                    type="number"
                    min={0}
                    max={1200}
                    step={10}
                    value={cuotaPracticaMin}
                    onChange={(e) => setCuotaPracticaMin(Number(e.target.value))}
                  />
                </div>
              )}

              <div className="detail-topbar">
                <button type="button" className="btn" onClick={() => goToStep(1)}>
                  Anterior
                </button>
                <button type="button" className="btn primary" onClick={() => goToStep(3)}>
                  Continuar a autopercepción
                </button>
              </div>
            </section>
          )}

          {step === 3 && (
            <section className="card detail-grid" aria-labelledby="step3-heading">
              <h2 id="step3-heading" ref={stepHeadingRef} tabIndex={-1}>
                Paso 3 · Promedio, autopercepción y contexto
              </h2>

              <div className="form-field">
                <label htmlFor={promedioId}>
                  Promedio de bachillerato (opcional, ponderación 70/30 en UAM)
                </label>
                <input
                  id={promedioId}
                  type="number"
                  min={6}
                  max={10}
                  step={0.1}
                  placeholder="Ej. 8.5"
                  value={promedioStr}
                  onChange={(e) => setPromedioStr(e.target.value)}
                />
              </div>

              <div className="detail-grid">
                <h3>Autopercepción por Materia canónica</h3>
                {applicableMaterias.map((mat) => {
                  const currentNivel = autopercepcionMap[mat.id] ?? 'regular';
                  return (
                    <fieldset key={mat.id} className="autopercepcion-fieldset">
                      <legend>{mat.nombre}</legend>
                      <div className="radio-inline-group">
                        {(
                          [
                            { val: 'fuerte', label: 'Fuerte' },
                            { val: 'regular', label: 'Regular' },
                            { val: 'en_cero', label: 'En cero' },
                          ] as const
                        ).map((opt) => (
                          <label key={opt.val} className="radio-pill-label">
                            <input
                              type="radio"
                              name={`auto-${mat.id}`}
                              value={opt.val}
                              checked={currentNivel === opt.val}
                              onChange={() =>
                                setAutopercepcionMap((prev) => ({
                                  ...prev,
                                  [mat.id]: opt.val,
                                }))
                              }
                            />
                            <span>{opt.label}</span>
                          </label>
                        ))}
                      </div>
                    </fieldset>
                  );
                })}
              </div>

              <div className="form-field">
                <label htmlFor={contextoId}>
                  Contexto adicional (opcional: turnos de trabajo, horarios, preocupaciones)
                </label>
                <textarea
                  id={contextoId}
                  rows={3}
                  value={contextoAbierto}
                  onChange={(e) => setContextoAbierto(e.target.value)}
                />
              </div>

              <div className="detail-topbar">
                <button type="button" className="btn" onClick={() => goToStep(2)}>
                  Anterior
                </button>
                <button type="submit" className="btn primary" disabled={saving}>
                  {saving ? 'Guardando…' : 'Guardar entrevista'}
                </button>
              </div>
            </section>
          )}
        </form>
      )}

      {step === 3 && contextoAbierto.trim().length > 0 && (
        <MaiaHilo
          accessToken={accessToken}
          stream={apiClient.streamMaiaHilo}
          contexto={{
            tipo: 'entrevista_cierre',
            titulo: 'Cierre de la Entrevista inicial',
            detalle: `Respuesta abierta del Aspirante: ${contextoAbierto.trim()}`,
          }}
        />
      )}
    </div>
  );

  if (mode === 'onboarding') {
    const firmaSrc = theme === 'oscuro' ? firmaOscuro : firmaClaro;
    const themeLabel = theme === 'claro' ? 'Cambiar a tema oscuro' : 'Cambiar a tema claro';
    return (
      <div className="auth-page">
        <header className="auth-topbar">
          <img src={firmaSrc} alt="estudIAmx" className="auth-logo" />
          <div style={{ display: 'flex', gap: 8 }}>
            {onToggleTheme && (
              <button
                type="button"
                className="btn icon"
                onClick={onToggleTheme}
                aria-label={themeLabel}
              >
                <Icon name={theme === 'claro' ? 'moon' : 'sun'} />
              </button>
            )}
            {onSignOut && (
              <button type="button" className="btn" onClick={() => void onSignOut()}>
                Cerrar sesión
              </button>
            )}
          </div>
        </header>
        <main className="detail">
          <div className="detail-inner">
            <div className="detail-header">
              <h1>Entrevista inicial</h1>
              <p className="muted">
                Configura tus Objetivos de admisión y disponibilidad para construir tu Plan de estudio.
              </p>
            </div>
            {content}
          </div>
        </main>
      </div>
    );
  }

  return content;
}
