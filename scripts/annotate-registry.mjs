// Fills registry `animated` / `rigged` from each model's GLB (single source of truth = the file).
//   node scripts/annotate-registry.mjs        updates public/catalog/registry.json in place
// Uses the app's own inspectGlb through Vite's SSR loader, so there is no second parser to drift.
import { readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'vite';

const REGISTRY = 'public/catalog/registry.json';
const server = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' });
try {
  const { inspectGlb, validateGlb } = await server.ssrLoadModule('/src/features/viewer/glb.ts');
  const registry = JSON.parse(readFileSync(REGISTRY, 'utf8'));
  for (const m of registry.models) {
    if (!m.asset) {
      m.animated = null;
      m.rigged = null;
      continue;
    }
    const buf = readFileSync(`public/${m.asset.path}`);
    const bytes = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
    const check = validateGlb(bytes);
    if (!check.ok) throw new Error(`${m.id}: invalid GLB (${check.reason})`);
    const f = inspectGlb(bytes);
    m.animated = f.animated;
    m.rigged = f.rigged;
    console.log(`${m.id}: animated=${f.animated} rigged=${f.rigged}`);
  }
  writeFileSync(REGISTRY, JSON.stringify(registry, null, 2) + '\n');
} finally {
  await server.close();
}
