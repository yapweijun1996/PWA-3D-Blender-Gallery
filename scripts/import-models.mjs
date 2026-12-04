// Imports MODEL FILES ONLY (no demos, games or scenes) from the sibling Blender-3D-Gallery repo.
//   node scripts/import-models.mjs [sourceRepo]
// Copies each GLB to public/models/<slug>.glb and appends a `draft` record (license null, so it can
// never be downloaded) to public/catalog/registry.json. Idempotent: existing slugs are skipped.
// Afterwards run: node scripts/annotate-registry.mjs && npm run thumbnails
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const SRC = process.argv[2] ?? '../Blender-3D-Gallery';
const REGISTRY = 'public/catalog/registry.json';
const MAX_GLB_BYTES = 25 * 1024 * 1024;

// collection id in the source catalog -> PWA category. Anything not listed is not imported.
const COLLECTIONS = { billiards: 'props', 'sports-balls': 'props', 'gjh-v11-interiors': 'furniture' };
// The complete billiards scene is a scene, not an individual model.
const SKIP_IDS = new Set(['billiards-scene', 'complete-scene']);

function triangles(buf) {
  const jsonLen = buf.readUInt32LE(12);
  const j = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
  let n = 0;
  for (const mesh of j.meshes ?? []) {
    for (const p of mesh.primitives ?? []) {
      if ((p.mode ?? 4) !== 4) continue;
      const acc = j.accessors[p.indices ?? p.attributes.POSITION];
      n += p.indices !== undefined ? acc.count / 3 : acc.count / 3;
    }
  }
  return Math.round(n);
}

const registry = JSON.parse(readFileSync(REGISTRY, 'utf8'));
const have = new Set(registry.models.map((m) => m.asset?.path));
let next = Math.max(...registry.models.map((m) => Number(/^MDL-(\d+)$/.exec(m.id)?.[1] ?? 0))) + 1;
const catalog = JSON.parse(readFileSync(join(SRC, 'models/catalog.json'), 'utf8')).collections;
let added = 0;

for (const col of catalog.filter((c) => COLLECTIONS[c.id])) {
  for (const a of col.assets) {
    if (SKIP_IDS.has(a.id) || /scene/i.test(a.id)) continue;
    const slug = a.id.toLowerCase().replace(/[^a-z0-9]+/g, '-');
    const path = `models/${slug}.glb`;
    const file = join(SRC, a.file);
    if (have.has(path) || !existsSync(file)) {
      if (!existsSync(file)) console.warn(`skip ${a.id}: missing ${a.file}`);
      continue;
    }
    const buf = readFileSync(file);
    if (buf.length > MAX_GLB_BYTES) {
      console.warn(`skip ${a.id}: ${buf.length} bytes over limit`);
      continue;
    }
    copyFileSync(file, join('public', path));
    registry.models.push({
      id: `MDL-${String(next++).padStart(4, '0')}`,
      title: a.name,
      description: a.description ?? null,
      category: COLLECTIONS[col.id],
      format: 'GLB',
      tags: [...new Set([col.id, ...(a.tags ?? [])].map((t) => String(t).toLowerCase()))].slice(0, 8),
      publishedAt: a.created ?? '2026-12-04',
      bytes: buf.length,
      license: null,
      author: a.author ?? 'Yap Wei Jun project',
      source: `Blender-3D-Gallery/${a.file}`,
      version: null,
      triangles: triangles(buf),
      thumbnail: null,
      asset: { path, bytes: buf.length, sha256: createHash('sha256').update(buf).digest('hex') },
      status: 'draft',
      collections: [],
      animated: null,
      rigged: null,
    });
    added++;
  }
}
writeFileSync(REGISTRY, JSON.stringify(registry, null, 2) + '\n');
console.log(`added ${added} models (draft, license unreviewed)`);
