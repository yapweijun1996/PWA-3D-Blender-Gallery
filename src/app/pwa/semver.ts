/** Strict MAJOR.MINOR.PATCH only; anything else is invalid (never treated as "newer"). */
const SEMVER = /^(\d+)\.(\d+)\.(\d+)$/;

export function parseSemver(v: unknown): [number, number, number] | null {
  const m = typeof v === 'string' ? SEMVER.exec(v) : null;
  return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null;
}

/** Numeric comparison (so 7.10.0 > 7.9.0). Returns null when either side is invalid. */
export function compareSemver(a: unknown, b: unknown): -1 | 0 | 1 | null {
  const x = parseSemver(a);
  const y = parseSemver(b);
  if (!x || !y) return null;
  for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1;
  return 0;
}
