import React, { useCallback, useEffect, useId, useMemo, useState } from 'react';
import { ApiClient, ApiError } from '../types/auth';
import { MateriaTaxonomiaCatalogo } from '../types/catalogo';
import { ObjetivoAdmisionItem } from '../types/entrevista';
import {
  AplicarAntiDeudaResponse,
  BloqueEstudio,
  EstadoBloqueEstudio,
  HorizonteTipo,
  PlanCalendarioResponse,
  TipoBloqueEstudio,
} from '../types/plan';
import { GuiaPracticaDetail, hasGuiaPracticaContent } from './GuiaPracticaDetail';
import { PatronesAjustesPanel } from './PatronesAjustesPanel';

interface PlanEstudioViewProps {
  accessToken: string;
  apiClient: ApiClient;
  onOpenEntrevista?: () => void;
  onStartPractica?: (launch: { temaId: string; bloqueId?: string | null }) => void;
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

const DIAS_CORTOS = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'];

const HORIZONTE_LABELS: Record<HorizonteTipo, string> = {
  largo: 'Horizonte largo (>6 meses)',
  estandar: 'Horizonte estándar',
  corto: 'Horizonte corto (<8 semanas)',
};

const TIPO_BLOQUE_LABELS: Record<TipoBloqueEstudio, string> = {
  componente_practico: 'Componente práctico',
  practica_tema: 'Práctica de Tema',
  repaso_errores: 'Repaso de errores',
  tema_nuevo: 'Tema nuevo',
  simulacro: 'Simulacro',
};

const ESTADO_BLOQUE_MAP: Record<
  EstadoBloqueEstudio,
  { label: string; className: 'planned' | 'done' | 'omitted' }
> = {
  planeado: { label: 'Planeado', className: 'planned' },
  completado: { label: 'Completado', className: 'done' },
  omitido: { label: 'Omitido', className: 'omitted' },
};

function addDaysIso(isoDate: string, days: number): string {
  const [y, m, d] = isoDate.split('-').map(Number);
  const dt = new Date(Date.UTC(y, (m || 1) - 1, (d || 1) + days));
  return dt.toISOString().slice(0, 10);
}

interface BlockCardProps {
  bloque: BloqueEstudio;
  semanaInicio: string;
  movingId: string | null;
  busy: boolean;
  onToggleMove: (id: string) => void;
  onMoveToDay: (bloqueId: string, diaSemana: number, fechaDestino: string) => void;
  onComplete: (bloque: BloqueEstudio) => void;
  onStartPractica?: (launch: { temaId: string; bloqueId?: string | null }) => void;
}

function BlockCard({
  bloque,
  semanaInicio,
  movingId,
  busy,
  onToggleMove,
  onMoveToDay,
  onComplete,
  onStartPractica,
}: BlockCardProps) {
  const estadoInfo = ESTADO_BLOQUE_MAP[bloque.estado];
  const isMoving = movingId === bloque.id;
  const [guideOpen, setGuideOpen] = useState(false);
  const guidePanelId = useId();
  const hasGuia = hasGuiaPracticaContent(bloque.guia_practica);
  const cpDescripcion = bloque.componente_practico_descripcion?.trim() || null;

  const inner = (
    <div className="cal-block-row">
      <div className="cal-block-main">
        <div className="cal-block-title-line">
          <h3>{bloque.titulo}</h3>
          <span className={`state-badge ${estadoInfo.className}`}>{estadoInfo.label}</span>
          {bloque.protegido && <span className="state-badge pending">Protegido</span>}
        </div>
        <p className="cal-block-meta tabular-num">
          <span>{TIPO_BLOQUE_LABELS[bloque.tipo]} · </span>
          <span>{bloque.duracion_minutos} min</span>
          {bloque.subtitulo ? <span> · {bloque.subtitulo}</span> : null}
        </p>
        {cpDescripcion && <p className="cal-block-desc small muted">{cpDescripcion}</p>}
        {hasGuia && (
          <div className="cal-guide-trigger-row">
            <button
              type="button"
              className="btn text cal-guide-toggle"
              aria-expanded={guideOpen}
              aria-controls={guidePanelId}
              onClick={() => setGuideOpen((prev) => !prev)}
            >
              {guideOpen ? 'Ocultar guía del bloque' : 'Qué hacer en este bloque'}
            </button>
          </div>
        )}
      </div>

      {bloque.estado === 'planeado' && (
        <div className="cal-block-actions">
          {bloque.tema_id && onStartPractica && (
            <button
              type="button"
              className="btn primary"
              disabled={busy}
              onClick={() => onStartPractica({ temaId: bloque.tema_id!, bloqueId: bloque.id })}
            >
              Practicar en Foco
            </button>
          )}
          <button
            type="button"
            className="btn"
            disabled={busy}
            aria-expanded={isMoving}
            onClick={() => onToggleMove(bloque.id)}
          >
            Mover
          </button>
          <button
            type="button"
            className={`btn${bloque.tema_id && onStartPractica ? '' : ' primary'}`}
            disabled={busy}
            onClick={() => onComplete(bloque)}
          >
            Marcar completado
          </button>
        </div>
      )}

      {hasGuia && guideOpen && (
        <div id={guidePanelId} className="cal-guide-panel">
          <GuiaPracticaDetail guia={bloque.guia_practica!} />
        </div>
      )}

      {isMoving && bloque.estado === 'planeado' && (
        <div className="move-day-bar cal-move-bar" role="group" aria-label={`Mover ${bloque.titulo} a otro día`}>
          <span className="caption">Mover a:</span>
          {DIAS_CORTOS.map((label, idx) => {
            const targetDate = addDaysIso(semanaInicio, idx);
            return (
              <button
                key={label}
                type="button"
                className="btn"
                disabled={busy || idx === bloque.dia_semana}
                onClick={() => onMoveToDay(bloque.id, idx, targetDate)}
              >
                {label}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );

  if (bloque.protegido) {
    return (
      <article className="cal-block protected" aria-label={`Bloque protegido: ${bloque.titulo}`}>
        <div className="cal-protected-surface">{inner}</div>
      </article>
    );
  }

  return <article className="cal-block">{inner}</article>;
}

export function PlanEstudioView({
  accessToken,
  apiClient,
  onOpenEntrevista,
  onStartPractica,
}: PlanEstudioViewProps) {
  const [data, setData] = useState<PlanCalendarioResponse | null>(null);
  const [objetivos, setObjetivos] = useState<ObjetivoAdmisionItem[]>([]);
  const [materias, setMaterias] = useState<MateriaTaxonomiaCatalogo[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [movingId, setMovingId] = useState<string | null>(null);
  const [selectedDay, setSelectedDay] = useState<number | null>(null);
  const [antiDeudaInfo, setAntiDeudaInfo] = useState<AplicarAntiDeudaResponse | null>(null);

  const [showFreeForm, setShowFreeForm] = useState(false);
  const [freeTemaId, setFreeTemaId] = useState('');
  const [freeDuracion, setFreeDuracion] = useState(25);
  const [suggestedBlock, setSuggestedBlock] = useState<BloqueEstudio | null>(null);

  const freeTemaSelectId = useId();
  const freeDuracionId = useId();

  const allTemas = useMemo(
    () =>
      materias.flatMap((m) =>
        m.temas.map((t) => ({ id: t.id, label: `${m.nombre} · ${t.nombre}` })),
      ),
    [materias],
  );

  const loadPlan = useCallback(async () => {
    setLoading(true);
    setNotFound(false);
    setError(null);
    try {
      const [planRes, entrevistaRes, matRes] = await Promise.all([
        apiClient.getPlan(accessToken),
        apiClient.getEntrevista(accessToken).catch(() => null),
        apiClient.getMateriasTaxonomia(accessToken).catch(() => []),
      ]);
      setData(planRes);
      if (entrevistaRes) {
        setObjetivos(entrevistaRes.objetivos);
      }
      setMaterias(matRes);
      const firstTema = matRes[0]?.temas[0]?.id ?? '';
      if (firstTema) {
        setFreeTemaId((prev) => prev || firstTema);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        setNotFound(true);
      } else {
        setError(err instanceof Error ? err.message : 'No se pudo cargar tu Plan de estudio.');
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, apiClient]);

  useEffect(() => {
    void loadPlan();
  }, [loadPlan]);

  async function handleRegenerar() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const response = await apiClient.regenerarPlan(accessToken);
      setData(response);
      setNotice('Plan de estudio recalculado.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo recalcular el plan.');
    } finally {
      setBusy(false);
    }
  }

  async function handleMoveToDay(bloqueId: string, diaSemana: number, fechaDestino: string) {
    setBusy(true);
    setError(null);
    try {
      const updatedCal = await apiClient.moverBloque(accessToken, bloqueId, {
        dia_semana_destino: diaSemana,
        fecha_destino: fechaDestino,
      });
      setData((prev) => (prev ? { ...prev, calendario: updatedCal } : prev));
      setMovingId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo mover el bloque.');
    } finally {
      setBusy(false);
    }
  }

  async function handleCompleteBlock(bloque: BloqueEstudio) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiClient.completarBloque(accessToken, bloque.id, {
        duracion_real_minutos: bloque.duracion_minutos,
      });
      setData((prev) =>
        prev
          ? {
              ...prev,
              calendario: {
                ...prev.calendario,
                bloques: prev.calendario.bloques.map((b) =>
                  b.id === res.bloque.id ? res.bloque : b,
                ),
              },
            }
          : prev,
      );
      setNotice(`Sesión de estudio registrada para "${res.bloque.titulo}".`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo completar el bloque.');
    } finally {
      setBusy(false);
    }
  }

  async function handleFreeSessionSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!freeTemaId) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiClient.registrarSesionLibre(accessToken, {
        tema_id: freeTemaId,
        duracion_real_minutos: freeDuracion,
      });
      setSuggestedBlock(res.bloque_coincidente_sugerido);
      setShowFreeForm(false);
      setNotice('Sesión de estudio libre registrada.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo registrar la sesión libre.');
    } finally {
      setBusy(false);
    }
  }

  async function handleConfirmSuggestedBlock() {
    if (!suggestedBlock) return;
    await handleCompleteBlock(suggestedBlock);
    setSuggestedBlock(null);
  }

  async function handleAplicarAntiDeuda() {
    setBusy(true);
    setError(null);
    try {
      const res = await apiClient.aplicarAntiDeuda(accessToken);
      setAntiDeudaInfo(res);
      setData((prev) => (prev ? { ...prev, calendario: res.calendario } : prev));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo actualizar la semana.');
    } finally {
      setBusy(false);
    }
  }

  async function handleRecalcularTrasPausa() {
    setBusy(true);
    setError(null);
    try {
      const res = await apiClient.recalcularTrasPausa(accessToken);
      setData(res);
      setAntiDeudaInfo(null);
      setNotice('Plan recalculado desde hoy con arranque ligero.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo recalcular tras la pausa.');
    } finally {
      setBusy(false);
    }
  }

  async function handlePresentarObjetivo(objetivoId: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiClient.presentarObjetivo(accessToken, objetivoId);
      setData({ plan: res.plan, calendario: res.calendario });
      setObjetivos(res.objetivos);
      setNotice('Objetivo marcado como Presentado. Presupuesto reasignado al 100%.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo marcar el objetivo.');
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="card" role="status" aria-live="polite">
        <p className="muted">Cargando Plan de estudio y Calendario semanal…</p>
      </div>
    );
  }

  if (notFound) {
    return (
      <div className="card detail-grid">
        <h3>Plan de estudio pendiente</h3>
        <p className="small muted">
          Completa tu Entrevista inicial para generar tu Plan de estudio preliminar y tu primer
          Calendario semanal.
        </p>
        {onOpenEntrevista && (
          <div>
            <button type="button" className="btn primary" onClick={onOpenEntrevista}>
              Ir a Entrevista inicial
            </button>
          </div>
        )}
      </div>
    );
  }

  if (error) {
    return (
      <div className="notice-box" role="status">
        <p>{error}</p>
        <button type="button" className="btn" onClick={() => void loadPlan()}>
          Reintentar
        </button>
      </div>
    );
  }

  if (!data) {
    return null;
  }

  const { plan, calendario } = data;
  const bloquesPorDia = new Map<number, BloqueEstudio[]>();
  for (let d = 0; d < 7; d += 1) {
    bloquesPorDia.set(d, []);
  }
  for (const b of calendario.bloques) {
    const list = bloquesPorDia.get(b.dia_semana) ?? [];
    list.push(b);
    bloquesPorDia.set(b.dia_semana, list);
  }

  const activeObjetivos = objetivos.filter((o) => o.estado === 'activo' && o.id);

  return (
    <div className="detail-grid">
      {notice && (
        <div className="notice-box success" role="status" aria-live="polite">
          {notice}
        </div>
      )}

      {antiDeudaInfo?.pausa_larga_detectada && (
        <div className="notice-box info" role="status">
          <p>
            Detectamos {antiDeudaInfo.dias_sin_actividad} días sin actividad. Podemos recalcular tu
            plan desde hoy con 2–3 días de arranque ligero.
          </p>
          <button
            type="button"
            className="btn primary"
            disabled={busy}
            onClick={() => void handleRecalcularTrasPausa()}
          >
            Recalcular tras pausa
          </button>
        </div>
      )}

      {suggestedBlock && (
        <div className="notice-box info" role="status">
          <p>
            Tienes un bloque planeado coincidente: <strong>{suggestedBlock.titulo}</strong>.
          </p>
          <div className="block-actions">
            <button
              type="button"
              className="btn primary"
              disabled={busy}
              onClick={() => void handleConfirmSuggestedBlock()}
            >
              Marcar bloque coincidente como completado
            </button>
            <button type="button" className="btn" onClick={() => setSuggestedBlock(null)}>
              Mantener como planeado
            </button>
          </div>
        </div>
      )}

      <section className="card plan-ruta" aria-labelledby="plan-fases-heading">
        <div className="plan-ruta-head">
          <h3 id="plan-fases-heading">Ruta en {plan.fases.length} Fases</h3>
          <div className="badge-row">
            <span className="state-badge planned">
              {plan.estado === 'preliminar' ? 'Preliminar' : 'Calibrado'}
            </span>
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => void handleRegenerar()}
            >
              Recalcular plan
            </button>
          </div>
        </div>

        <div className="plan-ruta-split">
          <ol className="plan-ruta-rail">
            {plan.fases.map((fase) => (
              <li key={fase.nombre} className="plan-ruta-step">
                <div className="plan-ruta-step-top">
                  <strong>{fase.nombre}</strong>
                  <span className="caption tabular-num">
                    {fase.semanas} sem · {fase.porcentaje}%
                  </span>
                </div>
                <p className="plan-ruta-step-dates tabular-num">
                  {fase.fecha_inicio} — {fase.fecha_fin}
                </p>
                <p className="plan-ruta-step-desc">{fase.descripcion}</p>
                {fase.simulacro_pulso_cada_semanas && (
                  <p className="caption">
                    Simulacro de pulso cada {fase.simulacro_pulso_cada_semanas} semanas
                  </p>
                )}
              </li>
            ))}
          </ol>

          <aside className="plan-ruta-aside" aria-label="Resumen del plan y objetivos activos">
            <dl className="plan-ruta-dl">
              <div>
                <dt>Horizonte</dt>
                <dd>{HORIZONTE_LABELS[plan.horizonte_tipo]}</dd>
              </div>
              <div>
                <dt>Periodo</dt>
                <dd className="tabular-num">
                  {plan.fecha_inicio} — {plan.fecha_primer_examen}
                </dd>
              </div>
              <div>
                <dt>Reparto base</dt>
                <dd className="tabular-num">
                  {plan.reparto_objetivos.porcentaje_principal}% Principal
                  {plan.reparto_objetivos.porcentaje_secundario > 0
                    ? ` · ${plan.reparto_objetivos.porcentaje_secundario}% Secundario`
                    : ''}
                </dd>
              </div>
              {plan.reparto_objetivos.materias_compartidas.length > 0 && (
                <div>
                  <dt>Materias compartidas</dt>
                  <dd>{plan.reparto_objetivos.materias_compartidas.join(', ')}</dd>
                </div>
              )}
            </dl>

            {activeObjetivos.length > 0 && (
              <div className="plan-ruta-objs">
                <h4>Objetivos activos</h4>
                <ul className="plan-ruta-obj-list">
                  {activeObjetivos.map((obj) => (
                    <li key={obj.id} className="plan-ruta-obj-item">
                      <span>
                        <strong>{obj.carrera_nombre ?? obj.carrera_id}</strong>{' '}
                        <span className="caption">({obj.prioridad})</span>
                      </span>
                      <button
                        type="button"
                        className="btn"
                        disabled={busy}
                        onClick={() => obj.id && void handlePresentarObjetivo(obj.id)}
                      >
                        Marcar como Presentado
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </aside>
        </div>
      </section>

      <section className="card cal-section" aria-labelledby="calendario-heading">
        <div className="cal-head">
          <div>
            <h3 id="calendario-heading">Calendario semanal</h3>
            <p className="caption tabular-num">
              Semana del {calendario.semana_inicio} · {calendario.bloques.length} bloques ·{' '}
              {calendario.bloques.reduce((acc, b) => acc + b.duracion_minutos, 0)} min
            </p>
          </div>
          <div className="badge-row">
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => void handleAplicarAntiDeuda()}
            >
              Actualizar semana
            </button>
            <button
              type="button"
              className="btn"
              disabled={busy || allTemas.length === 0}
              aria-expanded={showFreeForm}
              onClick={() => setShowFreeForm((prev) => !prev)}
            >
              Registrar sesión libre
            </button>
          </div>
        </div>

        <div className="cal-week-strip" role="group" aria-label="Filtrar por día de la semana">
          <button
            type="button"
            className={`cal-day-pill${selectedDay === null ? ' active' : ''}`}
            aria-pressed={selectedDay === null}
            onClick={() => setSelectedDay(null)}
          >
            <span className="cal-day-pill-name">Semana</span>
            <span className="cal-day-pill-meta tabular-num">{calendario.bloques.length} blq</span>
          </button>
          {DIAS_CORTOS.map((label, idx) => {
            const bloquesDia = bloquesPorDia.get(idx) ?? [];
            const minutosDia = bloquesDia.reduce((acc, b) => acc + b.duracion_minutos, 0);
            const dateIso = addDaysIso(calendario.semana_inicio, idx);
            const dayNum = dateIso.slice(8, 10);
            const isSelected = selectedDay === idx;
            return (
              <button
                key={label}
                type="button"
                className={`cal-day-pill${isSelected ? ' active' : ''}${bloquesDia.length === 0 ? ' empty' : ''}`}
                aria-pressed={isSelected}
                disabled={bloquesDia.length === 0}
                onClick={() => setSelectedDay((prev) => (prev === idx ? null : idx))}
              >
                <span className="cal-day-pill-name tabular-num">
                  {label} {dayNum}
                </span>
                <span className="cal-day-pill-meta tabular-num">
                  {bloquesDia.length > 0 ? `${minutosDia} min` : '—'}
                </span>
              </button>
            );
          })}
        </div>

        {showFreeForm && (
          <form className="cal-free-form detail-grid" onSubmit={(e) => void handleFreeSessionSubmit(e)}>
            <h4>Registrar Sesión de estudio libre</h4>
            <div className="selector-grid">
              <div className="form-field">
                <label htmlFor={freeTemaSelectId}>Tema</label>
                <select
                  id={freeTemaSelectId}
                  value={freeTemaId}
                  onChange={(e) => setFreeTemaId(e.target.value)}
                >
                  {allTemas.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-field">
                <label htmlFor={freeDuracionId}>Duración (min)</label>
                <input
                  id={freeDuracionId}
                  type="number"
                  min={5}
                  max={240}
                  value={freeDuracion}
                  onChange={(e) => setFreeDuracion(Number(e.target.value))}
                />
              </div>
            </div>
            <div className="block-actions">
              <button type="submit" className="btn primary" disabled={busy}>
                Guardar sesión libre
              </button>
            </div>
          </form>
        )}

        {calendario.resumen_ajuste && (
          <div className="notice-box info">{calendario.resumen_ajuste}</div>
        )}

        <div className="cal-ledger">
          {DIAS_SEMANA.map((diaNombre, idx) => {
            if (selectedDay !== null && selectedDay !== idx) {
              return null;
            }
            const bloques = (bloquesPorDia.get(idx) ?? []).sort((a, b) => a.orden - b.orden);
            if (bloques.length === 0) {
              return null;
            }
            const totalMin = bloques.reduce((acc, b) => acc + b.duracion_minutos, 0);
            return (
              <div key={diaNombre} className="cal-day-row">
                <div className="cal-day-label">
                  <h4 className="day-heading">{diaNombre}</h4>
                  <span className="caption tabular-num">{bloques[0].fecha}</span>
                  <span className="caption tabular-num">
                    {bloques.length} {bloques.length === 1 ? 'bloque' : 'bloques'} · {totalMin} min
                  </span>
                </div>
                <div className="cal-day-blocks">
                  {bloques.map((b) => (
                    <BlockCard
                      key={b.id}
                      bloque={b}
                      semanaInicio={calendario.semana_inicio}
                      movingId={movingId}
                      busy={busy}
                      onToggleMove={(id) => setMovingId((prev) => (prev === id ? null : id))}
                      onMoveToDay={(id, dia, fecha) => void handleMoveToDay(id, dia, fecha)}
                      onComplete={(bloque) => void handleCompleteBlock(bloque)}
                      onStartPractica={onStartPractica}
                    />
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <PatronesAjustesPanel
        mode="reajustes"
        accessToken={accessToken}
        apiClient={apiClient}
        onPlanUpdated={() => void loadPlan()}
      />
    </div>
  );
}
