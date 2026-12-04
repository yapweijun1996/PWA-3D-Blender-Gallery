import { defineConfig } from 'vitest/config';
import { releasePlugin } from './scripts/release-plugin';

const BASE = '/PWA-3D-Blender-Gallery/';
const BUILD_ID = (process.env.GITHUB_SHA ?? 'local').slice(0, 7) + '-' + Date.now().toString(36);

export default defineConfig({
  base: BASE,
  define: { __BUILD_ID__: JSON.stringify(BUILD_ID) },
  plugins: [releasePlugin(BUILD_ID)],
  build: { target: 'es2022', sourcemap: false },
  test: { include: ['tests/**/*.test.ts'], environment: 'node' },
});
