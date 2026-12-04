import { KEYS, readPref, writePref } from './prefs';

/** Local-only favourites (model IDs). Guarded storage: failures keep working in memory for this visit. */
let ids: Set<string> | null = null;

function load(): Set<string> {
  if (ids) return ids;
  try {
    const raw = JSON.parse(readPref(KEYS.favs) ?? '[]') as unknown;
    ids = new Set(Array.isArray(raw) ? raw.filter((x): x is string => typeof x === 'string') : []);
  } catch {
    ids = new Set();
  }
  return ids;
}

export const isFavourite = (id: string): boolean => load().has(id);

/** Toggles and returns the new state. */
export function toggleFavourite(id: string): boolean {
  const s = load();
  const on = !s.has(id);
  if (on) s.add(id);
  else s.delete(id);
  writePref(KEYS.favs, JSON.stringify([...s]));
  return on;
}
