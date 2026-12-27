import { useEffect, useId, useMemo, useState } from 'react';
import { contextoEnsenarTema } from '../services/maiaContextos';
import { ApiClient } from '../types/auth';
import { MateriaTaxonomiaCatalogo } from '../types/catalogo';
import { FichaTemaResponse } from '../types/practica';
import { FichaConceptoCard } from './FichaConceptoCard';
import { MaiaHilo } from './MaiaHilo';

interface EnsenarMaiaViewProps {
  accessToken: string;
  apiClient: ApiClient;
}

export function EnsenarMaiaView({ accessToken, apiClient }: EnsenarMaiaViewProps) {
  const [materias, setMaterias] = useState<MateriaTaxonomiaCatalogo[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selectedMateriaId, setSelectedMateriaId] = useState('');
  const [selectedTemaId, setSelectedTemaId] = useState('');
  const [ficha, setFicha] = useState<FichaTemaResponse | null>(null);
  const [showFicha, setShowFicha] = useState(false);
  const [resetCounter, setResetCounter] = useState(0);

  const headingId = useId();
  const materiaSelectId = useId();
  const temaSelectId = useId();

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);

    void apiClient
      .getMateriasTaxonomia(accessToken)
      .then((list) => {
        if (!active) return;
        setMaterias(list);
        const firstMateria = list.find((m) => m.temas.length > 0) ?? list[0];
        if (firstMateria) {
          setSelectedMateriaId(firstMateria.id);
          setSelectedTemaId(firstMateria.temas[0]?.id ?? '');
        }
      })
      .catch((err: unknown) => {
        if (!active) return;
        setLoadError(
          err instanceof Error
            ? err.message
            : 'No se pudo cargar el catálogo de Materias y Temas.',
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [accessToken, apiClient]);

  useEffect(() => {
    if (!selectedTemaId) {
      setFicha(null);
      setShowFicha(false);
      return;
    }

    let active = true;
    setFicha(null);
    setShowFicha(false);

    void apiClient
      .getFichaTema(accessToken, selectedTemaId)
      .then((loaded) => {
        if (active) setFicha(loaded);
      })
      .catch(() => {
        if (active) setFicha(null);
      });

    return () => {
      active = false;
    };
  }, [accessToken, apiClient, selectedTemaId]);

  const selectedMateria = useMemo(
    () => materias.find((m) => m.id === selectedMateriaId) ?? null,
    [materias, selectedMateriaId],
  );

  const temasDisponibles = selectedMateria?.temas ?? [];

  const selectedTema = useMemo(
    () => temasDisponibles.find((t) => t.id === selectedTemaId) ?? null,
    [temasDisponibles, selectedTemaId],
  );

  function handleMateriaChange(nextMateriaId: string) {
    setSelectedMateriaId(nextMateriaId);
    const nextMateria = materias.find((m) => m.id === nextMateriaId);
    setSelectedTemaId(nextMateria?.temas[0]?.id ?? '');
    setResetCounter(0);
  }

  function handleTemaChange(nextTemaId: string) {
    setSelectedTemaId(nextTemaId);
    setResetCounter(0);
  }

  const contexto = useMemo(() => {
    if (!selectedMateria || !selectedTema) return null;
    return contextoEnsenarTema({
      temaId: selectedTema.id,
      materiaNombre: selectedMateria.nombre,
      temaNombre: selectedTema.nombre,
      ficha,
    });
  }, [ficha, selectedMateria, selectedTema]);

  return (
    <div className="detail-grid">
      <section className="card detail-grid" aria-labelledby={headingId}>
        <div className="detail-topbar">
          <h3 id={headingId}>Explica un Tema con tus palabras</h3>
          <span className="state-badge done">Hasta 5 turnos</span>
        </div>

        <p className="small muted">
          Elige una Materia y un Tema. Explica la idea sin mirar tus apuntes para que MaIA valide lo
          correcto y corrija cualquier imprecisión contra la Ficha de concepto.
        </p>

        {loadError && (
          <div className="notice-box" role="status">
            {loadError}
          </div>
        )}

        <div className="form-field">
          <label htmlFor={materiaSelectId}>Materia</label>
          <select
            id={materiaSelectId}
            value={selectedMateriaId}
            onChange={(e) => handleMateriaChange(e.target.value)}
            disabled={loading || materias.length === 0}
          >
            {materias.map((m) => (
              <option key={m.id} value={m.id}>
                {m.nombre}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor={temaSelectId}>Tema</label>
          <select
            id={temaSelectId}
            value={selectedTemaId}
            onChange={(e) => handleTemaChange(e.target.value)}
            disabled={loading || temasDisponibles.length === 0}
          >
            {temasDisponibles.map((t) => (
              <option key={t.id} value={t.id}>
                {t.nombre}
              </option>
            ))}
          </select>
        </div>

        <div className="block-actions">
          {ficha && (
            <button
              type="button"
              className="btn"
              aria-expanded={showFicha}
              onClick={() => setShowFicha((prev) => !prev)}
            >
              {showFicha ? 'Ocultar Ficha' : 'Ver Ficha de concepto'}
            </button>
          )}
          {apiClient.streamMaiaHilo && selectedTemaId && (
            <button
              type="button"
              className="btn"
              onClick={() => setResetCounter((prev) => prev + 1)}
            >
              Reiniciar explicación
            </button>
          )}
        </div>
      </section>

      {showFicha && ficha && <FichaConceptoCard ficha={ficha} />}

      {!apiClient.streamMaiaHilo ? (
        <div className="notice-box" role="status">
          MaIA no está disponible en este momento. Puedes repasar la Ficha de concepto o practicar
          Reactivos desde la lista de Práctica.
        </div>
      ) : contexto ? (
        <MaiaHilo
          key={`${selectedTemaId}-${resetCounter}`}
          inicialmenteAbierto
          ocultarCerrar
          accessToken={accessToken}
          stream={apiClient.streamMaiaHilo}
          contexto={contexto}
        />
      ) : loading ? (
        <p className="caption">Cargando Materias y Temas…</p>
      ) : null}
    </div>
  );
}
