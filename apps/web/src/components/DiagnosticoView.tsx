import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { ApiClient } from '../types/auth';
import {
  CompletarDiagnosticoResponse,
  DecisionPuntoControl,
  DiagnosticoRespuestaInput,
  DiagnosticoResumenResponse,
  IniciarDiagnosticoResponse,
} from '../types/diagnostico';
import { MaiaHilo } from './MaiaHilo';
import { MathContent, SafeCuratedImage, SafeSvgStimulus } from './MathContent';

interface DiagnosticoViewProps {
  accessToken: string;
  apiClient: ApiClient;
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

export function DiagnosticoView({ accessToken, apiClient }: DiagnosticoViewProps) {
  const [resumen, setResumen] = useState<DiagnosticoResumenResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [activeBlock, setActiveBlock] = useState<IniciarDiagnosticoResponse | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selectedChoice, setSelectedChoice] = useState<string>('');
  const [respuestas, setRespuestas] = useState<DiagnosticoRespuestaInput[]>([]);
  const [completedSummary, setCompletedSummary] = useState<CompletarDiagnosticoResponse | null>(
    null,
  );

  const questionStartRef = useRef<number>(Date.now());
  const radioGroupName = useId();
  const legendId = useId();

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

  async function handleStartMateria(materiaId: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    setCompletedSummary(null);
    try {
      const block = await apiClient.iniciarDiagnosticoMateria(accessToken, materiaId);
      setActiveBlock(block);
      setCurrentIdx(0);
      setSelectedChoice('');
      setRespuestas([]);
      questionStartRef.current = Date.now();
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
      setRespuestas(nextRespuestas);
      setCurrentIdx(currentIdx + 1);
      setSelectedChoice('');
      questionStartRef.current = Date.now();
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
      setActiveBlock(null);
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

  if (loading && !activeBlock) {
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
      <div className="detail-grid">
        <div className="detail-topbar">
          <span className="caption">
            {activeBlock.materia_nombre} · Reactivo{' '}
            <span className="tabular-num">
              {currentIdx + 1} de {activeBlock.reactivos.length}
            </span>
          </span>
          <span className="state-badge planned">Diagnóstico sin cronómetro</span>
        </div>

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

          <fieldset className="reactivo-options" aria-labelledby={legendId}>
            <legend className="visually-hidden">Opciones de respuesta</legend>
            {reactivo.opciones.map((op) => (
              <label key={op.clave} className="reactivo-choice">
                <input
                  type="radio"
                  name={radioGroupName}
                  value={op.clave}
                  aria-label={`Opción ${op.clave}`}
                  checked={selectedChoice === op.clave}
                  onChange={() => setSelectedChoice(op.clave)}
                />
                <span className="reactivo-letter">{op.clave}</span>
                <span>
                  <MathContent text={op.texto_md} />
                </span>
              </label>
            ))}
          </fieldset>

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
                          disabled={busy || mat.reactivos_disponibles === 0}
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
                        contexto={{
                          tipo: 'punto_control',
                          titulo: `${rep.institucion_nombre} · ${rep.carrera_nombre}`,
                          referencia_id: rep.punto_control?.id ?? rep.objetivo_id,
                          detalle: [
                            `Reporte honesto: ${rep.resumen_honesto}`,
                            rep.dominio_promedio !== null
                              ? `Dominio promedio: ${Math.round(rep.dominio_promedio * 100)}%`
                              : 'Dominio promedio: sin datos suficientes',
                            `Brecha crítica: ${rep.brecha_critica ? 'sí' : 'no'}`,
                            `Semanas restantes al examen: ${rep.semanas_restantes}`,
                            rep.punto_control
                              ? `Punto de control: ${rep.punto_control.estado}, programado ${rep.punto_control.fecha_programada}`
                              : '',
                            ...resumen.materias.map(
                              (m) =>
                                `${m.materia_nombre}: ${
                                  m.dominio_promedio !== null && m.dominio_promedio !== undefined
                                    ? `${Math.round(m.dominio_promedio * 100)}%`
                                    : 'sin datos'
                                }`,
                            ),
                          ]
                            .filter(Boolean)
                            .join('\n'),
                        }}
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
