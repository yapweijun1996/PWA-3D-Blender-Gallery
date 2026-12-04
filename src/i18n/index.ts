import en from './en.json';
import zhHans from './zh-Hans.json';
import ms from './ms.json';
import { KEYS, readPref, writePref } from '../infra/storage/prefs';

export const LOCALES = ['en', 'zh-Hans', 'ms'] as const;
export type Locale = (typeof LOCALES)[number];
export type MessageKey = keyof typeof en;

const TABLES: Record<Locale, Record<string, string>> = { en, 'zh-Hans': zhHans, ms };
export const isLocale = (v: unknown): v is Locale => LOCALES.includes(v as Locale);

function detect(): Locale {
  const saved = readPref(KEYS.lang);
  if (isLocale(saved)) return saved;
  const nav = (typeof navigator !== 'undefined' && navigator.language) || 'en';
  if (/^zh/i.test(nav)) return 'zh-Hans';
  if (/^(ms|id)/i.test(nav)) return 'ms';
  return 'en';
}

let current: Locale = detect();
export const getLocale = () => current;

/** Returns false if the preference could not be persisted. */
export function setLocale(l: Locale): boolean {
  current = l;
  document.documentElement.lang = l;
  return writePref(KEYS.lang, l);
}

export function t(key: MessageKey, params?: Record<string, string | number>): string {
  const raw = TABLES[current][key] ?? TABLES.en[key] ?? key;
  return params ? raw.replace(/\{(\w+)\}/g, (_, k: string) => String(params[k] ?? '')) : raw;
}
