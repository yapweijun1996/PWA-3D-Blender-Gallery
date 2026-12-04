import { KEYS, writePref } from '../infra/storage/prefs';
import { DEFAULT_PALETTE, isPalette, isThemePref, type PaletteId, type ThemePref } from './palettes';

const root = document.documentElement;
const mq = typeof matchMedia === 'function' ? matchMedia('(prefers-color-scheme: dark)') : null;

export function getThemePref(): ThemePref {
  const v = root.getAttribute('data-theme-pref');
  return isThemePref(v) ? v : 'system';
}
export function getPalette(): PaletteId {
  const v = root.getAttribute('data-palette');
  return isPalette(v) ? v : DEFAULT_PALETTE;
}

function resolve(pref: ThemePref): 'light' | 'dark' {
  return pref === 'system' ? (mq?.matches ? 'dark' : 'light') : pref;
}

/** Keep the browser/system chrome (status bar, address bar) opaque and coherent with the active theme + palette. */
export function syncThemeColor(): void {
  const color = getComputedStyle(root).getPropertyValue('--c-surface').trim();
  if (!color) return;
  document.querySelectorAll('meta[name="theme-color"]').forEach((m) => m.setAttribute('content', color));
}

/** Returns false if the choice could not be persisted. */
export function setThemePref(pref: ThemePref): boolean {
  root.setAttribute('data-theme-pref', pref);
  root.setAttribute('data-theme', resolve(pref));
  syncThemeColor();
  return writePref(KEYS.theme, pref);
}

export function setPalette(id: PaletteId): boolean {
  root.setAttribute('data-palette', id);
  syncThemeColor();
  return writePref(KEYS.palette, id);
}

/** Only the System preference follows the OS. */
export function watchSystemTheme(): void {
  mq?.addEventListener('change', () => {
    if (getThemePref() === 'system') {
      root.setAttribute('data-theme', resolve('system'));
      syncThemeColor();
    }
  });
}
