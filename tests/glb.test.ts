import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
// @ts-expect-error plain .mjs script without types
import { buildSampleGlb } from '../scripts/make-sample-glb.mjs';
import { inspectGlb, validateGlb } from '../src/features/viewer/glb';
import { AssetError, fetchVerifiedAsset } from '../src/features/viewer/loader';

function makeGlb(json: object, opts: { version?: number; magic?: number; lengthDelta?: number } = {}): ArrayBuffer {
  let text = JSON.stringify(json);
  while (text.length % 4) text += ' ';
  const j = new TextEncoder().encode(text);
  const total = 12 + 8 + j.length;
  const buf = new ArrayBuffer(total);
  const dv = new DataView(buf);
  dv.setUint32(0, opts.magic ?? 0x46546c67, true);
  dv.setUint32(4, opts.version ?? 2, true);
  dv.setUint32(8, total + (opts.lengthDelta ?? 0), true);
  dv.setUint32(12, j.length, true);
  dv.setUint32(16, 0x4e4f534a, true);
  new Uint8Array(buf, 20).set(j);
  return buf;
}
const ok = { asset: { version: '2.0' } };
const toAB = (u: Uint8Array): ArrayBuffer => u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength) as ArrayBuffer;

describe('validateGlb', () => {
  it('accepts a minimal valid container', () => expect(validateGlb(makeGlb(ok)).ok).toBe(true));
  it('rejects tiny input', () => expect(validateGlb(new ArrayBuffer(4))).toMatchObject({ ok: false, reason: 'too-small' }));
  it('rejects bad magic', () => expect(validateGlb(makeGlb(ok, { magic: 1 }))).toMatchObject({ reason: 'bad-magic' }));
  it('rejects glTF version 1 containers', () => expect(validateGlb(makeGlb(ok, { version: 1 }))).toMatchObject({ reason: 'bad-version' }));
  it('rejects header length mismatch', () => expect(validateGlb(makeGlb(ok, { lengthDelta: 4 }))).toMatchObject({ reason: 'length-mismatch' }));
  it('rejects external buffer URIs', () => expect(validateGlb(makeGlb({ ...ok, buffers: [{ uri: 'https://evil.example/x.bin', byteLength: 1 }] }))).toMatchObject({ reason: 'external-uri' }));
  it('rejects data: image URIs', () => expect(validateGlb(makeGlb({ ...ok, images: [{ uri: 'data:image/png;base64,AAAA' }] }))).toMatchObject({ reason: 'external-uri' }));
  it('accepts EXT_texture_webp as a required extension (browser-decoded)', () => expect(validateGlb(makeGlb({ ...ok, extensionsRequired: ['EXT_texture_webp'] }))).toEqual({ ok: true }));
  it('rejects unknown required extensions', () => expect(validateGlb(makeGlb({ ...ok, extensionsRequired: ['KHR_draco_mesh_compression'] }))).toMatchObject({ reason: 'unsupported-extension' }));
  it('allows listed required extensions', () => expect(validateGlb(makeGlb({ ...ok, extensionsRequired: ['KHR_materials_unlit'] })).ok).toBe(true));
  it('rejects counts over the limit', () => expect(validateGlb(makeGlb({ ...ok, images: Array.from({ length: 33 }, () => ({ bufferView: 0 })) }))).toMatchObject({ reason: 'over-limit' }));
});

describe('inspectGlb', () => {
  it('reports animation clips and skins from the JSON chunk', () => {
    expect(inspectGlb(makeGlb(ok))).toEqual({ animated: false, rigged: false });
    expect(inspectGlb(makeGlb({ ...ok, animations: [{}] }))).toEqual({ animated: true, rigged: false });
    expect(inspectGlb(makeGlb({ ...ok, skins: [{}], animations: [{}] }))).toEqual({ animated: true, rigged: true });
  });
  it('matches the registry for every shipped asset (run: node scripts/annotate-registry.mjs)', () => {
    const reg = JSON.parse(readFileSync('public/catalog/registry.json', 'utf8')) as { models: { id: string; asset: { path: string } | null; animated: boolean | null; rigged: boolean | null }[] };
    for (const m of reg.models) {
      if (!m.asset) {
        expect([m.animated, m.rigged], m.id).toEqual([null, null]);
        continue;
      }
      const buf = readFileSync(`public/${m.asset.path}`);
      const f = inspectGlb(toAB(new Uint8Array(buf)));
      expect({ animated: m.animated, rigged: m.rigged }, m.id).toEqual(f);
    }
  }, 60_000); // reads every shipped GLB: grows with the catalog
});

