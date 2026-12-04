/** Small non-secret preferences. Every access is guarded: storage may be denied or full. */
export const KEYS = { theme: 'p3bg.theme', palette: 'p3bg.palette', lang: 'p3bg.lang', view: 'p3bg.view', favs: 'p3bg.favs' } as const;

export function readPref(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

/** Returns false when the value could not be persisted (the UI keeps working in-memory). */
export function writePref(key: string, value: string): boolean {
  try {
    localStorage.setItem(key, value);
    return true;
  } catch {
    return false;
  }
}
