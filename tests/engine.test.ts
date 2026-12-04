import { describe, expect, it } from 'vitest';
import { bucketOf, DEFAULT_QUERY, categoryCounts, filterModels, normalizeText, parseQuery, runQuery, serializeQuery, sortModels, windowRows } from '../src/features/gallery/engine';
import { SIZE_BUCKETS, TRIANGLE_BUCKETS } from '../src/domain/catalog/types';
import { UNKNOWN_LICENSE, type GalleryQuery } from '../src/domain/catalog/types';
import { label, makeModels } from './helpers';

const q = (over: Partial<GalleryQuery>): GalleryQuery => ({ ...DEFAULT_QUERY, ...over });

describe('normalizeText', () => {
  it('trims, lowercases, collapses whitespace and applies NFKC', () => {
    expect(normalizeText('  Ｃube   BOX \n')).toBe('cube box');
    expect(normalizeText('ﬁne')).toBe('fine');
  });
});

describe('search', () => {
  const models = makeModels(60);
  it('empty or whitespace query restores everything', () => {
    expect(filterModels(models, q({ q: '   ' }), label)).toHaveLength(60);
  });
  it('matches title, id, tag and category label; all terms must match (AND)', () => {
    expect(filterModels(models, q({ q: 'model 7' }), label).map((m) => m.title)).toContain('Model 7');
    expect(filterModels(models, q({ q: 'MDL-000010' }), label)).toHaveLength(1);
    expect(filterModels(models, q({ q: 'tag3' }), label).length).toBeGreaterThan(0);
    expect(filterModels(models, q({ q: 'props' }), label)).toHaveLength(10);
    expect(filterModels(models, q({ q: 'props tag0' }), label).every((m) => m.category === 'props' && m.tags[0] === 'tag0')).toBe(true);
  });
  it('is deterministic and handles CJK', () => {
    const cjk = [{ ...models[0]!, title: '示例 石灯笼' }];
    expect(filterModels(cjk, q({ q: '石灯笼' }), label)).toHaveLength(1);
    expect(filterModels(cjk, q({ q: '  石灯笼 ' }), label)).toHaveLength(1);
    const a = filterModels(models, q({ q: 'model' }), label).map((m) => m.id);
    expect(filterModels(models, q({ q: 'model' }), label).map((m) => m.id)).toEqual(a);
  });
});

describe('filters', () => {
  const models = makeModels(100);
  it('status filters records and an unknown status in the URL is ignored', () => {
    const mixed = models.map((m, i) => ({ ...m, status: i % 2 ? ('draft' as const) : ('sample' as const) }));
    const r = filterModels(mixed, q({ status: 'draft' }), label);
    expect(r.length).toBeGreaterThan(0);
    expect(r.every((m) => m.status === 'draft')).toBe(true);
    expect(parseQuery(new URLSearchParams('status=bogus')).status).toBeNull();
  });
  it('buckets: boundaries are exclusive upper bounds and unknown matches nothing', () => {
    expect(bucketOf(TRIANGLE_BUCKETS, 4999)).toBe('lt5k');
    expect(bucketOf(TRIANGLE_BUCKETS, 5000)).toBe('5k-20k');
    expect(bucketOf(TRIANGLE_BUCKETS, 1e6)).toBe('gt20k');
    expect(bucketOf(SIZE_BUCKETS, 1024 * 1024)).toBe('1m-10m');
    expect(bucketOf(SIZE_BUCKETS, null)).toBeNull();
  });
  it('collection, polygon and size filters; records with unknown values are excluded when active', () => {
    const base = makeModels(3);
    const rec = [
      { ...base[0], collections: ['malaysia' as const], triangles: 13312, bytes: 600_000 },
      { ...base[1], collections: [], triangles: null, bytes: null },
      { ...base[2], collections: ['malaysia' as const, 'festival' as const], triangles: 100, bytes: 5 * 1024 * 1024 },
    ];
    const ids = (over: object) => filterModels(rec, q(over), label).map((m) => m.id);
    expect(ids({ collection: 'malaysia' })).toEqual([rec[0].id, rec[2].id]);
    expect(ids({ tris: '5k-20k' })).toEqual([rec[0].id]);
    expect(ids({ size: '1m-10m' })).toEqual([rec[2].id]);
    expect(ids({ tris: 'lt5k', collection: 'festival' })).toEqual([rec[2].id]);
    expect(parseQuery(new URLSearchParams('collection=x&tris=y&size=z'))).toMatchObject({ collection: null, tris: null, size: null });
  });
  it('animated / rigged filters: unknown matches neither yes nor no', () => {
    const base = makeModels(3);
    const rec = [{ ...base[0], animated: true, rigged: false }, { ...base[1], animated: false, rigged: true }, { ...base[2], animated: null, rigged: null }];
    const ids = (over: object) => filterModels(rec, q(over), label).map((m) => m.id);
    expect(ids({ animated: 'yes' })).toEqual([rec[0].id]);
    expect(ids({ animated: 'no' })).toEqual([rec[1].id]);
    expect(ids({ rigged: 'yes', animated: 'no' })).toEqual([rec[1].id]);
    expect(parseQuery(new URLSearchParams('animated=maybe')).animated).toBeNull();
  });
  it('category, format and license combine by AND', () => {
    const r = filterModels(models, q({ category: 'furniture', format: 'GLB', license: UNKNOWN_LICENSE }), label);
    expect(r.length).toBeGreaterThan(0);
    expect(r.every((m) => m.category === 'furniture' && m.format === 'GLB' && m.license === null)).toBe(true);
    expect(filterModels(models, q({ license: 'CC0-1.0' }), label).every((m) => m.license === 'CC0-1.0')).toBe(true);
  });
  it('global category counts ignore active filters', () => {
    const c = categoryCounts(models);
    expect(Object.values(c).reduce((a, b) => a + b, 0)).toBe(100);
  });
});