describe('sample asset', () => {
  const { glb, triangles } = buildSampleGlb();
  const reg = JSON.parse(readFileSync('public/catalog/registry.json', 'utf8'));
  const entry = (reg.models ?? reg).find((m: { id: string }) => m.id === 'MDL-S0009');
  const onDisk = readFileSync('public/models/sample-orientation-test.glb');

  it('generator is deterministic and the committed file matches it', () => {
    expect(Buffer.from(buildSampleGlb().glb).equals(onDisk)).toBe(true);
    expect(Buffer.from(glb).equals(onDisk)).toBe(true);
  });
  it('registry bytes, sha256 and triangle count match the file', () => {
    expect(entry.asset.bytes).toBe(onDisk.length);
    expect(entry.asset.sha256).toBe(createHash('sha256').update(onDisk).digest('hex'));
    expect(entry.triangles).toBe(triangles);
  });
  it('passes validation', () => expect(validateGlb(toAB(new Uint8Array(onDisk))).ok).toBe(true));
});

describe('fetchVerifiedAsset', () => {
  const glb = makeGlb(ok);
  const bytes = new Uint8Array(glb);
  const asset = { path: 'models/x.glb', bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex') };
  const stub = (body: Uint8Array, status = 200) =>
    vi.stubGlobal('fetch', vi.fn(async () => new Response(toAB(body), { status })));

  it('returns the verified buffer and reports phases', async () => {
    stub(bytes);
    const phases: string[] = [];
    const out = await fetchVerifiedAsset('/x', asset, { onPhase: (p) => phases.push(p) });
    expect(out.byteLength).toBe(bytes.length);
    expect(phases).toEqual(['verifying']);
  });
  it('rejects a digest mismatch', async () => {
    stub(bytes);
    await expect(fetchVerifiedAsset('/x', { ...asset, sha256: '0'.repeat(64) })).rejects.toMatchObject({ code: 'integrity' });
  });
  it('rejects a body larger than declared (stops at the limit)', async () => {
    stub(new Uint8Array([...bytes, 1, 2, 3]));
    await expect(fetchVerifiedAsset('/x', asset)).rejects.toMatchObject({ code: 'size' });
  });
  it('rejects a short body', async () => {
    stub(bytes.slice(0, bytes.length - 4));
    await expect(fetchVerifiedAsset('/x', asset)).rejects.toMatchObject({ code: 'size' });
  });
  it('maps HTTP errors and fetch failures to network', async () => {
    stub(bytes, 404);
    await expect(fetchVerifiedAsset('/x', asset)).rejects.toMatchObject({ code: 'network' });
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('offline'); }));
    await expect(fetchVerifiedAsset('/x', asset)).rejects.toBeInstanceOf(AssetError);
  });
  it('maps an external-URI container with a valid digest to invalid', async () => {
    const bad = new Uint8Array(makeGlb({ ...ok, buffers: [{ uri: 'http://x/y.bin', byteLength: 1 }] }));
    stub(bad);
    await expect(fetchVerifiedAsset('/x', { path: 'models/x.glb', bytes: bad.length, sha256: createHash('sha256').update(bad).digest('hex') })).rejects.toMatchObject({ code: 'invalid' });
  });
});

describe('Meshopt gallery assets', () => {
  const asset = readFileSync('public/models/perodua-myvi-2017-v27.glb');
  const required = ['EXT_meshopt_compression'];
  const view = (count: number, offset = 0) => ({
    byteLength: count * 8,
    extensions: { EXT_meshopt_compression: {
      buffer: 0, byteOffset: offset, byteLength: 1, byteStride: 8, count, mode: 'ATTRIBUTES',
    } },
  });
  function fixture(views: object[]) {
    const json = makeGlb({ ...ok, extensionsRequired: required, bufferViews: views });
    const buffer = new Uint8Array(json.byteLength + 12);
    buffer.set(new Uint8Array(json));
    const dv = new DataView(buffer.buffer);
    dv.setUint32(8, buffer.byteLength, true);
    dv.setUint32(json.byteLength, 4, true);
    dv.setUint32(json.byteLength + 4, 0x004e4942, true);
    return buffer.buffer;
  }
  it('accepts the published V27 asset within its transfer budget', () => {
    expect(asset.byteLength).toBeLessThan(8_000_000);
    expect(validateGlb(toAB(asset))).toEqual({ ok: true });
  });
  it('bounds total expanded bytes across views', () => {
    expect(validateGlb(fixture([view(2_000_000), view(2_000_000)]))).toMatchObject({ reason: 'over-limit' });
  });
  it('rejects invalid counts, mismatched strides and ranges outside the embedded binary', () => {
    for (const v of [view(-1), view(2, 5), { ...view(3), byteLength: 4 }]) {
      expect(validateGlb(fixture([v]))).toMatchObject({ reason: 'bad-json' });
    }
  });
});
