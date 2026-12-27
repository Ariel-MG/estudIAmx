import { FormEvent, KeyboardEvent, useCallback, useEffect, useId, useRef, useState } from 'react';
import avatarClaro from '../assets/logos/claro/MaIA-avatar.svg';
import avatarOscuro from '../assets/logos/oscuro/MaIA-avatar.svg';
import avatar16Claro from '../assets/logos/claro/MaIA-avatar-16.svg';
import avatar16Oscuro from '../assets/logos/oscuro/MaIA-avatar-16.svg';
import { useFocusSecondaryLayer } from '../hooks/useFocusSession';
import { ContextoMaia, MaiaStreamFn, TipoContextoMaia } from '../types/maia';
import { Icon } from './Icon';
import { MathContent } from './MathContent';

/**
 * Mini-hilo contextual de MaIA (3–5 turnos) anclado a la vista que lo aloja.
 * No es chat libre ni burbuja flotante: vive en línea, plegado por defecto, y si MaIA
 * no está disponible muestra un aviso sin bloquear nada de la vista.
 */

interface MaiaHiloProps {
  contexto: ContextoMaia;
  accessToken: string;
  stream?: MaiaStreamFn;
  /** Texto del botón que abre el hilo; por defecto depende del contexto. */
  etiqueta?: string;
  /**
   * Disparador discreto (botón de texto, sin avatar) para ayudas que viven en toda vista:
   * MaIA no tiene presencia permanente (DESIGN.md §6.1); solo aparece al pedirla.
   */
  discreto?: boolean;
  /** Abre el panel de inicio (útil en vistas dedicadas como Enseñar a MaIA). */
  inicialmenteAbierto?: boolean;
  /** Oculta el botón de cerrar cuando el panel vive abierto dentro de su propia vista. */
  ocultarCerrar?: boolean;
}

interface CopiaContexto {
  disparador: string;
  titulo: string;
  sugerencia?: string;
  campo?: string;
  guia?: string;
  accionEnviar?: string;
}

const COPIA: Record<TipoContextoMaia, CopiaContexto> = {
  reactivo: { disparador: 'Preguntar a MaIA sobre este paso', titulo: 'Duda sobre este paso' },
  reactivo_acierto: {
    disparador: 'Explicar por qué a MaIA',
    titulo: 'Explica tu respuesta',
    guia: 'Explícalo con tus propias palabras: ¿por qué es correcta y con qué concepto o ejemplo la asociaste?',
    campo: 'Tu explicación y asociación',
    accionEnviar: 'Enviar explicación',
  },
  tema: { disparador: 'Preguntar a MaIA sobre este Tema', titulo: 'Duda sobre el Tema' },
  ensenar_tema: {
    disparador: 'Empezar a enseñar este Tema a MaIA',
    titulo: 'Enseñar a MaIA',
    guia: 'Explica este Tema con tus propias palabras. MaIA validará lo correcto, corregirá imprecisiones y te hará preguntas puntuales.',
    campo: 'Tu explicación del Tema',
    accionEnviar: 'Enviar explicación',
  },
  patron_fallo: {
    disparador: 'Pedir a MaIA la síntesis del patrón',
    titulo: 'Síntesis del patrón',
    sugerencia: 'Resume este patrón y dime qué hago primero.',
  },
  punto_control: {
    disparador: 'Pedir a MaIA la síntesis del Punto de control',
    titulo: 'Síntesis del Punto de control',
    sugerencia: '¿Qué dicen estos resultados y qué sigue?',
  },
  entrevista_cierre: {
    disparador: 'Revisar con MaIA lo que escribiste',
    titulo: 'Lo que MaIA entendió',
    sugerencia: '¿Qué entendiste de lo que escribí?',
  },
  ayuda_pantalla: { disparador: '¿Cómo uso esta pantalla?', titulo: 'Ayuda de esta pantalla' },
  material_personal: {
    disparador: 'Consultar este PDF con MaIA',
    titulo: 'Consulta sobre tu PDF',
    campo: 'Tu duda sobre este PDF',
  },
};

const LIMITE_POR_DEFECTO: Record<TipoContextoMaia, number> = {
  reactivo: 5,
  reactivo_acierto: 4,
  tema: 5,
  ensenar_tema: 5,
  patron_fallo: 3,
  punto_control: 3,
  entrevista_cierre: 3,
  ayuda_pantalla: 3,
  material_personal: 5,
};

type Aviso =
  | { tipo: 'no_disponible' | 'rechazado'; mensaje: string }
  | { tipo: 'interrumpido'; mensaje: string; pregunta: string };

interface Entrada {
  pregunta: string;
  respuesta: string;
  completa: boolean;
}

