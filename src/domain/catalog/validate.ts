import { CATEGORY_IDS, COLLECTION_IDS, MAX_GLB_BYTES, STATUS_IDS, type CategoryId, type CollectionId, type StatusId, type ModelRecord, type Registry } from './types';

const ID_RE = /^[A-Z0-9][A-Z0-9-]{2,31}$/;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const ASSET_PATH_RE = /^models\/[a-z0-9][a-z0-9._-]*\.glb$/;
const SHA256_RE = /^[0-9a-f]{64}$/;

function isRecord(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}
const strOrNull = (v: unknown) => (v === null || typeof v === 'string' ? (v as string | null) : undefined);
const numOrNull = (v: unknown) =>
  v === null || (typeof v === 'number' && Number.isFinite(v) && v >= 0) ? (v as number | null) : undefined;

/** Thumbnail must be a safe, same-origin relative path. */
export function isSafeRelativePath(p: string): boolean {
  return !/^[a-z][a-z0-9+.-]*:/i.test(p) && !p.startsWith('/') && !p.startsWith('//') && !p.split('/').includes('..');
}

/** Validate untrusted registry JSON. Returns the typed registry or a list of problems. */
export function validateRegistry(input: unknown): { ok: true; registry: Registry } | { ok: false; errors: string[] } {
  const errors: string[] = [];
  if (!isRecord(input) || input.schemaVersion !== 1 || !Array.isArray(input.models)) {
    return { ok: false, errors: ['registry: schemaVersion must be 1 and models must be an array'] };
  }
  const seen = new Set<string>();
  const models: ModelRecord[] = [];
  input.models.forEach((raw, i) => {
    const at = `models[${i}]`;
    if (!isRecord(raw)) return void errors.push(`${at}: not an object`);
    const id = raw.id;
    if (typeof id !== 'string' || !ID_RE.test(id)) errors.push(`${at}: invalid id`);
    else if (seen.has(id)) errors.push(`${at}: duplicate id ${id}`);
    else seen.add(id);
    if (typeof raw.title !== 'string' || raw.title.trim() === '') errors.push(`${at}: title required`);
    if (!CATEGORY_IDS.includes(raw.category as CategoryId)) errors.push(`${at}: unknown category`);
    if (typeof raw.format !== 'string' || raw.format === '') errors.push(`${at}: format required`);
    if (!Array.isArray(raw.tags) || raw.tags.some((t) => typeof t !== 'string')) errors.push(`${at}: tags must be strings`);
    if (typeof raw.publishedAt !== 'string' || !DATE_RE.test(raw.publishedAt)) errors.push(`${at}: publishedAt must be YYYY-MM-DD`);
    if (!STATUS_IDS.includes(raw.status as StatusId)) errors.push(`${at}: unknown status`);
    else if (raw.status !== 'sample' && raw.asset === null) errors.push(`${at}: status ${String(raw.status)} requires an asset`);
    else if (raw.status === 'verified' && raw.license === null) errors.push(`${at}: verified requires a reviewed license`);
    if (!Array.isArray(raw.collections) || raw.collections.some((c) => !COLLECTION_IDS.includes(c as CollectionId))) errors.push(`${at}: collections must be known collection ids`);
    for (const k of ['animated', 'rigged'] as const) {
      if (raw[k] !== null && typeof raw[k] !== 'boolean') errors.push(`${at}: ${k} must be boolean or null`);
      else if (raw.asset === null && raw[k] !== null) errors.push(`${at}: ${k} must be null without an asset`);
    }
    for (const k of ['description', 'license', 'author', 'source', 'version', 'thumbnail'] as const) {
      if (strOrNull(raw[k]) === undefined) errors.push(`${at}: ${k} must be string or null`);
    }
    for (const k of ['bytes', 'triangles'] as const) {
      if (numOrNull(raw[k]) === undefined) errors.push(`${at}: ${k} must be a non-negative number or null`);
    }
    if (typeof raw.thumbnail === 'string' && !isSafeRelativePath(raw.thumbnail)) errors.push(`${at}: unsafe thumbnail path`);
    if (raw.flatMap !== undefined && raw.flatMap !== null && (typeof raw.flatMap !== 'string' || !isSafeRelativePath(raw.flatMap))) errors.push(`${at}: flatMap must be a safe relative path or null`);
    for (const key of ['asset', 'mobileAsset'] as const) {
      const a = raw[key];
      if (key === 'asset' ? a === null : a === undefined) continue;
      if (key === 'mobileAsset' && raw.asset === null) errors.push(`${at}: mobileAsset requires asset`);
      if (!isRecord(a)) errors.push(`${at}: invalid ${key}`);
      else {
        if (typeof a.path !== 'string' || !ASSET_PATH_RE.test(a.path)) errors.push(`${at}: ${key}.path must be models/<name>.glb`);
        if (!Number.isInteger(a.bytes) || (a.bytes as number) <= 0 || (a.bytes as number) > MAX_GLB_BYTES) errors.push(`${at}: ${key}.bytes out of range`);
        if (typeof a.sha256 !== 'string' || !SHA256_RE.test(a.sha256)) errors.push(`${at}: ${key}.sha256 must be 64 lowercase hex chars`);
      }
    }
    models.push(raw as unknown as ModelRecord);
  });
  return errors.length ? { ok: false, errors } : { ok: true, registry: { schemaVersion: 1, models } };
}
