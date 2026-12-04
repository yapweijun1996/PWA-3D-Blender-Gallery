/** Registered accent palettes. Colour values live ONLY in tokens/colors.css. */
export const PALETTE_IDS = ['teal', 'indigo', 'orange', 'rose'] as const;
export type PaletteId = (typeof PALETTE_IDS)[number];
export const DEFAULT_PALETTE: PaletteId = 'teal';

export const THEME_PREFS = ['system', 'light', 'dark'] as const;
export type ThemePref = (typeof THEME_PREFS)[number];

export const isPalette = (v: unknown): v is PaletteId => PALETTE_IDS.includes(v as PaletteId);
export const isThemePref = (v: unknown): v is ThemePref => THEME_PREFS.includes(v as ThemePref);