describe('sort', () => {
  it('newest breaks date ties by ID ascending and is stable across input order', () => {
    const models = makeModels(100);
    const a = sortModels(models, 'newest').map((m) => m.id);
    const b = sortModels([...models].reverse(), 'newest').map((m) => m.id);
    expect(a).toEqual(b);
    const sorted = sortModels(models, 'newest');
    for (let i = 1; i < sorted.length; i++) {
      const p = sorted[i - 1]!, c = sorted[i]!;
      expect(p.publishedAt >= c.publishedAt).toBe(true);
      if (p.publishedAt === c.publishedAt) expect(p.id < c.id).toBe(true);
    }
  });
  it('name sort breaks title ties by ID', () => {
    const base = makeModels(3).map((m) => ({ ...m, title: 'Same' }));
    expect(sortModels([base[2]!, base[0]!, base[1]!], 'name').map((m) => m.id)).toEqual(base.map((m) => m.id));
  });
});

describe('virtual window', () => {
  const base = { viewportH: 800, gridTop: 100, rowH: 300, cols: 4, total: 2000 };
  it('renders only a small slice of 2000 items, aligned to whole rows', () => {
    const w = windowRows({ ...base, scrollTop: 0 });
    expect(w.start).toBe(0);
    expect(w.end).toBeLessThan(60);
    expect(w.end % 4).toBe(0);
    expect(w.padTop).toBe(0);
  });
  it('padding plus rendered rows always equals the full height', () => {
    for (const scrollTop of [0, 1234, 50_000, 149_000, 10_000_000]) {
      const w = windowRows({ ...base, scrollTop });
      const renderedRows = Math.ceil((w.end - w.start) / 4);
      expect(w.padTop + renderedRows * 300 + w.padBottom).toBe(500 * 300);
      expect(w.end).toBeGreaterThan(w.start);
      expect(w.end).toBeLessThanOrEqual(2000);
    }
  });
  it('scrolling moves the window and keeps the visible rows inside it', () => {
    const w = windowRows({ ...base, scrollTop: 30_100 });
    const firstVisibleItem = Math.floor((30_100 - 100) / 300) * 4;
    expect(w.start).toBeLessThanOrEqual(firstVisibleItem);
    expect(w.end).toBeGreaterThan(firstVisibleItem + 4);
  });
  it('degenerate input renders everything', () => {
    expect(windowRows({ ...base, scrollTop: 0, rowH: 0 })).toMatchObject({ start: 0, end: 2000, padTop: 0, padBottom: 0 });
    expect(windowRows({ ...base, scrollTop: 0, total: 0 })).toMatchObject({ start: 0, end: 0 });
  });
  it('synthetic 2000 catalog query returns every record once', () => {
    const r = runQuery(makeModels(2000), q({}), label);
    expect(r.total).toBe(2000);
    expect(new Set(r.items.map((m) => m.id)).size).toBe(2000);
  });
});

describe('URL state', () => {
  it('round-trips and omits defaults', () => {
    const state = q({ q: 'chair', category: 'furniture', format: 'GLB', license: UNKNOWN_LICENSE, status: 'draft', collection: 'malaysia', tris: '5k-20k', size: 'lt1m', animated: 'yes', rigged: 'no', sort: 'name' });
    expect(parseQuery(new URLSearchParams(serializeQuery(state)))).toEqual(state);
    expect(serializeQuery(DEFAULT_QUERY)).toBe('');
  });
  it('normalizes invalid input safely', () => {
    const p = parseQuery(new URLSearchParams('category=bogus&sort=zzz&page=-5'));
    expect(p).toEqual(DEFAULT_QUERY);
    expect(serializeQuery(parseQuery(new URLSearchParams('page=3')))).toBe(''); // legacy ?page= is ignored
  });
  it('encodes special characters', () => {
    const s = serializeQuery(q({ q: 'a&b=c #1' }));
    expect(parseQuery(new URLSearchParams(s)).q).toBe('a&b=c #1');
  });
});
