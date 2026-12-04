import { CATEGORY_IDS, type ModelRecord } from '../src/domain/catalog/types';

export function makeModels(n: number): ModelRecord[] {
  return Array.from({ length: n }, (_, i) => ({
    id: `MDL-${String(i + 1).padStart(6, '0')}`,
    title: `Model ${i + 1}`,
    description: null,
    category: CATEGORY_IDS[i % CATEGORY_IDS.length]!,
    format: i % 5 === 0 ? 'FBX' : 'GLB',
    tags: [`tag${i % 7}`],
    // Many shared dates so ties must break on ID.
    publishedAt: `2026-11-${String((i % 28) + 1).padStart(2, '0')}`,
    bytes: null,
    license: i % 3 === 0 ? 'CC0-1.0' : null,
    author: null,
    source: null,
    version: null,
    triangles: null,
    thumbnail: null,
    asset: null,
    status: "sample",
    collections: [],
    animated: null,
    rigged: null,
  }));
}

export const label = (id: string) => id;
