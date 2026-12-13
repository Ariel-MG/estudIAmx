import { useCallback, useEffect, useState } from 'react';
import { TemaPreferido } from '../types/auth';

const THEME_STORAGE_KEY = 'estudiamx:theme';

function getSystemTheme(): TemaPreferido {
  if (typeof window !== 'undefined' && window.matchMedia) {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'oscuro' : 'claro';
  }
  return 'claro';
}

function readStoredTheme(): TemaPreferido | null {
  try {
    const value = localStorage.getItem(THEME_STORAGE_KEY);
    if (value === 'claro' || value === 'oscuro') {
      return value;
    }
  } catch {
    // Ignore storage access errors
  }
  return null;
}

export function applyThemeToDocument(theme: TemaPreferido, persist: boolean = true): void {
  if (typeof document !== 'undefined') {
    document.documentElement.setAttribute('data-theme', theme);
    const colorSchemeMeta = document.querySelector('meta[name="color-scheme"]');
    if (colorSchemeMeta) {
      colorSchemeMeta.setAttribute('content', theme === 'oscuro' ? 'dark' : 'light');
    }
    const themeColorMeta = document.querySelector('meta[name="theme-color"]');
    if (themeColorMeta) {
      themeColorMeta.setAttribute('content', theme === 'oscuro' ? '#181C25' : '#F6F3EC');
    }
  }
  if (persist) {
    try {
      localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Ignore storage access errors
    }
  }
}

export function useTheme() {
  const [theme, setThemeState] = useState<TemaPreferido>(() => readStoredTheme() ?? getSystemTheme());

  useEffect(() => {
    applyThemeToDocument(theme, false);
  }, [theme]);

  const setTheme = useCallback((nextTheme: TemaPreferido) => {
    applyThemeToDocument(nextTheme, true);
    setThemeState(nextTheme);
  }, []);

  const toggleTheme = useCallback((): TemaPreferido => {
    const nextTheme: TemaPreferido = theme === 'claro' ? 'oscuro' : 'claro';
    applyThemeToDocument(nextTheme, true);
    setThemeState(nextTheme);
    return nextTheme;
  }, [theme]);

  return { theme, setTheme, toggleTheme };
}
