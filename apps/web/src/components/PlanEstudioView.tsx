import { useCallback, useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../types/auth';
import {
  BloqueEstudio,
  EstadoBloqueEstudio,
  HorizonteTipo,
  PlanCalendarioResponse,
  TipoBloqueEstudio,
} from '../types/plan';

interface PlanEstudioViewProps {
  accessToken: string;
  apiClient: ApiClient;
  onOpenEntrevista?: () => void;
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

function BlockCard({ bloque }: { bloque: BloqueEstudio }) {
  const estadoInfo = ESTADO_BLOQUE_MAP[bloque.estado];
  const inner = (
    <>
      <div className="detail-topbar">
        <div className="badge-row">
          <span className="caption">{TIPO_BLOQUE_LABELS[bloque.tipo]}</span>
          {bloque.protegido && <span className="state-badge pending">Protegido</span>}
        </div>
        <div className="badge-row">
          <span className="caption tabular-num">{bloque.duracion_minutos} min</span>
          <span className={`state-badge ${estadoInfo.className}`}>{estadoInfo.label}</span>
        </div>
      </div>
      <h3>{bloque.titulo}</h3>
      {bloque.subtitulo && <p className="small muted">{bloque.subtitulo}</p>}
    </>
  );

  if (bloque.protegido) {
    return (
      <article className="block-card protected" aria-label={`Bloque protegido: ${bloque.titulo}`}>
        <div className="protected-surface">{inner}</div>
      </article>
    );
  }

  return <article className="block-card">{inner}</article>;
}

export function PlanEstudioView({
  accessToken,
  apiClient,
  onOpenEntrevista,
}: PlanEstudioViewProps) {
  const [data, setData] = useState<PlanCalendarioResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadPlan = useCallback(async () => {
    setLoading(true);
    setNotFound(false);
    setError(null);
    try {
      const response = await apiClient.getPlan(accessToken);
      setData(response);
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
    setRegenerating(true);
    setError(null);
    try {
      const response = await apiClient.regenerarPlan(accessToken);
      setData(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo recalcular el plan.');
    } finally {
      setRegenerating(false);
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

  return (
    <div className="detail-grid">
      <section className="card detail-grid" aria-labelledby="plan-fases-heading">
        <div className="detail-topbar">
          <div>
            <h3 id="plan-fases-heading">Ruta en {plan.fases.length} Fases</h3>
            <p className="small muted">
              {HORIZONTE_LABELS[plan.horizonte_tipo]} · Del {plan.fecha_inicio} al{' '}
              {plan.fecha_primer_examen}
            </p>
          </div>
          <div className="badge-row">
            <span className="state-badge planned">
              {plan.estado === 'preliminar' ? 'Preliminar' : 'Calibrado'}
            </span>
            <button
              type="button"
              className="btn"
              disabled={regenerating}
              onClick={() => void handleRegenerar()}
            >
              {regenerating ? 'Recalculando…' : 'Recalcular plan'}
            </button>
          </div>
        </div>

        <div className="notice-box info">
          <span className="tabular-num">
            Reparto base: {plan.reparto_objetivos.porcentaje_principal}% Principal
            {plan.reparto_objetivos.porcentaje_secundario > 0
              ? ` · ${plan.reparto_objetivos.porcentaje_secundario}% Secundario`
              : ''}
          </span>
          {plan.reparto_objetivos.materias_compartidas.length > 0 && (
            <span>
              {' '}
              · Materias compartidas:{' '}
              {plan.reparto_objetivos.materias_compartidas.join(', ')}
            </span>
          )}
        </div>

        <ul className="fases-list">
          {plan.fases.map((fase) => (
            <li key={fase.nombre} className="fase-item">
              <div className="detail-topbar">
                <strong>{fase.nombre}</strong>
                <span className="caption tabular-num">
                  {fase.semanas} sem · {fase.porcentaje}%
                </span>
              </div>
              <p className="caption tabular-num">
                {fase.fecha_inicio} — {fase.fecha_fin}
              </p>
              <p className="small muted">{fase.descripcion}</p>
              {fase.simulacro_pulso_cada_semanas && (
                <p className="caption">
                  Simulacro de pulso cada {fase.simulacro_pulso_cada_semanas} semanas
                </p>
              )}
            </li>
          ))}
        </ul>
      </section>

      <section className="detail-grid" aria-labelledby="calendario-heading">
        <div className="detail-topbar">
          <div>
            <h3 id="calendario-heading">Calendario semanal</h3>
            <p className="caption tabular-num">Semana del {calendario.semana_inicio}</p>
          </div>
        </div>

        {calendario.resumen_ajuste && (
          <div className="notice-box info">{calendario.resumen_ajuste}</div>
        )}

        <div className="detail-grid">
          {DIAS_SEMANA.map((diaNombre, idx) => {
            const bloques = (bloquesPorDia.get(idx) ?? []).sort((a, b) => a.orden - b.orden);
            if (bloques.length === 0) {
              return null;
            }
            return (
              <div key={diaNombre} className="day-group">
                <h4 className="day-heading">
                  {diaNombre} <span className="caption tabular-num">({bloques[0].fecha})</span>
                </h4>
                <div className="detail-grid">
                  {bloques.map((b) => (
                    <BlockCard key={b.id} bloque={b} />
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
