import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import tokensCss from './styles/tokens.css?raw';
import globalCss from './styles/global.css?raw';
import mainTsx from './main.tsx?raw';
import indexHtml from '../index.html?raw';

function themeTokens(selector: string): Record<string, string> {
  const block = tokensCss.match(new RegExp(`${selector.replace(/[[\]"]/g, '\\$&')}\\s*\\{([^}]*)\\}`))?.[1] ?? '';
  const out: Record<string, string> = {};
  for (const m of block.matchAll(/--([\w-]+):\s*(#[0-9A-Fa-f]{6})/g)) out[m[1]] = m[2];
  return out;
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const themes = {
  claro: themeTokens(':root, [data-theme="claro"]'),
  oscuro: themeTokens('[data-theme="oscuro"]'),
};

describe('contraste de tokens (DESIGN.md §3)', () => {
  for (const [name, t] of Object.entries(themes)) {
    describe(`tema ${name}`, () => {
      const textPairs: Array<[string, string]> = [
        ['ink', 'paper'], ['ink', 'sheet'], ['muted', 'paper'], ['muted', 'sheet'],
        ['accent', 'paper'], ['accent', 'sheet'], ['accent', 'accent-soft'],
        ['ink', 'accent-soft'], ['success', 'success-soft'], ['success', 'sheet'],
        ['ochre', 'ochre-soft'], ['ochre', 'sheet'], ['ochre', 'paper'],
        ['paper', 'accent'], ['paper', 'accent-hover'], ['paper', 'accent-pressed'],
      ];
      for (const [fg, bg] of textPairs) {
        it(`texto ${fg} sobre ${bg} >= 4.5:1`, () => {
          expect(contrast(t[fg], t[bg])).toBeGreaterThanOrEqual(4.5);
        });
      }
      for (const bg of ['paper', 'sheet']) {
        it(`borde de control sobre ${bg} >= 3:1`, () => {
          expect(contrast(t.border, t[bg])).toBeGreaterThanOrEqual(3);
        });
        it(`foco (accent) sobre ${bg} >= 3:1`, () => {
          expect(contrast(t.accent, t[bg])).toBeGreaterThanOrEqual(3);
        });
      }
    });
  }
});

describe('consistencia con DESIGN.md', () => {
  it('no hay bordes ni sombras de acento laterales en tarjetas', () => {
    const offenders = globalCss
      .split('\n')
      .map((l, i) => [i + 1, l] as const)
      .filter(([, l]) =>
        /border-(left|inline-start)\s*:\s*[^0]/.test(l) ||
        /box-shadow\s*:\s*(inset\s+)?-?\d+px\s+0/.test(l),
      );
    expect(offenders).toEqual([]);
  });

  it('sirve Newsreader, Inter y Noto Serif Medium', () => {
    expect(mainTsx).toMatch(/newsreader\/400\.css/);
    expect(mainTsx).toMatch(/newsreader\/500\.css/);
    expect(mainTsx).toMatch(/inter\/400\.css/);
    expect(mainTsx).toMatch(/inter\/600\.css/);
    expect(mainTsx).toMatch(/noto-serif\/500\.css/);
    expect(tokensCss).toMatch(/--font-display:\s*Newsreader/);
    expect(tokensCss).toMatch(/--font-ui:\s*Inter/);
  });

  it('no usa rojo para alertas ni colores hex fuera de tokens', () => {
    expect(globalCss).not.toMatch(/#[0-9a-fA-F]{3,6}\b/);
    expect(globalCss).not.toMatch(/\bred\b/i);
  });

  it('define foco visible y respeta prefers-reduced-motion', () => {
    expect(globalCss).toMatch(/:focus-visible/);
    expect(globalCss).toMatch(/prefers-reduced-motion:\s*reduce/);
  });

  it('nunca elimina el outline sin sustituto', () => {
    const bad = globalCss.match(/outline\s*:\s*(none|0)\s*;/g) ?? [];
    expect(bad).toEqual([]);
  });

  it('permite zoom: viewport sin user-scalable=no ni maximum-scale', () => {
    expect(indexHtml).not.toMatch(/user-scalable\s*=\s*no|maximum-scale/);
  });

  it('la tipografía usa la escala de tokens, sin tamaños px sueltos (§3.1)', () => {
    expect(globalCss).not.toMatch(/font-size:\s*\d+px/);
    expect(globalCss).not.toMatch(/line-height:\s*\d+px/);
  });

  it('el campo del mini-hilo de MaIA respeta la retícula de 4 px y el objetivo táctil', () => {
    const bloque = globalCss.match(/\.maia-hilo__campo\s*\{([^}]*)\}/)?.[1] ?? '';
    expect(bloque).not.toMatch(/\b(10|6|5|3)px/);
    expect(bloque).not.toMatch(/min-height:\s*48px/);
  });

  it('el mapa de Reactivos marca respondido con un punto, no rellenando la celda (§6)', () => {
    const respondido = globalCss.match(/\.map-cell\.answered\s*\{([^}]*)\}/)?.[1] ?? '';
    expect(respondido).not.toMatch(/background/);
    expect(globalCss).toMatch(/\.map-cell\.answered::after\s*\{[^}]*border-radius:\s*50%/);
  });

  it('la bandera de revisión usa ocre (§5)', () => {
    expect(globalCss).toMatch(/\.btn\.review\s*\{[^}]*var\(--ochre/);
  });

  it('el shell no impone alto mínimo que rompa landscape corto', () => {
    expect(globalCss).not.toMatch(/min-height:\s*600px/);
  });

  it('los steppers táctiles mantienen objetivo mínimo de 44 × 44 px (--tap-target)', () => {
    expect(tokensCss).toMatch(/--tap-target:\s*44px/);
    const stepperBtn = globalCss.match(/\.stepper-btn\s*\{([^}]*)\}/)?.[1] ?? '';
    expect(stepperBtn).toMatch(/min-width:\s*var\(--tap-target\)/);
    expect(stepperBtn).toMatch(/min-height:\s*var\(--tap-target\)/);
  });

  it('el rail mide 84 px, sus etiquetas cortas no se parten y destinos de un ítem usan 2 columnas', () => {
    expect(tokensCss).toMatch(/--rail-width:\s*84px;/);
    const captionBlock = globalCss.match(/\.nav-caption\s*\{([^}]*)\}/)?.[1] ?? '';
    expect(captionBlock).toMatch(/white-space:\s*nowrap/);
    const noMasterBlock = globalCss.match(/\.shell-app\.no-master\s*\{([^}]*)\}/)?.[1] ?? '';
    expect(noMasterBlock).toMatch(
      /grid-template-columns:\s*var\(--rail-width\)\s+minmax\(0,\s*1fr\)/,
    );
  });

  it('no usa apodos prohibidos para MaIA en el código fuente web (CODING_STANDARDS §4)', () => {
    const srcRoot = join(import.meta.dirname);
    const bannedPattern = /(?<![\p{L}\p{N}_])(tutor ia|chatbot|bot|asistente)(?![\p{L}\p{N}_])/iu;
    const collectSourceFiles = (dir: string): string[] => {
      const files: string[] = [];
      for (const entry of readdirSync(dir, { withFileTypes: true })) {
        const full = join(dir, entry.name);
        if (entry.isDirectory()) {
          if (entry.name === 'test' || entry.name === 'styles' || entry.name === 'assets') continue;
          files.push(...collectSourceFiles(full));
        } else if (/\.(ts|tsx)$/.test(entry.name) && !/\.test\.(ts|tsx)$/.test(entry.name)) {
          files.push(full);
        }
      }
      return files;
    };

    const offenders: string[] = [];
    for (const file of collectSourceFiles(srcRoot)) {
      const content = readFileSync(file, 'utf8');
      const match = content.match(bannedPattern);
      if (match) {
        offenders.push(`${file}: ${match[0]}`);
      }
    }
    expect(offenders).toEqual([]);
  });
});
