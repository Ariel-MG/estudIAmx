import { IniciarPracticaResponse, SincronizarIntentoItem } from '../types/practica';

const PENDING_INTENTOS_KEY = 'estudiamx:practica_pending_intentos';
const ACTIVE_SESSION_KEY = 'estudiamx:practica_active_session';

export interface ActivePracticeSnapshot {
  session: IniciarPracticaResponse;
  currentIndex: number;
}

export function generateClientIntentoId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `intento-${Date.now()}-${Math.random().toString(16).slice(2, 10)}`;
}

export function getPendingIntentos(): SincronizarIntentoItem[] {
  try {
    const raw = localStorage.getItem(PENDING_INTENTOS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed) ? (parsed as SincronizarIntentoItem[]) : [];
  } catch {
    return [];
  }
}

export function enqueuePendingIntento(item: SincronizarIntentoItem): SincronizarIntentoItem[] {
  const existing = getPendingIntentos();
  if (existing.some((i) => i.client_intento_id === item.client_intento_id)) {
    return existing;
  }
  const updated = [...existing, item];
  try {
    localStorage.setItem(PENDING_INTENTOS_KEY, JSON.stringify(updated));
  } catch {
    // Ignore storage quota errors
  }
  return updated;
}

export function removePendingIntentos(clientIds: string[]): SincronizarIntentoItem[] {
  const toRemove = new Set(clientIds);
  const remaining = getPendingIntentos().filter((i) => !toRemove.has(i.client_intento_id));
  try {
    if (remaining.length === 0) {
      localStorage.removeItem(PENDING_INTENTOS_KEY);
    } else {
      localStorage.setItem(PENDING_INTENTOS_KEY, JSON.stringify(remaining));
    }
  } catch {
    // Ignore storage errors
  }
  return remaining;
}

export function saveActivePracticeSnapshot(snapshot: ActivePracticeSnapshot | null): void {
  try {
    if (!snapshot) {
      localStorage.removeItem(ACTIVE_SESSION_KEY);
    } else {
      localStorage.setItem(ACTIVE_SESSION_KEY, JSON.stringify(snapshot));
    }
  } catch {
    // Ignore storage errors
  }
}

export function loadActivePracticeSnapshot(): ActivePracticeSnapshot | null {
  try {
    const raw = localStorage.getItem(ACTIVE_SESSION_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as ActivePracticeSnapshot;
  } catch {
    return null;
  }
}
