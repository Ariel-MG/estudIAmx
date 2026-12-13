import { useEffect, useRef, useState } from 'react';
import iconoClaro from '../assets/logos/claro/estudIAmx-icono.svg';
import iconoOscuro from '../assets/logos/oscuro/estudIAmx-icono.svg';
import { DESTINATIONS, DestinationId } from '../data/destinations';
import { ApiClient, AspirantePerfil, TemaPreferido } from '../types/auth';
import { FichaConceptoItem, ReactivoItem } from '../types/reactivo';
import { CatalogoExplorer } from './CatalogoExplorer';
import { DiagnosticoView } from './DiagnosticoView';
import { EntrevistaInicial } from './EntrevistaInicial';
import { FichaConceptoCard } from './FichaConceptoCard';
import { Icon, IconName } from './Icon';
import { PlanEstudioView } from './PlanEstudioView';
import { ReactivoPreview } from './ReactivoPreview';

const SAMPLE_FICHA: FichaConceptoItem = {
  id: 'ficha-muestra',
  titulo: 'Pendiente y ecuación de la recta',
  idea_central:
    'La pendiente $m$ mide el cambio vertical respecto al horizontal entre dos puntos $(x_1, y_1)$ y $(x_2, y_2)$ del plano cartesiano.',
  desarrollo_md:
    'Cuando $m > 0$ la recta crece de izquierda a derecha; si $m < 0$, decrece. Dos rectas no verticales son paralelas cuando tienen la misma pendiente ($m_1 = m_2$) y perpendiculares cuando $m_1 \\cdot m_2 = -1$.',
  formula_latex: 'm = \\frac{y_2 - y_1}{x_2 - x_1}, \\quad x_2 \\neq x_1',
  ejemplo_resuelto_md:
    'Para los puntos $(1, 2)$ y $(3, 6)$, tenemos $m = \\frac{6 - 2}{3 - 1} = 2$.',
  error_tipico:
    'Invertir el cociente como $\\frac{x_2 - x_1}{y_2 - y_1}$ o mezclar el orden de los puntos entre numerador y denominador.',
};

const SAMPLE_REACTIVO: ReactivoItem = {
  id: 'reactivo-muestra',
  slug: 'recta-pendiente-muestra',
  examen_referencia_label: 'Estilo UNAM',
  tiempo_objetivo_seg: 90,
  enunciado_md:
    'Calcula la pendiente $m$ de la recta que pasa por los puntos $A(-1, 2)$ y $B(3, 10)$.',
  estimulo_tipo: 'svg',
  estimulo_contenido:
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 140"><line x1="20" y1="120" x2="200" y2="120" stroke="currentColor" stroke-width="1.5"/><line x1="50" y1="10" x2="50" y2="130" stroke="currentColor" stroke-width="1.5"/><line x1="35" y1="110" x2="170" y2="20" stroke="#2C4A86" stroke-width="2.5"/><circle cx="42" cy="105" r="4" fill="#2C4A86"/><circle cx="148" cy="35" r="4" fill="#2C4A86"/></svg>',
  opciones: [
    {
      clave: 'A',
      texto_md: '$m = \\frac{1}{2}$',
      explicacion_md: 'Se invirtió $\\Delta x$ y $\\Delta y$ al dividir $\\frac{4}{8}$.',
    },
    {
      clave: 'B',
      texto_md: '$m = 2$',
      explicacion_md: 'Al sustituir se obtiene $m = \\frac{10 - 2}{3 - (-1)} = \\frac{8}{4} = 2$.',
    },
    {
      clave: 'C',
      texto_md: '$m = 4$',
      explicacion_md: 'Se restaron los valores sin considerar el signo negativo de $x_1 = -1$.',
    },
    {
      clave: 'D',
      texto_md: '$m = -2$',
      explicacion_md: 'El signo de la pendiente es positivo porque $y$ aumenta cuando $x$ crece.',
    },
  ],
  respuesta_correcta: 'B',
  desarrollo_paso_a_paso_md:
    'Aplicamos $m = \\frac{y_2 - y_1}{x_2 - x_1} = \\frac{10 - 2}{3 - (-1)} = \\frac{8}{4} = 2$.',
};

interface CuentaShellProps {
  profile: AspirantePerfil;
  accessToken: string;
  apiClient: ApiClient;
  theme: TemaPreferido;
  onToggleTheme: () => void;
  onSignOut: () => Promise<void>;
}

const DESTINATION_ICONS: Record<DestinationId, IconName> = {
  plan: 'plan',
  practica: 'practice',
  errores: 'errors',
  material: 'material',
};

