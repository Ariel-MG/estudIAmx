import { ChangeEvent, DragEvent, useCallback, useEffect, useId, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../types/auth';
import { MaiaStreamFn } from '../types/maia';
import { EstadoMaterial, MaterialPersonal } from '../types/material';
import { Icon } from './Icon';
import { MaiaHilo } from './MaiaHilo';

/**
 * Material personal: PDFs privados del Aspirante. Subida directa al backend, estado de la
 * ingesta asíncrona (Procesando / Listo / Error), borrado total con confirmación en línea
 * y consulta con MaIA dentro de la ficha de cada PDF (DESIGN.md §6.1.4).
 */

interface MaterialPersonalViewProps {
  accessToken: string;
  apiClient: ApiClient;
  /** Intervalo de actualización mientras algún PDF se procesa. */
  pollMs?: number;
}

const ESTADO: Record<EstadoMaterial, { etiqueta: string; clase: string }> = {
  procesando: { etiqueta: 'Procesando', clase: 'planned' },
  listo: { etiqueta: 'Listo', clase: 'done' },
  error: { etiqueta: 'Error', clase: 'pending' },
};

const formatoMb = new Intl.NumberFormat('es-MX', { maximumFractionDigits: 1 });
const formatoFecha = new Intl.DateTimeFormat('es-MX', { day: 'numeric', month: 'short' });

function tamano(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${formatoMb.format(bytes / (1024 * 1024))} MB`;
}

function esPdf(archivo: File): boolean {
  return archivo.type === 'application/pdf' || archivo.name.toLowerCase().endsWith('.pdf');
}

function mensajeDe(error: unknown, respaldo: string): string {
  return error instanceof ApiError && error.detail ? error.detail : respaldo;
}

export function MaterialPersonalView({
  accessToken,
  apiClient,
  pollMs = 3000,
}: MaterialPersonalViewProps) {
  const inputId = useId();
  const ayudaId = `${inputId}-ayuda`;
  const [materiales, setMateriales] = useState<MaterialPersonal[] | null>(null);
  const [limites, setLimites] = useState({ max_materiales: 20, max_mb: 20 });
  const [errorCarga, setErrorCarga] = useState<string | null>(null);
  const [avisos, setAvisos] = useState<string[]>([]);
  const [anuncio, setAnuncio] = useState('');
  const [subiendo, setSubiendo] = useState(0);
  const [arrastrando, setArrastrando] = useState(false);
  const [confirmando, setConfirmando] = useState<string | null>(null);
  const [borrando, setBorrando] = useState<string | null>(null);
  const previosRef = useRef<Map<string, EstadoMaterial>>(new Map());
  const borrarRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  const { listarMaterial, subirMaterial, eliminarMaterial, streamMaiaMaterial } = apiClient;
  const disponible = Boolean(listarMaterial && subirMaterial && eliminarMaterial);

  const cargar = useCallback(async () => {
    if (!listarMaterial) return;
    try {
      const respuesta = await listarMaterial(accessToken);
      setErrorCarga(null);
      setLimites({ max_materiales: respuesta.max_materiales, max_mb: respuesta.max_mb });
      // Anuncia (sin saturar aria-live) solo las transiciones que terminan una ingesta.
      const previos = previosRef.current;
      const terminados = respuesta.materiales.filter(
        (m) => previos.get(m.id) === 'procesando' && m.estado !== 'procesando',
      );
      if (terminados.length > 0) {
        setAnuncio(
          terminados
            .map((m) =>
              m.estado === 'listo'
                ? `${m.nombre_archivo} está listo para consultar con MaIA.`
                : `${m.nombre_archivo} no se pudo procesar.`,
            )
            .join(' '),
        );
      }
      previosRef.current = new Map(respuesta.materiales.map((m) => [m.id, m.estado]));
      setMateriales(respuesta.materiales);
    } catch (error) {
      setErrorCarga(mensajeDe(error, 'No pudimos cargar tu Material personal.'));
    }
  }, [accessToken, listarMaterial]);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  const hayProcesando = materiales?.some((m) => m.estado === 'procesando') ?? false;
  useEffect(() => {
    if (!hayProcesando) return;
    const id = window.setTimeout(() => void cargar(), pollMs);
    return () => window.clearTimeout(id);
  }, [hayProcesando, materiales, cargar, pollMs]);

  async function subir(archivos: File[]) {
    if (!subirMaterial || archivos.length === 0) return;
    const nuevosAvisos: string[] = [];
    const pdfs = archivos.filter((archivo) => {
      if (esPdf(archivo)) return true;
      nuevosAvisos.push(`${archivo.name} no es un PDF. Solo se aceptan archivos PDF.`);
      return false;
    });
    setAvisos(nuevosAvisos);
    if (pdfs.length === 0) return;

    setSubiendo(pdfs.length);
    setAnuncio(pdfs.length === 1 ? `Subiendo ${pdfs[0].name}…` : `Subiendo ${pdfs.length} PDFs…`);
    const resultados = await Promise.allSettled(
      pdfs.map((archivo) => subirMaterial(accessToken, archivo)),
    );
    const creados: MaterialPersonal[] = [];
    resultados.forEach((resultado, i) => {
      if (resultado.status === 'fulfilled') creados.push(resultado.value);
      else
        nuevosAvisos.push(
          `${pdfs[i].name}: ${mensajeDe(resultado.reason, 'No pudimos subirlo. Intenta de nuevo.')}`,
        );
    });
    for (const m of creados) previosRef.current.set(m.id, m.estado);
    setMateriales((prev) => [...creados.reverse(), ...(prev ?? [])]);
    setAvisos([...nuevosAvisos]);
    setSubiendo(0);
    setAnuncio(
      creados.length > 0
        ? `${creados.length === 1 ? creados[0].nombre_archivo : `${creados.length} PDFs`} en proceso. Puedes seguir estudiando mientras tanto.`
        : '',
    );
  }

  function onSeleccion(event: ChangeEvent<HTMLInputElement>) {
    const archivos = Array.from(event.target.files ?? []);
    event.target.value = '';
    void subir(archivos);
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setArrastrando(false);
    void subir(Array.from(event.dataTransfer.files));
  }

  async function borrar(material: MaterialPersonal) {
    if (!eliminarMaterial) return;
    setBorrando(material.id);
    try {
      await eliminarMaterial(accessToken, material.id);
      previosRef.current.delete(material.id);
      setMateriales((prev) => (prev ?? []).filter((m) => m.id !== material.id));
      setConfirmando(null);
      setAvisos([]);
      setAnuncio(`Se borró ${material.nombre_archivo} junto con su índice.`);
    } catch (error) {
      setConfirmando(null);
      setAvisos([
        mensajeDe(error, `No pudimos borrar ${material.nombre_archivo}. Intenta de nuevo.`),
      ]);
      requestAnimationFrame(() => borrarRefs.current[material.id]?.focus());
    } finally {
      setBorrando(null);
    }
  }

  function cancelarBorrado(materialId: string) {
    setConfirmando(null);
    requestAnimationFrame(() => borrarRefs.current[materialId]?.focus());
  }

  if (!disponible) {
    return (
      <p className="notice-box">El Material personal no está disponible en esta versión.</p>
    );
  }

  const total = materiales?.length ?? 0;
  const cupoLleno = total >= limites.max_materiales;

  return (
    <section className="material" aria-label="Tus PDFs privados">
      <div
        className={`material-subida${arrastrando ? ' is-arrastrando' : ''}`}
        onDragOver={(event) => {
          event.preventDefault();
          if (!cupoLleno) setArrastrando(true);
        }}
        onDragLeave={() => setArrastrando(false)}
        onDrop={onDrop}
      >
        <span className="material-subida__icono" aria-hidden="true">
          <Icon name="file" />
        </span>
        <div className="material-subida__texto">
          <p>
            Sube guías adquiridas o apuntes en PDF para consultarlos con MaIA. Solo tú puedes
            verlos: no se comparten con otros Aspirantes ni se mezclan con el banco de Reactivos
            ni con los Simulacros.
          </p>
          <p id={ayudaId} className="caption">
            PDF con texto seleccionable, hasta {limites.max_mb} MB cada uno ·{' '}
            <span className="tabular-num">
              {total} de {limites.max_materiales}
            </span>{' '}
            PDFs
            {cupoLleno ? ' · Borra alguno para subir otro.' : ' · También puedes soltarlos aquí.'}
          </p>
        </div>
        <input
          id={inputId}
          type="file"
          className="material-subida__input"
          accept="application/pdf,.pdf"
          multiple
          disabled={cupoLleno || subiendo > 0}
          aria-describedby={ayudaId}
          onChange={onSeleccion}
        />
        <label
          htmlFor={inputId}
          className={`btn primary material-subida__boton${cupoLleno || subiendo > 0 ? ' is-disabled' : ''}`}
        >
          {subiendo > 0 ? 'Subiendo…' : 'Subir PDF'}
        </label>
      </div>

      <p className="visually-hidden" role="status" aria-live="polite">
        {anuncio}
      </p>

      {avisos.length > 0 && (
        <div className="notice-box material-avisos" role="alert">
          {avisos.map((aviso) => (
            <p key={aviso}>{aviso}</p>
          ))}
        </div>
      )}

      {errorCarga && (
        <div className="notice-box material-avisos">
          <p>{errorCarga}</p>
          <button type="button" className="btn text" onClick={() => void cargar()}>
            Reintentar
          </button>
        </div>
      )}

      {materiales === null ? (
        !errorCarga && <p className="muted">Cargando tu Material personal…</p>
      ) : materiales.length === 0 ? (
        <div className="material-vacio">
          <h3>Aún no subes ningún PDF</h3>
          <p className="muted">
            Cuando subas uno, lo procesamos en segundo plano y aquí verás cuándo está listo para
            preguntarle a MaIA con referencia de página.
          </p>
        </div>
      ) : (
        <ul className="material-lista">
          {materiales.map((m) => {
            const estado = ESTADO[m.estado];
            const tituloId = `${inputId}-${m.id}`;
            const stream: MaiaStreamFn | undefined = streamMaiaMaterial
              ? (token, solicitud, opciones) =>
                  streamMaiaMaterial(
                    token,
                    m.id,
                    { ...(solicitud.hilo_id ? { hilo_id: solicitud.hilo_id } : {}), pregunta: solicitud.pregunta },
                    opciones,
                  )
              : undefined;
            return (
              <li key={m.id} className="material-fila" aria-labelledby={tituloId}>
                <div className="material-fila__cabecera">
                  <span className="material-fila__icono" aria-hidden="true">
                    <Icon name="file" />
                  </span>
                  <div className="material-fila__datos">
                    <h3 id={tituloId} className="material-fila__nombre">
                      {m.nombre_archivo}
                    </h3>
                    <p className="caption tabular-num">
                      {[
                        m.paginas != null
                          ? `${m.paginas} ${m.paginas === 1 ? 'página' : 'páginas'}`
                          : null,
                        tamano(m.tamano_bytes),
                        `subido el ${formatoFecha.format(new Date(m.creado_at))}`,
                      ]
                        .filter(Boolean)
                        .join(' · ')}
                    </p>
                  </div>
                  <span className={`state-badge ${estado.clase}`}>{estado.etiqueta}</span>
                </div>

                {m.estado === 'procesando' && (
                  <p className="material-fila__nota muted">
                    Lo estamos indexando en segundo plano; puedes seguir estudiando.
                  </p>
                )}
                {m.estado === 'error' && m.error && (
                  <p className="material-fila__nota material-fila__nota--error">{m.error}</p>
                )}

                {confirmando === m.id ? (
                  <div className="material-confirmar">
                    <p>
                      ¿Borrar <strong>{m.nombre_archivo}</strong>? Se borran el archivo y todo su
                      índice; MaIA ya no podrá consultarlo. No se puede deshacer.
                    </p>
                    <div className="material-confirmar__acciones">
                      <button
                        type="button"
                        className="btn"
                        autoFocus
                        onClick={() => cancelarBorrado(m.id)}
                      >
                        Conservar
                      </button>
                      <button
                        type="button"
                        className="btn material-confirmar__borrar"
                        disabled={borrando === m.id}
                        onClick={() => void borrar(m)}
                      >
                        {borrando === m.id ? 'Borrando…' : 'Borrar definitivamente'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="material-fila__acciones">
                    {m.estado === 'listo' && (
                      <MaiaHilo
                        accessToken={accessToken}
                        stream={stream}
                        contexto={{
                          tipo: 'material_personal',
                          titulo: m.nombre_archivo,
                          referencia_id: m.id,
                        }}
                      />
                    )}
                    <button
                      ref={(el) => {
                        borrarRefs.current[m.id] = el;
                      }}
                      type="button"
                      className="btn text material-fila__borrar"
                      aria-label={`Borrar ${m.nombre_archivo}`}
                      onClick={() => setConfirmando(m.id)}
                    >
                      Borrar
                    </button>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
