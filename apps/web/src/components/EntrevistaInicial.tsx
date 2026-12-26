import React, { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import firmaClaro from '../assets/logos/claro/estudIAmx-firma.svg';
import firmaOscuro from '../assets/logos/oscuro/estudIAmx-firma.svg';
import { ApiClient, TemaPreferido } from '../types/auth';
import {
  AreaCatalogo,
  CarreraCatalogo,
  ComponentePracticoCatalogo,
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
import { TouchStepper } from './TouchStepper';
import { contextoEntrevistaCierre } from '../services/maiaContextos';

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
const MAX_BLOQUES_CORTOS = 6;
const MAX_BLOQUES_LARGOS = 4;
const BLOQUE_PRACTICO_MIN = 40;
const MAX_CUOTA_PRACTICA_MIN = 1200;

interface WeeklyPreset {
  id: 'ligero' | 'estandar' | 'intensivo';
  label: string;
  cortasLunVie: number;
  largasLunVie: number;
  cortasSabDom: number;
  largasSabDom: number;
}

const PRESETS_SEMANA: readonly WeeklyPreset[] = [
  {
    id: 'ligero',
    label: 'Ligero ~4 h/sem',
    cortasLunVie: 1,
    largasLunVie: 0,
    cortasSabDom: 0,
    largasSabDom: 1,
  },
  {
    id: 'estandar',
    label: 'Estándar ~7 h/sem',
    cortasLunVie: 2,
    largasLunVie: 0,
    cortasSabDom: 1,
    largasSabDom: 1,
  },
  {
    id: 'intensivo',
    label: 'Intensivo ~11 h/sem',
    cortasLunVie: 1,
    largasLunVie: 1,
    cortasSabDom: 0,
    largasSabDom: 2,
  },
];

function applyPresetDisponibilidad(
  current: DisponibilidadRanura[],
  preset: WeeklyPreset,
): DisponibilidadRanura[] {
  const byKey = new Map(current.map((d) => [`${d.dia_semana}:${d.tipo_ranura}`, d]));
  const result: DisponibilidadRanura[] = [];
  for (let dia = 0; dia < 7; dia += 1) {
    const isWeekend = dia >= 5;
    const corta = byKey.get(`${dia}:corta`);
    result.push({
      dia_semana: dia,
      tipo_ranura: 'corta',
      duracion_minutos: corta?.duracion_minutos ?? 25,
      cantidad_ranuras: isWeekend ? preset.cortasSabDom : preset.cortasLunVie,
    });
    const larga = byKey.get(`${dia}:larga`);
    result.push({
      dia_semana: dia,
      tipo_ranura: 'larga',
      duracion_minutos: larga?.duracion_minutos ?? 60,
      cantidad_ranuras: isWeekend ? preset.largasSabDom : preset.largasLunVie,
    });
  }
  return result;
}

function formatHorasSemanales(totalMinutos: number): string {
  if (totalMinutos === 0) return '0 h/sem';
  if (totalMinutos % 60 === 0) return `${totalMinutos / 60} h/sem`;
  return `~${(totalMinutos / 60).toFixed(1)} h/sem`;
}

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
  const [loadingAreas, setLoadingAreas] = useState(false);
  const [selectedAreaId, setSelectedAreaId] = useState('');
  const [carreras, setCarreras] = useState<CarreraCatalogo[]>([]);
  const [loadingCarreras, setLoadingCarreras] = useState(false);
  const [selectedCarreraId, setSelectedCarreraId] = useState('');
  const [addingObjetivo, setAddingObjetivo] = useState(false);

  const [objetivos, setObjetivos] = useState<ObjetivoAdmisionItem[]>([]);
  const [tienePracticos, setTienePracticos] = useState(false);
  const [initialComponentesPracticos, setInitialComponentesPracticos] = useState<
    ComponentePracticoCatalogo[]
  >([]);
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
  const initialPracticosRef = useRef(false);
  const initialCarrerasRef = useRef<Set<string>>(new Set());
  const practicosByCarreraRef = useRef<Record<string, boolean>>({});
  const instId = useId();
  const areaId = useId();
  const carreraId = useId();
  const promedioId = useId();
  const contextoId = useId();

  const resetCascadeSelections = useCallback(() => {
    setSelectedInstId('');
    setAreas([]);
    setSelectedAreaId('');
    setCarreras([]);
    setSelectedCarreraId('');
  }, []);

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
      resetCascadeSelections();
      setMaterias(matList);

      initialPracticosRef.current = entrevista.tiene_componentes_practicos;
      initialCarrerasRef.current = new Set(entrevista.objetivos.map((o) => o.carrera_id));
      const initialMap: Record<string, boolean> = {};
      for (const obj of entrevista.objetivos) {
        if (obj.componentes_practicos !== undefined) {
          initialMap[obj.carrera_id] = obj.componentes_practicos.length > 0;
        }
      }
      practicosByCarreraRef.current = initialMap;
      setObjetivos(entrevista.objetivos);
      setInitialComponentesPracticos(entrevista.componentes_practicos ?? []);
      setTienePracticos(entrevista.tiene_componentes_practicos);
      setCuotaPracticaMin(
        entrevista.cuota_practica_semanal_min > 0
          ? entrevista.cuota_practica_semanal_min
          : entrevista.tiene_componentes_practicos
            ? 0
            : 120,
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
  }, [accessToken, apiClient, resetCascadeSelections]);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  useEffect(() => {
    if (!selectedInstId) {
      setAreas([]);
      setSelectedAreaId('');
      setCarreras([]);
      setSelectedCarreraId('');
      setLoadingAreas(false);
      return;
    }
    let cancelled = false;
    setLoadingAreas(true);
    setAreas([]);
    setSelectedAreaId('');
    setCarreras([]);
    setSelectedCarreraId('');
    void apiClient
      .getAreas(accessToken, selectedInstId)
      .then((list) => {
        if (cancelled) return;
        setAreas(list);
        setSelectedAreaId('');
      })
      .finally(() => {
        if (!cancelled) setLoadingAreas(false);
      });
    return () => {
      cancelled = true;
    };
  }, [accessToken, apiClient, selectedInstId]);

  useEffect(() => {
    if (!selectedAreaId) {
      setCarreras([]);
      setSelectedCarreraId('');
      setLoadingCarreras(false);
      return;
    }
    let cancelled = false;
    setLoadingCarreras(true);
    setCarreras([]);
    setSelectedCarreraId('');
    void apiClient
      .getCarreras(accessToken, selectedAreaId)
      .then((list) => {
        if (cancelled) return;
        setCarreras(list);
        setSelectedCarreraId('');
      })
      .finally(() => {
        if (!cancelled) setLoadingCarreras(false);
      });
    return () => {
      cancelled = true;
    };
  }, [accessToken, apiClient, selectedAreaId]);

  const activeObjetivosCount = useMemo(
    () => objetivos.filter((o) => o.estado === 'activo').length,
    [objetivos],
  );

  const commitStep = useCallback((nextStep: 1 | 2 | 3) => {
    setError(null);
    setStep(nextStep);
    queueMicrotask(() => {
      stepHeadingRef.current?.focus();
    });
  }, []);

  const goToStep = useCallback(
    (nextStep: 1 | 2 | 3) => {
      if (nextStep > 1 && activeObjetivosCount === 0) {
        setError('Agrega al menos un Objetivo de admisión activo para continuar.');
        return;
      }
      commitStep(nextStep);
    },
    [activeObjetivosCount, commitStep],
  );

  const recalcTienePracticos = useCallback((nextObjetivos: ObjetivoAdmisionItem[]) => {
    const active = nextObjetivos.filter((o) => o.estado === 'activo');
    if (active.length === 0) {
      setTienePracticos(false);
      return;
    }
    const knownPracticos = active.some(
      (o) =>
        (o.componentes_practicos && o.componentes_practicos.length > 0) ||
        practicosByCarreraRef.current[o.carrera_id] === true,
    );
    if (knownPracticos) {
      setTienePracticos(true);
      return;
    }
    const hasInitialUntracked =
      initialPracticosRef.current &&
      active.some(
        (o) =>
          initialCarrerasRef.current.has(o.carrera_id) &&
          o.componentes_practicos === undefined &&
          practicosByCarreraRef.current[o.carrera_id] === undefined,
      );
    setTienePracticos(hasInitialUntracked);
  }, []);

  const componentesPracticosActivos = useMemo(() => {
    const seen = new Set<string>();
    const list: ComponentePracticoCatalogo[] = [];
    let anyObjectiveHasExplicitList = false;
    for (const obj of objetivos) {
      if (obj.estado !== 'activo') continue;
      if (obj.componentes_practicos !== undefined) {
        anyObjectiveHasExplicitList = true;
      }
      for (const cp of obj.componentes_practicos ?? []) {
        if (!seen.has(cp.id)) {
          seen.add(cp.id);
          list.push(cp);
        }
      }
    }
    if (list.length > 0) return list;
    if (tienePracticos && !anyObjectiveHasExplicitList) {
      return initialComponentesPracticos;
    }
    return [];
  }, [objetivos, tienePracticos, initialComponentesPracticos]);

  async function addSelectedCarreraAsObjetivo(): Promise<boolean> {
    if (!selectedCarreraId) return false;
    if (objetivos.some((o) => o.carrera_id === selectedCarreraId)) {
      setError('Esa Carrera ya está agregada en tus Objetivos de admisión.');
      return false;
    }

    const inst = instituciones.find((i) => i.id === selectedInstId);
    const area = areas.find((a) => a.id === selectedAreaId);
    const carrera = carreras.find((c) => c.id === selectedCarreraId);
    if (!carrera) return false;

    setError(null);
    setAddingObjetivo(true);
    try {
      let fetchedPracticos: ComponentePracticoCatalogo[] | undefined;
      try {
        const detalle = await apiClient.getExamenDetalle(accessToken, carrera.id);
        fetchedPracticos = detalle.componentes_practicos;
        const hasPracticos = detalle.componentes_practicos.length > 0;
        practicosByCarreraRef.current[carrera.id] = hasPracticos;
        if (hasPracticos) {
          setTienePracticos(true);
        }
      } catch {
        // Non-blocking if detail lookup fails
      }

      setObjetivos((prev) => {
        const hasActive = prev.some((o) => o.estado === 'activo');
        const nextPrioridad: PrioridadObjetivo = hasActive ? 'secundario' : 'principal';
        return [
          ...prev,
          {
            carrera_id: carrera.id,
            carrera_nombre: carrera.nombre,
            institucion_nombre: inst?.nombre_corto ?? inst?.nombre ?? '',
            area_nombre: area?.nombre ?? '',
            prioridad: nextPrioridad,
            estado: 'activo',
            ventana_inicio: DEFAULT_VENTANA_INICIO,
            ventana_fin: DEFAULT_VENTANA_FIN,
            fecha_examen_estimada: DEFAULT_FECHA_ESTIMADA,
            componentes_practicos: fetchedPracticos,
          },
        ];
      });
      resetCascadeSelections();
      return true;
    } finally {
      setAddingObjetivo(false);
    }
  }

  async function handleAddObjetivo() {
    await addSelectedCarreraAsObjetivo();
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
    setObjetivos((prev) => {
      const next = prev.filter((o) => o.carrera_id !== carreraIdTarget);
      recalcTienePracticos(next);
      return next;
    });
  }

  function handleStepCuotaPractica(delta: -1 | 1) {
    setCuotaPracticaMin((prev) => {
      if (prev % BLOQUE_PRACTICO_MIN !== 0) {
        const snapped =
          delta > 0
            ? Math.ceil(prev / BLOQUE_PRACTICO_MIN) * BLOQUE_PRACTICO_MIN
            : Math.floor(prev / BLOQUE_PRACTICO_MIN) * BLOQUE_PRACTICO_MIN;
        return Math.min(MAX_CUOTA_PRACTICA_MIN, Math.max(0, snapped));
      }
      return Math.min(MAX_CUOTA_PRACTICA_MIN, Math.max(0, prev + delta * BLOQUE_PRACTICO_MIN));
    });
  }

  function handleStepRanura(dia: number, tipo: 'corta' | 'larga', delta: -1 | 1) {
    const max = tipo === 'corta' ? MAX_BLOQUES_CORTOS : MAX_BLOQUES_LARGOS;
    setDisponibilidad((prev) =>
      prev.map((r) => {
        if (r.dia_semana !== dia || r.tipo_ranura !== tipo) return r;
        const next = Math.min(max, Math.max(0, r.cantidad_ranuras + delta));
        return { ...r, cantidad_ranuras: next };
      }),
    );
  }

  const activePresetId = useMemo(() => {
    for (const preset of PRESETS_SEMANA) {
      let matches = true;
      for (let dia = 0; dia < 7; dia += 1) {
        const isWeekend = dia >= 5;
        const corta = disponibilidad.find((r) => r.dia_semana === dia && r.tipo_ranura === 'corta');
        const larga = disponibilidad.find((r) => r.dia_semana === dia && r.tipo_ranura === 'larga');
        const expectedCorta = isWeekend ? preset.cortasSabDom : preset.cortasLunVie;
        const expectedLarga = isWeekend ? preset.largasSabDom : preset.largasLunVie;
        if (
          (corta?.cantidad_ranuras ?? 0) !== expectedCorta ||
          (larga?.cantidad_ranuras ?? 0) !== expectedLarga
        ) {
          matches = false;
          break;
        }
      }
      if (matches) return preset.id;
    }
    return null;
  }, [disponibilidad]);

  const weeklySummary = useMemo(() => {
    let totalCortas = 0;
    let totalLargas = 0;
    let totalMinutos = 0;
    for (const r of disponibilidad) {
      if (r.tipo_ranura === 'corta') {
        totalCortas += r.cantidad_ranuras;
      } else {
        totalLargas += r.cantidad_ranuras;
      }
      totalMinutos += r.cantidad_ranuras * r.duracion_minutos;
    }
    return {
      totalCortas,
      totalLargas,
      totalBloques: totalCortas + totalLargas,
      totalMinutos,
      horasLabel: formatHorasSemanales(totalMinutos),
    };
  }, [disponibilidad]);

  async function handleNextFromStep1() {
    if (objetivos.length === 0 && selectedCarreraId) {
      const added = await addSelectedCarreraAsObjetivo();
      if (added) commitStep(2);
      return;
    }
    if (activeObjetivosCount === 0) {
      setError('Agrega al menos un Objetivo de admisión activo para continuar.');
      return;
    }
    goToStep(2);
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setSavedNotice(null);

    if (activeObjetivosCount === 0) {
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
                    <option value="">Elige institución</option>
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
                    disabled={!selectedInstId || loadingAreas}
                    onChange={(e) => setSelectedAreaId(e.target.value)}
                  >
                    <option value="">Elige área</option>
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
                    disabled={!selectedAreaId || loadingCarreras}
                    onChange={(e) => setSelectedCarreraId(e.target.value)}
                  >
                    <option value="">Elige carrera</option>
                    {carreras.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.nombre}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="detail-topbar">
                <span className="caption">
                  El primer objetivo se marca como Principal y los siguientes como Secundario (editables).
                </span>

                <button
                  type="button"
                  className="btn"
                  disabled={!selectedCarreraId || addingObjetivo}
                  onClick={() => void handleAddObjetivo()}
                >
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
                          <span className="visually-hidden">
                            {' '}
                            {obj.carrera_nombre ?? obj.carrera_id}
                          </span>
                        </button>
                      </div>

                      <div className="selector-grid">
                        <div className="form-field">
                          <label htmlFor={`prio-${obj.carrera_id}`}>
                            Prioridad
                            <span className="visually-hidden">
                              {' '}
                              para {obj.carrera_nombre ?? obj.carrera_id}
                            </span>
                          </label>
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
                          <label htmlFor={`fecha-${obj.carrera_id}`}>
                            Fecha estimada
                            <span className="visually-hidden">
                              {' '}
                              para {obj.carrera_nombre ?? obj.carrera_id}
                            </span>
                          </label>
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
                <button
                  type="button"
                  className="btn primary"
                  disabled={addingObjetivo}
                  onClick={() => void handleNextFromStep1()}
                >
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
                Elige un ritmo sugerido o ajusta con los botones diarios tus huecos cortos (25 min) y bloques largos (60 min).
              </p>

              <div className="preset-row" role="group" aria-label="Ritmo semanal sugerido">
                {PRESETS_SEMANA.map((preset) => (
                  <button
                    key={preset.id}
                    type="button"
                    className="btn preset-btn"
                    aria-pressed={activePresetId === preset.id}
                    onClick={() =>
                      setDisponibilidad((prev) => applyPresetDisponibilidad(prev, preset))
                    }
                  >
                    {preset.label}
                  </button>
                ))}
              </div>

              <div className="availability-summary">
                <span className="tabular-num">
                  <strong>Resumen semanal:</strong> {weeklySummary.totalBloques}{' '}
                  {weeklySummary.totalBloques === 1 ? 'bloque' : 'bloques'} ·{' '}
                  {weeklySummary.horasLabel}
                </span>
                <span className="caption tabular-num">
                  {weeklySummary.totalCortas} de 25 min · {weeklySummary.totalLargas} de 60 min ·{' '}
                  {weeklySummary.totalMinutos} min/sem
                </span>
              </div>

              <div className="availability-list">
                {DIAS_SEMANA.map((diaNombre, idx) => {
                  const cortasVal =
                    disponibilidad.find((r) => r.dia_semana === idx && r.tipo_ranura === 'corta')
                      ?.cantidad_ranuras ?? 0;
                  const largasVal =
                    disponibilidad.find((r) => r.dia_semana === idx && r.tipo_ranura === 'larga')
                      ?.cantidad_ranuras ?? 0;
                  return (
                    <div key={diaNombre} className="availability-day">
                      <strong>{diaNombre}</strong>
                      <div className="stepper-grid">
                        <TouchStepper
                          label="Huecos cortos (25 min)"
                          value={cortasVal}
                          min={0}
                          max={MAX_BLOQUES_CORTOS}
                          decrementLabel={`Quitar bloque de 25 min en ${diaNombre}`}
                          incrementLabel={`Agregar bloque de 25 min en ${diaNombre}`}
                          onDecrement={() => handleStepRanura(idx, 'corta', -1)}
                          onIncrement={() => handleStepRanura(idx, 'corta', 1)}
                        />
                        <TouchStepper
                          label="Bloques largos (60 min)"
                          value={largasVal}
                          min={0}
                          max={MAX_BLOQUES_LARGOS}
                          decrementLabel={`Quitar bloque de 60 min en ${diaNombre}`}
                          incrementLabel={`Agregar bloque de 60 min en ${diaNombre}`}
                          onDecrement={() => handleStepRanura(idx, 'larga', -1)}
                          onIncrement={() => handleStepRanura(idx, 'larga', 1)}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>

              {tienePracticos && (() => {
                const esMultiplo40 = cuotaPracticaMin % BLOQUE_PRACTICO_MIN === 0;
                const bloquesExactos = cuotaPracticaMin / BLOQUE_PRACTICO_MIN;
                const practicoDisplay = esMultiplo40
                  ? `${bloquesExactos} ${bloquesExactos === 1 ? 'bloque' : 'bloques'} · ${cuotaPracticaMin} min/sem`
                  : `${cuotaPracticaMin} min/sem (valor previo)`;
                const practicoNote = esMultiplo40
                  ? 'Tiempo protegido en bloques de 40 min/semana.'
                  : 'Se conserva exacto si no lo ajustas; al ajustar con − o + se alinea a bloques de 40 min/semana.';
                return (
                  <div className="practical-quota-card">
                    <TouchStepper
                      label="Cuota semanal prioritaria para Componentes prácticos (bloques de 40 min/semana)"
                      value={cuotaPracticaMin}
                      min={0}
                      max={MAX_CUOTA_PRACTICA_MIN}
                      displayValue={practicoDisplay}
                      decrementLabel="Quitar bloque práctico de 40 min/semana"
                      incrementLabel="Agregar bloque práctico de 40 min/semana"
                      onDecrement={() => handleStepCuotaPractica(-1)}
                      onIncrement={() => handleStepCuotaPractica(1)}
                      note={practicoNote}
                    />
                    {componentesPracticosActivos.length > 0 && (
                      <div className="practical-quota-summary">
                        <p className="caption">
                          Este tiempo protegido cubre los siguientes Componentes prácticos:
                        </p>
                        <ul className="practical-quota-list">
                          {componentesPracticosActivos.map((cp) => (
                            <li key={cp.id} className="practical-quota-item">
                              <strong>{cp.nombre}</strong>
                              {cp.descripcion.trim() && (
                                <p className="small muted">{cp.descripcion}</p>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                );
              })()}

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
          contexto={contextoEntrevistaCierre(contextoAbierto)}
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
