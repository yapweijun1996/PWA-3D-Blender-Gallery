import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { PALETTE_IDS } from '../src/ui/palettes';

const css = readFileSync('src/ui/tokens/colors.css', 'utf8');

/** selector -> { --var: value } */
function parseBlocks(src: string): Map<string, Record<string, string>> {
  const out = new Map<string, Record<string, string>>();
  for (const m of src.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const sels = m[1]!.replace(/\/\*[\s\S]*?\*\//g, '').split(',').map((s) => s.trim()).filter(Boolean);
    const vars: Record<string, string> = {};
    for (const d of m[2]!.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) vars[d[1]!] = d[2]!.trim();
    for (const s of sels) out.set(s, { ...(out.get(s) ?? {}), ...vars });
  }
  return out;
}
const blocks = parseBlocks(css);

function lum(hex: string): number {
  const n = parseInt(hex.slice(1), 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
}
const ratio = (a: string, b: string) => {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (x! + 0.05) / (y! + 0.05);
};

function theme(mode: 'light' | 'dark', palette: string): Record<string, string> {
  const base = { ...(mode === 'light' ? blocks.get(':root') : {}), ...blocks.get(`[data-theme="${mode}"]`) };
  return { ...base, ...(blocks.get(`[data-palette="${palette}"][data-theme="${mode}"]`) ?? {}) };
}

describe('colour tokens', () => {
  it('defines the 32 semantic roles for both themes', () => {
    const roles = ['canvas','surface','raised','subtle','text','secondary','muted','border','control-border','primary','on-primary','primary-hover','primary-pressed','selected','on-selected','focus','link','disabled-bg','disabled-text','success-bg','success-text','warning-bg','warning-text','error-bg','error-text','info-bg','info-text','viewer-bg','viewer-grid','viewer-toolbar','viewer-toolbar-text','skeleton'];
    expect(roles).toHaveLength(32);
    for (const mode of ['light', 'dark'] as const) {
      const t = theme(mode, 'teal');
      for (const r of roles) expect(t[`--c-${r}`], `${mode} ${r}`).toMatch(/^#[0-9a-f]{6}$/);
    }
  });

  for (const palette of PALETTE_IDS) {
    for (const mode of ['light', 'dark'] as const) {
      it(`${palette}/${mode}: accent pairs meet WCAG thresholds (static check)`, () => {
        const t = theme(mode, palette);
        const c = (k: string) => t[`--c-${k}`]!;
        expect(ratio(c('on-primary'), c('primary'))).toBeGreaterThanOrEqual(4.5);
        expect(ratio(c('on-primary'), c('primary-hover'))).toBeGreaterThanOrEqual(4.5);
        expect(ratio(c('on-primary'), c('primary-pressed'))).toBeGreaterThanOrEqual(4.5);
        expect(ratio(c('on-selected'), c('selected'))).toBeGreaterThanOrEqual(4.5);
        expect(ratio(c('link'), c('surface'))).toBeGreaterThanOrEqual(4.5);
        expect(ratio(c('link'), c('canvas'))).toBeGreaterThanOrEqual(4.5);
        expect(ratio(c('focus'), c('surface'))).toBeGreaterThanOrEqual(3);
        expect(ratio(c('focus'), c('canvas'))).toBeGreaterThanOrEqual(3);
      });
    }
  }

  it('neutral text pairs meet thresholds in both themes', () => {
    for (const mode of ['light', 'dark'] as const) {
      const t = theme(mode, 'teal');
      const c = (k: string) => t[`--c-${k}`]!;
      for (const [fg, bg, min] of [['text', 'canvas', 4.5], ['text', 'surface', 4.5], ['secondary', 'surface', 4.5], ['muted', 'surface', 4.5], ['control-border', 'surface', 3], ['success-text', 'success-bg', 4.5], ['warning-text', 'warning-bg', 4.5], ['error-text', 'error-bg', 4.5], ['info-text', 'info-bg', 4.5]] as const) {
        expect(ratio(c(fg), c(bg)), `${mode} ${fg}/${bg}`).toBeGreaterThanOrEqual(min);
      }
    }
  });
});
