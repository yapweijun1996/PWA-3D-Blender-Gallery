import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { validateRegistry } from '../src/domain/catalog/validate';
import { makeModels } from './helpers';

const wrap = (models: unknown[]) => ({ schemaVersion: 1, models });

describe('shipped registry', () => {
  it('passes validation; only verified entries carry a reviewed license and real entries ship an asset', () => {
    const json = JSON.parse(readFileSync('public/catalog/registry.json', 'utf8'));
    const r = validateRegistry(json);
    expect(r.ok).toBe(true);
    if (r.ok) {
      expect(r.registry.models.length).toBeGreaterThan(0);
      for (const m of r.registry.models) {
        expect(m.license === null).toBe(m.status !== 'verified');
        if (m.status !== 'sample') expect(m.asset).not.toBeNull();
      }
    }
  });
  it('every asset file on disk matches its registry bytes and sha256', () => {
    const json = JSON.parse(readFileSync('public/catalog/registry.json', 'utf8'));
    const r = validateRegistry(json);
    if (!r.ok) throw new Error(r.errors.join('; '));
    for (const m of r.registry.models) {
      for (const asset of [m.asset, m.mobileAsset]) {
        if (!asset) continue;
        const file = readFileSync(`public/${asset.path}`);
        expect(file.byteLength).toBe(asset.bytes);
        expect(createHash('sha256').update(file).digest('hex')).toBe(asset.sha256);
      }
    }
  }, 60_000); // hashes every shipped GLB: grows with the catalog
});

describe('validateRegistry', () => {
  it('accepts a generated catalog of 2000', () => {
    expect(validateRegistry(wrap(makeModels(2000))).ok).toBe(true);
  });
  it('enforces status rules: known value, non-sample needs an asset, verified needs a license', () => {
    const asset = { path: 'models/a.glb', bytes: 10, sha256: 'a'.repeat(64) };
    const ok = (over: object) => validateRegistry({ schemaVersion: 1, models: [{ ...makeModels(1)[0], ...over }] }).ok;
    expect(ok({ collections: ['nope'] })).toBe(false);
    expect(ok({ collections: ['malaysia'] })).toBe(true);
    expect(ok({ animated: 'yes' })).toBe(false);
    expect(ok({ animated: true })).toBe(false); // needs an asset
    expect(ok({ animated: true, rigged: false, asset })).toBe(true);
    expect(ok({ asset, mobileAsset: asset })).toBe(true);
    expect(ok({ asset: null, mobileAsset: asset })).toBe(false);
    for (const bad of [{ path: '../model.glb' }, { bytes: -1 }, { sha256: 'bad' }]) {
      expect(ok({ asset, mobileAsset: { ...asset, ...bad } })).toBe(false);
    }
    expect(ok({ status: 'bogus' })).toBe(false);
    expect(ok({ status: 'draft', asset: null })).toBe(false);
    expect(ok({ status: 'draft', asset })).toBe(true);
    expect(ok({ status: 'verified', asset, license: null })).toBe(false);
    expect(ok({ status: 'verified', asset, license: 'CC-BY-4.0' })).toBe(true);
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
