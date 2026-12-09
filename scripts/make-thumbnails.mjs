// Generates public/thumbnails/<asset>.jpg (640x480, 4:3) for every registry model that has a GLB asset.
// Uses the real viewer engine in headless Chrome (software WebGL), so no extra dependencies.
//   node scripts/make-thumbnails.mjs            only models without a thumbnail; updates registry.json
//   node scripts/make-thumbnails.mjs --force    regenerate (still never touches a model that has a non-generated thumbnail)
//   node scripts/make-thumbnails.mjs MDL-S0009  only these ids
// Chrome: set CHROME_PATH or use the default macOS/Linux locations.
// Node 22+ drives Chrome over the DevTools protocol and waits until the page has really finished (heavy, textured
// models decode their images asynchronously, which Chrome's virtual-time --dump-dom does not wait for).
// Older Node falls back to --dump-dom.
import { execFile, spawn } from 'node:child_process';
import { promisify } from 'node:util';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { setTimeout as sleep } from 'node:timers/promises';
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

const CHROME_FLAGS = ['--headless=new', '--no-sandbox', '--disable-extensions', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--hide-scrollbars', '--window-size=700,540'];

/** Fallback: one-shot --dump-dom. Returns the text of #thumb-out ('' when the page had not finished). */
async function viaDumpDom(url, profile) {
  const { stdout } = await run(chrome, [...CHROME_FLAGS, `--user-data-dir=${profile}`, `--virtual-time-budget=${BUDGET_MS}`, '--dump-dom', url], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, timeout: BUDGET_MS * 4 });
  return /<pre id="thumb-out"[^>]*>([^<]*)<\/pre>/.exec(stdout)?.[1] ?? '';
}

/** DevTools protocol: open the page, poll #thumb-out until the page reports a result, then close Chrome. */
async function viaDevTools(url, profile) {
  const proc = spawn(chrome, [...CHROME_FLAGS, `--user-data-dir=${profile}`, '--remote-debugging-port=0', 'about:blank'], { stdio: 'ignore' });
  let ws;
  try {
    const portFile = join(profile, 'DevToolsActivePort');
    const deadline = Date.now() + 15000;
    while (!existsSync(portFile)) {
      if (Date.now() > deadline || proc.exitCode !== null) throw new Error('Chrome did not start');
      await sleep(100);
    }
    const port = readFileSync(portFile, 'utf8').split('\n')[0];
    const target = await (await fetch(`http://127.0.0.1:${port}/json/new?${url}`, { method: 'PUT' })).json();
    ws = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = () => reject(new Error('DevTools socket failed')); });
    let nextId = 0;
    const pending = new Map();
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      pending.get(msg.id)?.(msg);
      pending.delete(msg.id);
    };
    const evaluate = (expression) => new Promise((resolve) => {
      const id = ++nextId;
      pending.set(id, resolve);
      ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression } }));
    });
    const end = Date.now() + BUDGET_MS;
    while (Date.now() < end) {
      const r = await evaluate("document.getElementById('thumb-out')?.textContent ?? ''");
      const text = r.result?.result?.value ?? '';
      if (text) return text; // data URL on success, 'ERR:...' on failure
      await sleep(500);
    }
    return '';
  } finally {
    ws?.close();
    proc.kill();
    await new Promise((resolve) => { if (proc.exitCode !== null) resolve(); else proc.once('exit', resolve); });
  }
}

const server = await createServer({ server: { port: 5199, strictPort: false }, logLevel: 'error' });
await server.listen();
const origin = server.resolvedUrls.local[0]; // already includes the base path
mkdirSync('public/thumbnails', { recursive: true });
let failed = 0;

try {
  for (const m of targets) {
    const url = `${origin}tools/thumb.html?id=${encodeURIComponent(m.id)}`;
    let text = '';
    const dir = mkdtempSync(join(tmpdir(), 'p3bg-thumb-')); // a fresh profile per model: DevToolsActivePort must not be stale
    try {
      text = await (typeof WebSocket === 'function' ? viaDevTools : viaDumpDom)(url, dir);
    } catch (e) {
      // A crashed/hung Chrome for one model must not lose the whole run.
      failed++;
      console.error(`FAIL ${m.id}: ${String(e.message).split('\n')[0].slice(0, 120)}`);
      continue;
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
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
}

writeFileSync(REGISTRY, JSON.stringify(registry, null, 2) + '\n');
process.exit(failed ? 1 : 0);