export function MaiaHilo({
  contexto,
  accessToken,
  stream,
  etiqueta,
  discreto = false,
  inicialmenteAbierto = false,
  ocultarCerrar = false,
}: MaiaHiloProps) {
  const baseId = useId();
  const panelId = `${baseId}-panel`;
  const tituloId = `${baseId}-titulo`;
  const campoId = `${baseId}-campo`;
  const copia = COPIA[contexto.tipo];

  const [abierto, setAbierto] = useState(inicialmenteAbierto);
  const [entradas, setEntradas] = useState<Entrada[]>([]);
  const [borrador, setBorrador] = useState('');
  const [transmitiendo, setTransmitiendo] = useState(false);
  const [limite, setLimite] = useState(LIMITE_POR_DEFECTO[contexto.tipo]);
  const [aviso, setAviso] = useState<Aviso | null>(null);
  const [anuncio, setAnuncio] = useState('');
  const abortRef = useRef<AbortController | null>(null);
  // El servidor guarda el historial y cuenta los turnos; aquí solo recordamos el hilo.
  const hiloIdRef = useRef<string | null>(null);
  const campoRef = useRef<HTMLTextAreaElement | null>(null);
  const disparadorRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => () => abortRef.current?.abort(), []);

  const cerrar = useCallback(() => {
    abortRef.current?.abort();
    hiloIdRef.current = null;
    setAbierto(false);
    setEntradas([]);
    setAviso(null);
    setBorrador('');
    setAnuncio('');
    requestAnimationFrame(() => disparadorRef.current?.focus());
  }, []);

  useFocusSecondaryLayer(abierto && !ocultarCerrar, cerrar);

  if (
    !stream ||
    ((contexto.tipo === 'reactivo' || contexto.tipo === 'reactivo_acierto') && contexto.en_simulacro)
  ) {
    return null;
  }
  const streamFn = stream;

  const completas = entradas.filter((e) => e.completa);
  const restantes = Math.max(0, limite - completas.length);
  const agotado = restantes === 0 && !transmitiendo;

  async function enviar(pregunta: string) {
    const texto = pregunta.trim();
    if (!texto || transmitiendo || restantes === 0) return;

    const controller = new AbortController();
    abortRef.current = controller;
    setAviso(null);
    setAnuncio('');
    setBorrador('');
    setTransmitiendo(true);
    setEntradas([...completas, { pregunta: texto, respuesta: '', completa: false }]);

    let respuesta = '';
    let cerrado = false;
    const actualizar = (completa: boolean) =>
      setEntradas((prev) => {
        const siguiente = prev.slice(0, -1);
        return [...siguiente, { pregunta: texto, respuesta, completa }];
      });

    try {
      for await (const evento of streamFn(
        accessToken,
        {
          contexto: { ...contexto, detalle: contexto.detalle?.slice(0, 3900) },
          ...(hiloIdRef.current ? { hilo_id: hiloIdRef.current } : {}),
          pregunta: texto,
        },
        { signal: controller.signal },
      )) {
        if (evento.tipo === 'inicio') {
          setLimite(evento.limite_turnos);
          if (evento.hilo_id) hiloIdRef.current = evento.hilo_id;
        } else if (evento.tipo === 'fragmento') {
          respuesta += evento.texto;
          actualizar(false);
        } else if (evento.tipo === 'fin') {
          cerrado = true;
          actualizar(respuesta.length > 0);
          if (respuesta) setAnuncio(`MaIA respondió: ${respuesta}`);
        } else if (evento.tipo === 'interrumpido') {
          cerrado = true;
          setAviso({ tipo: 'interrumpido', mensaje: evento.mensaje, pregunta: texto });
        } else {
          cerrado = true;
          setEntradas((prev) => prev.slice(0, -1));
          setAviso({ tipo: evento.tipo, mensaje: evento.mensaje });
          if (evento.tipo === 'rechazado') setBorrador(texto);
        }
      }
    } finally {
      setTransmitiendo(false);
      abortRef.current = null;
      if (!cerrado && controller.signal.aborted) {
        // Detenido por el Aspirante: conservamos lo recibido como respuesta parcial.
        setEntradas((prev) => {
          const ultima = prev.at(-1);
          if (!ultima || ultima.completa) return prev;
          return ultima.respuesta ? [...prev.slice(0, -1), { ...ultima, completa: true }] : prev.slice(0, -1);
        });
      }
    }
  }

  function reintentar(pregunta: string) {
    setEntradas((prev) => prev.filter((e) => e.completa));
    void enviar(pregunta);
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void enviar(borrador);
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== 'Enter' || event.shiftKey) return;
    event.preventDefault();
    // IME: Enter confirma la composición, no envía (keyCode 229 cubre el orden de Safari).
    if (event.nativeEvent.isComposing || event.keyCode === 229) return;
    event.currentTarget.form?.requestSubmit();
  }

  function abrir() {
    setAbierto(true);
    requestAnimationFrame(() => campoRef.current?.focus());
  }

  if (!abierto && discreto) {
    return (
      <button
        ref={disparadorRef}
        type="button"
        className="btn text maia-disparador maia-disparador--discreto"
        aria-expanded="false"
        aria-controls={panelId}
        onClick={abrir}
      >
        {etiqueta ?? copia.disparador}
      </button>
    );
  }

  if (!abierto) {
    return (
      <button
        ref={disparadorRef}
        type="button"
        className="btn maia-disparador"
        aria-expanded="false"
        aria-controls={panelId}
        onClick={abrir}
      >
        <img src={avatar16Claro} alt="" width={20} height={20} className="maia-avatar maia-avatar--claro" />
        <img src={avatar16Oscuro} alt="" width={20} height={20} className="maia-avatar maia-avatar--oscuro" />
        <span>{etiqueta ?? copia.disparador}</span>
      </button>
    );
  }

  return (
    <section
      id={panelId}
      className="maia-hilo"
      aria-labelledby={tituloId}
    >
      <header className="maia-hilo__cabecera">
        <img src={avatarClaro} alt="" width={32} height={32} className="maia-avatar maia-avatar--claro" />
        <img src={avatarOscuro} alt="" width={32} height={32} className="maia-avatar maia-avatar--oscuro" />
        <div className="maia-hilo__titulos">
          <h3 id={tituloId}>
            <span className="maia-hilo__nombre">MaIA</span> · {copia.titulo}
          </h3>
          <p className="maia-hilo__contexto">{contexto.titulo}</p>
        </div>
        {!ocultarCerrar && (
          <button
            type="button"
            className="btn icon text"
            aria-label="Cerrar mini-hilo de MaIA"
            aria-expanded="true"
            aria-controls={panelId}
            onClick={cerrar}
          >
            <Icon name="close" />
          </button>
        )}
      </header>

      {copia.guia && entradas.length === 0 && (
        <p className="caption maia-hilo__guia">{copia.guia}</p>
      )}

      {entradas.length > 0 && (
        <ol className="maia-hilo__entradas">
          {entradas.map((entrada, index) => {
            const enCurso = !entrada.completa && transmitiendo && index === entradas.length - 1;
            return (
              <li key={index} className="maia-hilo__entrada">
                <p className="maia-hilo__pregunta">
                  <span className="visually-hidden">Tu pregunta: </span>
                  {entrada.pregunta}
                </p>
                <div className="maia-hilo__respuesta" aria-busy={enCurso || undefined}>
                  <span className="visually-hidden">Respuesta de MaIA: </span>
                  {entrada.completa ? (
                    <MathContent text={entrada.respuesta} />
                  ) : (
                    <span className={enCurso ? 'maia-hilo__escribiendo' : undefined}>
                      {entrada.respuesta || (enCurso ? 'Pensando…' : '')}
                    </span>
                  )}
                </div>
              </li>
            );
          })}
        </ol>
      )}

      <p className="visually-hidden" role="status" aria-live="polite">
        {anuncio}
      </p>

      {aviso && (
        <div className="notice-box maia-hilo__aviso" role="status">
          <p>{aviso.mensaje}</p>
          {aviso.tipo !== 'rechazado' && (
            <button
              type="button"
              className="btn text"
              onClick={() =>
                aviso.tipo === 'interrumpido'
                  ? reintentar(aviso.pregunta)
                  : setAviso(null)
              }
            >
              {aviso.tipo === 'interrumpido' ? 'Reintentar' : 'Entendido'}
            </button>
          )}
        </div>
      )}

      {agotado ? (
        <p className="maia-hilo__limite">
          Este mini-hilo llegó a su límite de {limite} {limite === 1 ? 'pregunta' : 'preguntas'}.
          Ciérralo y abre otro desde esta vista si te queda una duda distinta.
        </p>
      ) : (
        <form className="maia-hilo__form" onSubmit={onSubmit}>
          <label htmlFor={campoId} className="maia-hilo__label">
            {copia.campo ?? 'Tu duda sobre esta vista'}
          </label>
          {copia.sugerencia && entradas.length === 0 && !transmitiendo && (
            <button
              type="button"
              className="maia-hilo__sugerencia"
              onClick={() => void enviar(copia.sugerencia!)}
            >
              {copia.sugerencia}
            </button>
          )}
          <textarea
            id={campoId}
            ref={campoRef}
            className="maia-hilo__campo"
            value={borrador}
            maxLength={600}
            rows={2}
            disabled={transmitiendo}
            onChange={(e) => setBorrador(e.target.value)}
            onKeyDown={onKeyDown}
          />
          <div className="maia-hilo__acciones">
            <span className="maia-hilo__restantes">
              {restantes === 1 ? 'Queda 1 pregunta' : `Quedan ${restantes} preguntas`} en este hilo
            </span>
            {transmitiendo ? (
              <button type="button" className="btn" onClick={() => abortRef.current?.abort()}>
                Detener
              </button>
            ) : (
              <button type="submit" className="btn primary" disabled={!borrador.trim()}>
                {copia.accionEnviar ?? 'Preguntar'}
              </button>
            )}
          </div>
        </form>
      )}
    </section>
  );
}
