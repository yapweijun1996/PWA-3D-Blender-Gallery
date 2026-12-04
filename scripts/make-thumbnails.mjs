// Generates public/thumbnails/<asset>.jpg (640x480, 4:3) for every registry model that has a GLB asset.
// Uses the real viewer engine in headless Chrome (software WebGL), so no extra dependencies.
//   node scripts/make-thumbnails.mjs            only models without a thumbnail; updates registry.json
//   node scripts/make-thumbnails.mjs --force    regenerate (still never touches a model that has a non-generated thumbnail)
//   node scripts/make-thumbnails.mjs MDL-S0009  only these ids
// Chrome: set CHROME_PATH or use the default macOS/Linux locations.
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, join } from 'node:path';
import { createServer } from 'vite';

const REGISTRY = 'public/catalog/registry.json';
const CHROME_CANDIDATES = [
  process.env.CHROME_PATH,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].filter(Boolean);
const chrome = CHROME_CANDIDATES.find((p) => existsSync(p));
if (!chrome) throw new Error('Chrome not found. Set CHROME_PATH.');

const run = promisify(execFile); // must stay async: the Vite server shares this event loop and has to answer Chrome
// Heavy models (many triangles / big textures) can need more than the default under software GL: THUMB_BUDGET_MS=120000.
const BUDGET_MS = Number(process.env.THUMB_BUDGET_MS) || 30000;
const args = process.argv.slice(2);
const force = args.includes('--force');
const only = args.filter((a) => !a.startsWith('--'));

const registry = JSON.parse(readFileSync(REGISTRY, 'utf8'));
const generated = (m) => m.thumbnail === `thumbnails/${basename(m.asset.path, '.glb')}.jpg`;
const targets = registry.models.filter((m) => m.asset && (only.length ? only.includes(m.id) : !m.thumbnail || (force && generated(m))));
if (!targets.length) {
  console.log('Nothing to generate.');
  process.exit(0);
}

const server = await createServer({ server: { port: 5199, strictPort: false }, logLevel: 'error' });
await server.listen();
const origin = server.resolvedUrls.local[0]; // already includes the base path
const profile = mkdtempSync(join(tmpdir(), 'p3bg-thumb-'));
mkdirSync('public/thumbnails', { recursive: true });
let failed = 0;

try {
  for (const m of targets) {
    const url = `${origin}tools/thumb.html?id=${encodeURIComponent(m.id)}`;
    let dom = '';
    try {
      ({ stdout: dom } = await run(
      chrome,
      ['--headless=new', '--no-sandbox', '--disable-extensions', `--user-data-dir=${profile}`, '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--hide-scrollbars', '--window-size=700,540', `--virtual-time-budget=${BUDGET_MS}`, '--dump-dom', url],
      { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, timeout: BUDGET_MS * 4 },
      ));
    } catch (e) {
      // A crashed/hung Chrome for one model must not lose the whole run.
      failed++;
      console.error(`FAIL ${m.id}: ${String(e.message).split('\n')[0].slice(0, 120)}`);
      continue;
    }
    const text = /<pre id="thumb-out"[^>]*>([^<]*)<\/pre>/.exec(dom)?.[1] ?? '';
    const match = /^data:image\/jpeg;base64,([A-Za-z0-9+/=]+)$/.exec(text);
    if (!match) {
      failed++;
      console.error(`FAIL ${m.id}: ${text.slice(0, 120) || 'no output'}`);
      continue;
    }
    const rel = `thumbnails/${basename(m.asset.path, '.glb')}.jpg`;
    writeFileSync(join('public', rel), Buffer.from(match[1], 'base64'));
    m.thumbnail = rel;
    // Persist after every success so an interrupted run keeps its progress.
    writeFileSync(REGISTRY, JSON.stringify(registry, null, 2) + '\n');
    console.log(`ok   ${m.id} -> ${rel}`);
  }
} finally {
  await server.close();
  rmSync(profile, { recursive: true, force: true });
}

writeFileSync(REGISTRY, JSON.stringify(registry, null, 2) + '\n');
process.exit(failed ? 1 : 0);
