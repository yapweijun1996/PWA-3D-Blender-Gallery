/**
 * Dev-only page driven by scripts/make-thumbnails.mjs (headless Chrome --dump-dom).
 * Renders one registry model with the real viewer engine and writes a JPEG data URL into #thumb-out.
 * It is not part of the production build (vite only bundles index.html).
 */
import type { ModelRecord } from '../src/domain/catalog/types';
import { fetchVerifiedAsset } from '../src/features/viewer/loader';
import { createThreeEngine } from '../src/features/viewer/three-engine';

const W = 640;
const H = 480;
const out = document.getElementById('thumb-out')!;
const done = (text: string) => {
  out.textContent = text;
};

async function main() {
  const base = import.meta.env.BASE_URL;
  const id = new URLSearchParams(location.search).get('id');
  const registry = (await (await fetch(`${base}catalog/registry.json`)).json()) as { models: ModelRecord[] };
  const m = registry.models.find((x) => x.id === id);
  if (!m?.asset) throw new Error(`no asset for ${id}`);

  const host = document.getElementById('host') as HTMLElement;
  const engine = createThreeEngine({ host, onContextLost: () => done('ERR:context lost') });
  const buffer = await fetchVerifiedAsset(`${base}${m.asset.path}`, m.asset);
  const handle = await engine.decode(buffer);
  await engine.present(handle); // renders synchronously

  // Unified studio backdrop behind the transparent WebGL canvas, so every thumbnail shares one look.
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d')!;
  const bg = g.createRadialGradient(W / 2, H * 0.45, 40, W / 2, H * 0.5, W * 0.75);
  bg.addColorStop(0, '#dfe6ee');
  bg.addColorStop(1, '#a9b6c4');
  g.fillStyle = bg;
  g.fillRect(0, 0, W, H);
  g.drawImage(host.querySelector('canvas')!, 0, 0, W, H);
  done(c.toDataURL('image/jpeg', 0.85));
}

main().catch((e) => done(`ERR:${e instanceof Error ? e.message : String(e)}`));
