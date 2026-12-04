import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import type { Plugin } from 'vite';

/** Substitute the template placeholders. Throws if a placeholder is missing or left behind. */
export function renderServiceWorker(template: string, buildId: string, precache: string[]): string {
  const out = template
    .replace('const BUILD_ID = __BUILD_ID__;', () => `const BUILD_ID = ${JSON.stringify(buildId)};`)
    .replace('const PRECACHE = __PRECACHE__;', () => `const PRECACHE = ${JSON.stringify(precache)};`);
  if (/__BUILD_ID__|__PRECACHE__/.test(out)) throw new Error('service worker placeholders were not substituted');
  return out;
}

/**
 * Emits release.json (build ID + registry digest) and sw.js (versioned cache,
 * precache list from the real bundle). The service worker never calls
 * skipWaiting on its own: activation happens only after the user clicks Update.
 */
export function releasePlugin(buildId: string, version: string): Plugin {
  const registryPath = resolve('public/catalog/registry.json');
  return {
    name: 'p3bg-release',
    apply: 'build',
    generateBundle(_opts, bundle) {
      const registryBytes = readFileSync(registryPath);
      const registryDigest = createHash('sha256').update(registryBytes).digest('hex');
      this.emitFile({
        type: 'asset',
        fileName: 'release.json',
        source: JSON.stringify({ version, buildId, schemaVersion: 1, registryDigest }, null, 2),
      });
      const precache = [
        './',
        'index.html',
        'manifest.webmanifest',
        'icons/icon-192.png',
        'icons/icon-512.png',
        // Same URLs (with the build token) the app requests, so the first offline visit has a catalog.
        `catalog/registry.json?v=${encodeURIComponent(buildId)}`,
        `release.json?v=${encodeURIComponent(buildId)}`,
        // Lazily loaded chunks (the three.js viewer) are NOT precached: they are stored on first use instead,
        // so installing the app never downloads the 3D engine.
        ...Object.entries(bundle)
          .filter(([f, o]) => !f.endsWith('.map') && f !== 'release.json' && !(o.type === 'chunk' && o.isDynamicEntry))
          .map(([f]) => f),
      ];
      const template = readFileSync(resolve('src/app/pwa/sw-template.js'), 'utf8');
      const source = renderServiceWorker(template, buildId, [...new Set(precache)]);
      this.emitFile({ type: 'asset', fileName: 'sw.js', source });
    },
  };
}
