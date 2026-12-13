import {
  createContext,
  ReactNode,
  useCallback,
  useContext,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
} from 'react';

export const FOCUS_PAUSE_EXIT_LABEL = 'Pausar y salir de Foco';

export type DefaultFocusGuardKind = 'pause-exit' | 'finish' | 'close-paused' | 'discard-paused';

interface SecondaryLayerEntry {
  id: string;
  onClose: () => void;
}

export interface FocusLayerHandle {
  registerLayer: (id: string, onClose: () => void) => void;
  unregisterLayer: (id: string) => void;
}

const FocusLayerContext = createContext<FocusLayerHandle | null>(null);

export function FocusLayerProvider({
  value,
  children,
}: {
  value: FocusLayerHandle;
  children: ReactNode;
}) {
  return <FocusLayerContext.Provider value={value}>{children}</FocusLayerContext.Provider>;
}

/**
 * Registers a dismissible secondary panel (e.g. MaiaHilo, Ficha, report form)
 * inside the active Focus session so Escape closes it in LIFO order before
 * opening the exit guard. Returns true when inside a FocusLayerProvider.
 */
export function useFocusSecondaryLayer(
  active: boolean,
  onClose: () => void,
  explicitHandle?: FocusLayerHandle,
): boolean {
  const ctx = useContext(FocusLayerContext);
  const handle = explicitHandle ?? ctx;
  const id = useId();
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!handle || !active) return;
    handle.registerLayer(id, () => onCloseRef.current());
    return () => {
      handle.unregisterLayer(id);
    };
  }, [active, handle, id]);

  return handle !== null;
}

export interface UseFocusSessionOptions<TGuard extends string = DefaultFocusGuardKind> {
  inFocus: boolean;
  onFocusChange: (inFocus: boolean) => void;
  pauseGuardKind?: TGuard;
  guardPending?: boolean;
}

export interface FocusSessionController<TGuard extends string = DefaultFocusGuardKind> {
  activeGuard: TGuard | null;
  openGuard: (kind: TGuard) => void;
  closeGuard: () => void;
  requestPauseExit: () => void;
  layerContext: FocusLayerHandle;
}

export function useFocusSession<TGuard extends string = DefaultFocusGuardKind>({
  inFocus,
  onFocusChange,
  pauseGuardKind = 'pause-exit' as TGuard,
  guardPending = false,
}: UseFocusSessionOptions<TGuard>): FocusSessionController<TGuard> {
  const [activeGuard, setActiveGuard] = useState<TGuard | null>(null);
  const layersRef = useRef<SecondaryLayerEntry[]>([]);
  const onFocusChangeRef = useRef(onFocusChange);
  onFocusChangeRef.current = onFocusChange;

  useEffect(() => {
    onFocusChangeRef.current(inFocus);
    if (!inFocus) {
      layersRef.current = [];
    }
  }, [inFocus]);

  useEffect(
    () => () => {
      onFocusChangeRef.current(false);
    },
    [],
  );

  const openGuard = useCallback((kind: TGuard) => {
    setActiveGuard(kind);
  }, []);

  const closeGuard = useCallback(() => {
    setActiveGuard(null);
  }, []);

  const requestPauseExit = useCallback(() => {
    setActiveGuard(pauseGuardKind);
  }, [pauseGuardKind]);

  const layerContext = useMemo<FocusLayerHandle>(
    () => ({
      registerLayer(id, onClose) {
        layersRef.current = [
          ...layersRef.current.filter((entry) => entry.id !== id),
          { id, onClose },
        ];
      },
      unregisterLayer(id) {
        layersRef.current = layersRef.current.filter((entry) => entry.id !== id);
      },
    }),
    [],
  );

  useEffect(() => {
    if (!inFocus && activeGuard === null) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Escape' || event.defaultPrevented) return;
      if (event.isComposing || event.keyCode === 229) return;

      if (activeGuard !== null) {
        event.preventDefault();
        if (!guardPending) {
          setActiveGuard(null);
        }
        return;
      }

      if (!inFocus) return;

      const topLayer = layersRef.current[layersRef.current.length - 1];
      if (topLayer) {
        event.preventDefault();
        topLayer.onClose();
        return;
      }

      event.preventDefault();
      setActiveGuard(pauseGuardKind);
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [activeGuard, guardPending, inFocus, pauseGuardKind]);

  return {
    activeGuard,
    openGuard,
    closeGuard,
    requestPauseExit,
    layerContext,
  };
}
