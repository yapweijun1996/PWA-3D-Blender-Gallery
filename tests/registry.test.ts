import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { validateRegistry } from '../src/domain/catalog/validate';
import { makeModels } from './helpers';

const wrap = (models: unknown[]) => ({ schemaVersion: 1, models });

describe('shipped registry', () => {
  it('passes validation and contains only flagged sample entries with unknown license', () => {
    const json = JSON.parse(readFileSync('public/catalog/registry.json', 'utf8'));
    const r = validateRegistry(json);
    expect(r.ok).toBe(true);
    if (r.ok) {
      expect(r.registry.models.length).toBeGreaterThan(0);
      for (const m of r.registry.models) {
        expect(m.sample).toBe(true);
        expect(m.license).toBeNull();
      }
    }
  });
});

describe('validateRegistry', () => {
  it('accepts a generated catalog of 2000', () => {
    expect(validateRegistry(wrap(makeModels(2000))).ok).toBe(true);
  });
  it('rejects bad schema, duplicate ids and unsafe thumbnails', () => {
    expect(validateRegistry({ schemaVersion: 2, models: [] }).ok).toBe(false);
    const [a] = makeModels(1);
    expect(validateRegistry(wrap([a, a])).ok).toBe(false);
    for (const bad of ['https://evil.example/x.png', '/abs.png', '../up.png', 'javascript:alert(1)']) {
      expect(validateRegistry(wrap([{ ...a, thumbnail: bad }])).ok).toBe(false);
    }
    expect(validateRegistry(wrap([{ ...a, thumbnail: 'thumbnails/a.webp' }])).ok).toBe(true);
  });
  it('rejects unknown category and negative numbers, keeps unknown as null', () => {
    const [a] = makeModels(1);
    expect(validateRegistry(wrap([{ ...a, category: 'nope' }])).ok).toBe(false);
    expect(validateRegistry(wrap([{ ...a, bytes: -1 }])).ok).toBe(false);
    expect(validateRegistry(wrap([{ ...a, bytes: null }])).ok).toBe(true);
  });
});
