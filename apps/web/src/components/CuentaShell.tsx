import { useEffect, useRef, useState } from 'react';
import iconoClaro from '../assets/logos/claro/estudIAmx-icono.svg';
import iconoOscuro from '../assets/logos/oscuro/estudIAmx-icono.svg';
import { DESTINATIONS, DestinationId } from '../data/destinations';
import { ApiClient, AspirantePerfil, TemaPreferido } from '../types/auth';
import { CatalogoExplorer } from './CatalogoExplorer';
import { CuadernoErroresView } from './CuadernoErroresView';
import { DiagnosticoView } from './DiagnosticoView';
import { EnsenarMaiaView } from './EnsenarMaiaView';
import { EntrevistaInicial } from './EntrevistaInicial';
import { Icon, IconName } from './Icon';
import { PlanEstudioView } from './PlanEstudioView';
import { PracticaFocusView } from './PracticaFocusView';
import { MaiaHilo } from './MaiaHilo';
import { MaterialPersonalView } from './MaterialPersonalView';
import { SimulacroView } from './SimulacroView';
import { contextoAyudaPantalla } from '../services/maiaContextos';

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
  const [inFocusMode, setInFocusMode] = useState(false);
  const [pendingPracticaLaunch, setPendingPracticaLaunch] = useState<{
    temaId: string;
    bloqueId?: string | null;
  } | null>(null);

  const rowRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const masterRef = useRef<HTMLElement | null>(null);
  const mainRef = useRef<HTMLElement | null>(null);
  const [focusMainPending, setFocusMainPending] = useState(false);

  const activeDest =
    DESTINATIONS.find((dest) => dest.id === activeDestId) ?? DESTINATIONS[0];
  const hasMaster = activeDest.items.length > 1;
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

  useEffect(() => {
    document.title = `${selectedItem.title} · estudIAmx`;
  }, [selectedItem.title]);

  // En vista compacta el maestro se oculta al elegir una fila: el foco no debe
  // quedar en un elemento desaparecido, así que pasa al contenido principal.
  useEffect(() => {
    if (!focusMainPending) return;
    setFocusMainPending(false);
    const master = masterRef.current;
    if (master && window.getComputedStyle(master).display === 'none') {
      mainRef.current?.focus();
    }
  }, [focusMainPending]);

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
    setFocusMainPending(true);
  }

  function handleCompactBack() {
    setRestoreFocusPending(true);
    setShowMaster(true);
  }

  const brandIconSrc = theme === 'oscuro' ? iconoOscuro : iconoClaro;
  const themeLabel = theme === 'claro' ? 'Cambiar a tema oscuro' : 'Cambiar a tema claro';
  const displayName = profile.nombre?.trim();

  return (
    <div
      className={`shell-app${hasMaster ? '' : ' no-master'}${showMaster && hasMaster ? ' show-master' : ''}${inFocusMode ? ' focus' : ''}`}
    >
      <a href="#main-detail" className="skip-link visually-hidden">
        Ir al contenido principal
      </a>

      <aside className="rail" aria-label="Navegación principal">
        <div className="rail-brand">
          <img src={brandIconSrc} alt="estudIAmx" />
          <span className="rail-brand-name">estudIAmx</span>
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
                    <span className="nav-caption">{dest.shortLabel}</span>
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
            <span className="nav-caption">{theme === 'claro' ? 'Oscuro' : 'Claro'}</span>
          </button>

          <button
            type="button"
            className="nav-icon"
            aria-label="Cerrar sesión"
            onClick={() => void onSignOut()}
          >
            <Icon name="close" />
            <span className="nav-caption">Salir</span>
          </button>
        </div>
      </aside>

      {hasMaster && (
        <section ref={masterRef} className="master" aria-label={`Lista de ${activeDest.label}`}>
          <div className="master-header">
            <div className="master-header-top">
              <h2>{activeDest.heading}</h2>
              <span className="caption tabular-num">{activeDest.items.length}</span>
            </div>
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
                    <span className="listitem-row-top">
                      <span className="listitem-title">{item.title}</span>
                      <span className={`state-badge ${item.statusKind}`}>
                        {item.statusLabel}
                      </span>
                    </span>
                    <span className="listitem-sub">{item.subtitle}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <main id="main-detail" ref={mainRef} className="detail" tabIndex={-1}>
        <div className="detail-inner">
          <div className="detail-header detail-header--horizontal">
            <div className="detail-header-title">
              {hasMaster && (
                <button
                  type="button"
                  className="btn compact-back"
                  onClick={handleCompactBack}
                >
                  <Icon name="back" />
                  <span>Lista</span>
                </button>
              )}
              <h1>{selectedItem.title}</h1>
              <p className="muted">{selectedItem.subtitle}</p>
            </div>
            <div className="detail-header-utils">
              <div className="aspirante-meta">
                {displayName && (
                  <>
                    <span>{displayName}</span>
                    <span aria-hidden="true">·</span>
                  </>
                )}
                <span>{profile.email}</span>
              </div>
              {!inFocusMode && (
                <MaiaHilo
                  key={selectedItem.id}
                  discreto
                  accessToken={accessToken}
                  stream={apiClient.streamMaiaHilo}
                  contexto={contextoAyudaPantalla({
                    destino: activeDest.label,
                    id: selectedItem.id,
                    titulo: selectedItem.title,
                    subtitulo: selectedItem.subtitle,
                    resumen: selectedItem.summary,
                    detalles: selectedItem.details,
                  })}
                />
              )}
            </div>
          </div>

          {selectedItem.id === 'plan-resumen' ? (
            <PlanEstudioView
              accessToken={accessToken}
              apiClient={apiClient}
              onOpenEntrevista={() => handleSelectItem('plan-entrevista')}
              onStartPractica={(launch) => {
                setPendingPracticaLaunch(launch);
                setActiveDestId('practica');
                setSelectedItemByDest((prev) => ({ ...prev, practica: 'practica-libre' }));
                setShowMaster(false);
              }}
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
            <DiagnosticoView
              accessToken={accessToken}
              apiClient={apiClient}
              onFocusChange={setInFocusMode}
            />
          ) : selectedItem.id === 'practica-libre' ? (
            <PracticaFocusView
              accessToken={accessToken}
              apiClient={apiClient}
              initialLaunch={pendingPracticaLaunch}
              onFocusChange={setInFocusMode}
              onLaunchConsumed={() => setPendingPracticaLaunch(null)}
            />
          ) : selectedItem.id === 'practica-simulacro' ? (
            <SimulacroView
              accessToken={accessToken}
              apiClient={apiClient}
              onFocusChange={setInFocusMode}
            />
          ) : selectedItem.id === 'practica-ensenar' ? (
            <EnsenarMaiaView accessToken={accessToken} apiClient={apiClient} />
          ) : selectedItem.id === 'errores-cola' ? (
            <CuadernoErroresView
              accessToken={accessToken}
              apiClient={apiClient}
              onStartPractica={(launch) => {
                setPendingPracticaLaunch(launch);
                setActiveDestId('practica');
                setSelectedItemByDest((prev) => ({ ...prev, practica: 'practica-libre' }));
                setShowMaster(false);
              }}
            />
          ) : selectedItem.id === 'material-privado' ? (
            <MaterialPersonalView accessToken={accessToken} apiClient={apiClient} />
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
