import {
  CATEGORY_IDS,
  COLLECTION_IDS,
  SIZE_BUCKETS,
  SORT_KEYS,
  STATUS_IDS,
  TRIANGLE_BUCKETS,
  YES_NO,
  UNKNOWN_LICENSE,
  type CategoryId,
  type CollectionId,
  type SizeBucketId,
  type TriangleBucketId,
  type YesNo,
  type GalleryQuery,
  type ModelRecord,
  type SortKey,
  type StatusId,
} from '../../domain/catalog/types';

/** Trim, NFKC-normalize, lowercase and collapse whitespace. Pure and deterministic. */
export function normalizeText(s: string): string {
  return s.normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim();
}

export const DEFAULT_QUERY: GalleryQuery = {
  q: '',
  category: null,
  format: null,
  license: null,
  status: null,
  collection: null,
  tris: null,
  size: null,
  animated: null,
  rigged: null,
  sort: 'newest',
};

/** license filter value for a record: unknown licenses map to a reserved token. */
type Bucket = { id: string; max: number };
/** First bucket whose upper bound (exclusive) is above the value; null for unknown values. */
export function bucketOf<T extends string>(buckets: readonly (Bucket & { id: T })[], value: number | null): T | null {
  if (value === null) return null;
  return buckets.find((b) => value < b.max)?.id ?? null;
}
/** yes/no filter value for a nullable boolean; unknown never matches either. */
export const yesNo = (v: boolean | null): YesNo | null => (v === null ? null : v ? 'yes' : 'no');
export const trisBucket = (m: ModelRecord) => bucketOf(TRIANGLE_BUCKETS, m.triangles);
export const sizeBucket = (m: ModelRecord) => bucketOf(SIZE_BUCKETS, m.bytes);

export const licenseKey = (m: ModelRecord) => m.license ?? UNKNOWN_LICENSE;

/** Localized category label lookup is injected so search stays independent from UI. */
export type CategoryLabel = (id: CategoryId) => string;

function haystack(m: ModelRecord, categoryLabel: CategoryLabel): string {
  return normalizeText([m.title, m.id, ...m.tags, categoryLabel(m.category)].join(' '));
}

export function filterModels(models: ModelRecord[], q: GalleryQuery, categoryLabel: CategoryLabel): ModelRecord[] {
  const terms = normalizeText(q.q).split(' ').filter(Boolean);
  return models.filter((m) => {
    if (q.category && m.category !== q.category) return false;
    if (q.format && m.format !== q.format) return false;
    if (q.license && licenseKey(m) !== q.license) return false;
    if (q.status && m.status !== q.status) return false;
    if (q.collection && !m.collections.includes(q.collection)) return false;
    if (q.tris && trisBucket(m) !== q.tris) return false;
    if (q.size && sizeBucket(m) !== q.size) return false;
    if (q.animated && yesNo(m.animated) !== q.animated) return false;
    if (q.rigged && yesNo(m.rigged) !== q.rigged) return false;
    if (terms.length === 0) return true;
    const hay = haystack(m, categoryLabel);
    return terms.every((t) => hay.includes(t));
  });
}

const collator = new Intl.Collator('en', { sensitivity: 'base', numeric: true });
const byId = (a: ModelRecord, b: ModelRecord) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);

/** Stable sort: ties always break on the immutable model ID. */
export function sortModels(models: ModelRecord[], sort: SortKey): ModelRecord[] {
  const out = [...models];
  out.sort((a, b) => {
    if (sort === 'name') {
      const c = collator.compare(normalizeText(a.title), normalizeText(b.title));
      return c !== 0 ? c : byId(a, b);
    }
    if (a.publishedAt !== b.publishedAt) return a.publishedAt < b.publishedAt ? 1 : -1;
    return byId(a, b);
  });
  return out;
}

export interface QueryResult {
  /** Every match, filtered and sorted. The view windows this list; there is no pagination. */
  items: ModelRecord[];
  total: number;
}

export function runQuery(models: ModelRecord[], q: GalleryQuery, categoryLabel: CategoryLabel): QueryResult {
  const items = sortModels(filterModels(models, q, categoryLabel), q.sort);
  return { items, total: items.length };
}

/* ---------- virtual grid window (pure) ---------- */

/** Up to this many results render in full; above it the grid is windowed. */
export const VIRTUAL_THRESHOLD = 60;

export interface WindowInput {
  scrollTop: number;
  viewportH: number;
  /** Document Y of the grid's top edge. */
  gridTop: number;
  /** Row pitch in px (row height + gap). */
  rowH: number;
  cols: number;
  total: number;
  /** Extra rows rendered above and below the viewport. */
  overscan?: number;
}

