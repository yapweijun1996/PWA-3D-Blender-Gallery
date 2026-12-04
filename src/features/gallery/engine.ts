import {
  CATEGORY_IDS,
  SORT_KEYS,
  STATUS_IDS,
  UNKNOWN_LICENSE,
  type CategoryId,
  type GalleryQuery,
  type ModelRecord,
  type SortKey,
  type StatusId,
} from '../../domain/catalog/types';

export const PAGE_SIZE = 24;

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
  sort: 'newest',
  page: 1,
};

/** license filter value for a record: unknown licenses map to a reserved token. */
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

export interface PageResult {
  items: ModelRecord[];
  page: number;
  pageCount: number;
  total: number;
  /** 1-based inclusive range shown, 0/0 when empty */
  from: number;
  to: number;
}

export function paginate(models: ModelRecord[], page: number): PageResult {
  const total = models.length;
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const p = Math.min(Math.max(1, Math.trunc(page) || 1), pageCount);
  const start = (p - 1) * PAGE_SIZE;
  const items = models.slice(start, start + PAGE_SIZE);
  return { items, page: p, pageCount, total, from: total ? start + 1 : 0, to: start + items.length };
}

export function runQuery(models: ModelRecord[], q: GalleryQuery, categoryLabel: CategoryLabel): PageResult {
  return paginate(sortModels(filterModels(models, q, categoryLabel), q.sort), q.page);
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

export function distinct(models: ModelRecord[], pick: (m: ModelRecord) => string): string[] {
  return [...new Set(models.map(pick))].sort((a, b) => collator.compare(a, b));
}

/* ---------- URL state (hash query) ---------- */

export function parseQuery(params: URLSearchParams): GalleryQuery {
  const cat = params.get('category');
  const sort = params.get('sort');
  const status = params.get('status');
  const page = Number.parseInt(params.get('page') ?? '1', 10);
  return {
    q: (params.get('q') ?? '').slice(0, 200),
    category: CATEGORY_IDS.includes(cat as CategoryId) ? (cat as CategoryId) : null,
    format: params.get('format') || null,
    license: params.get('license') || null,
    status: STATUS_IDS.includes(status as StatusId) ? (status as StatusId) : null,
    sort: SORT_KEYS.includes(sort as SortKey) ? (sort as SortKey) : 'newest',
    page: Number.isFinite(page) && page > 0 ? page : 1,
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
  if (q.sort !== 'newest') p.set('sort', q.sort);
  if (q.page > 1) p.set('page', String(q.page));
  return p.toString();
}
