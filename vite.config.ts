import { readFileSync } from 'node:fs';
import { defineConfig } from 'vitest/config';
import { releasePlugin } from './scripts/release-plugin';

// package.json `version` is the single hand-edited version (MAJOR.MINOR.PATCH).
const VERSION: string = JSON.parse(readFileSync('package.json', 'utf8')).version;
const BASE = '/PWA-3D-Blender-Gallery/';
const BUILD_ID = (process.env.GITHUB_SHA ?? 'local').slice(0, 7) + '-' + Date.now().toString(36);

export default defineConfig({
  base: BASE,
  define: { __BUILD_ID__: JSON.stringify(BUILD_ID), __APP_VERSION__: JSON.stringify(VERSION) },
  plugins: [releasePlugin(BUILD_ID, VERSION)],
  // three.js is a lazy chunk (~650 kB, loaded only when the user opens a 3D view), so the size warning is expected.
  build: { target: 'es2022', sourcemap: false, chunkSizeWarningLimit: 700 },
  test: { include: ['tests/**/*.test.ts'], environment: 'node' },
});