export interface WindowRange {
  /** Half-open item index range to render. */
  start: number;
  end: number;
  padTop: number;
  padBottom: number;
}

export function windowRows({ scrollTop, viewportH, gridTop, rowH, cols, total, overscan = 2 }: WindowInput): WindowRange {
  const c = Math.max(1, Math.floor(cols));
  const rows = Math.ceil(total / c);
  if (total === 0 || !(rowH > 0)) return { start: 0, end: total, padTop: 0, padBottom: 0 };
  const firstVisible = Math.floor((scrollTop - gridTop) / rowH);
  const lastVisible = Math.ceil((scrollTop + viewportH - gridTop) / rowH);
  const startRow = Math.min(Math.max(0, firstVisible - overscan), rows - 1);
  const endRow = Math.min(rows, Math.max(startRow + 1, lastVisible + overscan));
  return { start: startRow * c, end: Math.min(total, endRow * c), padTop: startRow * rowH, padBottom: (rows - endRow) * rowH };
}

/** Global counts over the published snapshot, independent of the active filters. */
export function categoryCounts(models: ModelRecord[]): Record<CategoryId, number> {
  const out = Object.fromEntries(CATEGORY_IDS.map((c) => [c, 0])) as Record<CategoryId, number>;
  for (const m of models) out[m.category] += 1;
  return out;
}

export function statusCounts(models: ModelRecord[]): Record<StatusId, number> {
  const out = Object.fromEntries(STATUS_IDS.map((s) => [s, 0])) as Record<StatusId, number>;
  for (const m of models) out[m.status] += 1;
  return out;
}

export function collectionCounts(models: ModelRecord[]): Record<CollectionId, number> {
  const out = Object.fromEntries(COLLECTION_IDS.map((c) => [c, 0])) as Record<CollectionId, number>;
  for (const m of models) for (const c of m.collections) out[c] += 1;
  return out;
}

export function bucketCounts(models: ModelRecord[], pick: (m: ModelRecord) => string | null): Map<string, number> {
  const out = new Map<string, number>();
  for (const m of models) {
    const k = pick(m);
    if (k) out.set(k, (out.get(k) ?? 0) + 1);
  }
  return out;
}

export function distinct(models: ModelRecord[], pick: (m: ModelRecord) => string): string[] {
  return [...new Set(models.map(pick))].sort((a, b) => collator.compare(a, b));
}

/* ---------- URL state (hash query) ---------- */

export function parseQuery(params: URLSearchParams): GalleryQuery {
  const cat = params.get('category');
  const sort = params.get('sort');
  const status = params.get('status');
  const collection = params.get('collection');
  const tris = params.get('tris');
  const size = params.get('size');
  const animated = params.get('animated');
  const rigged = params.get('rigged');
  return {
    q: (params.get('q') ?? '').slice(0, 200),
    category: CATEGORY_IDS.includes(cat as CategoryId) ? (cat as CategoryId) : null,
    format: params.get('format') || null,
    license: params.get('license') || null,
    status: STATUS_IDS.includes(status as StatusId) ? (status as StatusId) : null,
    collection: COLLECTION_IDS.includes(collection as CollectionId) ? (collection as CollectionId) : null,
    tris: TRIANGLE_BUCKETS.some((b) => b.id === tris) ? (tris as TriangleBucketId) : null,
    size: SIZE_BUCKETS.some((b) => b.id === size) ? (size as SizeBucketId) : null,
    animated: YES_NO.includes(animated as YesNo) ? (animated as YesNo) : null,
    rigged: YES_NO.includes(rigged as YesNo) ? (rigged as YesNo) : null,
    sort: SORT_KEYS.includes(sort as SortKey) ? (sort as SortKey) : 'newest',
  };
}

/** Only non-default values are written, so the canonical URL stays short and stable. */
export function serializeQuery(q: GalleryQuery): string {
  const p = new URLSearchParams();
  const qq = q.q.trim();
  if (qq) p.set('q', qq);
  if (q.category) p.set('category', q.category);
  if (q.format) p.set('format', q.format);
  if (q.license) p.set('license', q.license);
  if (q.status) p.set('status', q.status);
  if (q.collection) p.set('collection', q.collection);
  if (q.tris) p.set('tris', q.tris);
  if (q.size) p.set('size', q.size);
  if (q.animated) p.set('animated', q.animated);
  if (q.rigged) p.set('rigged', q.rigged);
  if (q.sort !== 'newest') p.set('sort', q.sort);
  return p.toString();
}