export function CuentaShell({
  profile,
  accessToken,
  apiClient,
  theme,
  onToggleTheme,
  onSignOut,
}: CuentaShellProps) {
  const [activeDestId, setActiveDestId] = useState<DestinationId>('plan');
  const [selectedItemByDest, setSelectedItemByDest] = useState<Record<DestinationId, string>>({
    plan: 'plan-resumen',
    practica: 'practica-diagnostico',
    errores: 'errores-cola',
    material: 'material-privado',
  });
  const [showMaster, setShowMaster] = useState(false);
  const [restoreFocusPending, setRestoreFocusPending] = useState(false);

  const rowRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  const activeDest =
    DESTINATIONS.find((dest) => dest.id === activeDestId) ?? DESTINATIONS[0];
  const selectedItemId = selectedItemByDest[activeDest.id];
  const selectedItem =
    activeDest.items.find((item) => item.id === selectedItemId) ?? activeDest.items[0];

  useEffect(() => {
    if (showMaster && restoreFocusPending) {
      const target = rowRefs.current[selectedItem.id];
      if (target) {
        target.focus();
      }
      setRestoreFocusPending(false);
    }
  }, [showMaster, restoreFocusPending, selectedItem.id]);

  function handleSelectDestination(destId: DestinationId) {
    setActiveDestId(destId);
    setShowMaster(false);
  }

  function handleSelectItem(itemId: string) {
    setSelectedItemByDest((prev) => ({
      ...prev,
      [activeDest.id]: itemId,
    }));
    setShowMaster(false);
  }

  function handleCompactBack() {
    setRestoreFocusPending(true);
    setShowMaster(true);
  }

  const brandIconSrc = theme === 'oscuro' ? iconoOscuro : iconoClaro;
  const themeLabel = theme === 'claro' ? 'Cambiar a tema oscuro' : 'Cambiar a tema claro';
  const displayName = profile.nombre?.trim();

  return (
    <div className={`shell-app${showMaster ? ' show-master' : ''}`}>
      <a href="#main-detail" className="skip-link visually-hidden">
        Ir al contenido principal
      </a>

      <aside className="rail" aria-label="Navegación principal">
        <div className="rail-brand">
          <img src={brandIconSrc} alt="estudIAmx" />
        </div>

        <nav aria-label="Secciones de estudio">
          <ul className="rail-nav">
            {DESTINATIONS.map((dest) => {
              const isCurrent = dest.id === activeDest.id;
              return (
                <li key={dest.id}>
                  <button
                    type="button"
                    className="nav-icon"
                    aria-label={dest.label}
                    aria-current={isCurrent ? 'page' : undefined}
                    onClick={() => handleSelectDestination(dest.id)}
                  >
                    <Icon name={DESTINATION_ICONS[dest.id]} />
                  </button>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="rail-spacer" />

        <div className="rail-utilities">
          <button
            type="button"
            className="nav-icon"
            aria-label={themeLabel}
            onClick={onToggleTheme}
          >
            <Icon name={theme === 'claro' ? 'moon' : 'sun'} />
          </button>

          <button
            type="button"
            className="nav-icon"
            aria-label="Cerrar sesión"
            onClick={() => void onSignOut()}
          >
            <Icon name="close" />
          </button>
        </div>
      </aside>

      <section className="master" aria-label={`Lista de ${activeDest.label}`}>
        <div className="master-header">
          <h2>{activeDest.heading}</h2>
          <p className="caption">{activeDest.description}</p>
        </div>

        <ul className="master-list">
          {activeDest.items.map((item) => {
            const isSelected = item.id === selectedItem.id;
            return (
              <li key={item.id}>
                <button
                  ref={(el) => {
                    rowRefs.current[item.id] = el;
                  }}
                  type="button"
                  className="listitem"
                  aria-current={isSelected ? 'true' : undefined}
                  onClick={() => handleSelectItem(item.id)}
                >
                  <span className="listitem-title">{item.title}</span>
                  <span className="listitem-meta">
                    <span>{item.subtitle}</span>
                    <span className={`state-badge ${item.statusKind}`}>
                      {item.statusLabel}
                    </span>
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </section>

      <main id="main-detail" className="detail" tabIndex={-1}>
        <div className="detail-inner">
          <div className="detail-header">
            <div className="detail-topbar">
              <button
                type="button"
                className="btn compact-back"
                onClick={handleCompactBack}
              >
                <Icon name="back" />
                <span>Lista</span>
              </button>

              <div className="aspirante-meta">
                {displayName && (
                  <>
                    <span>{displayName}</span>
                    <span aria-hidden="true">·</span>
                  </>
                )}
                <span>{profile.email}</span>
              </div>
            </div>

            <h1>{selectedItem.title}</h1>
            <p className="muted">{selectedItem.subtitle}</p>
          </div>

          {selectedItem.id === 'plan-resumen' ? (
            <PlanEstudioView
              accessToken={accessToken}
              apiClient={apiClient}
              onOpenEntrevista={() => handleSelectItem('plan-entrevista')}
            />
          ) : selectedItem.id === 'plan-catalogo' ? (
            <CatalogoExplorer accessToken={accessToken} apiClient={apiClient} />
          ) : selectedItem.id === 'plan-entrevista' ? (
            <EntrevistaInicial
              mode="edit"
              accessToken={accessToken}
              apiClient={apiClient}
              onSaved={() => handleSelectItem('plan-resumen')}
            />
          ) : selectedItem.id === 'practica-diagnostico' ? (
            <DiagnosticoView accessToken={accessToken} apiClient={apiClient} />
          ) : selectedItem.id === 'practica-libre' ? (
            <div className="detail-grid">
              <FichaConceptoCard ficha={SAMPLE_FICHA} />
              <ReactivoPreview reactivo={SAMPLE_REACTIVO} />
            </div>
          ) : (
            <article className="card detail-grid">
              <div className="detail-topbar">
                <h3>Panorama</h3>
                <span className={`state-badge ${selectedItem.statusKind}`}>
                  {selectedItem.statusLabel}
                </span>
              </div>
              <p>{selectedItem.summary}</p>
              <ul>
                {selectedItem.details.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </article>
          )}
        </div>
      </main>
    </div>
  );
}
