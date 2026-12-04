import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { renderServiceWorker } from '../scripts/release-plugin';

describe('service worker template', () => {
  const tpl = readFileSync('src/app/pwa/sw-template.js', 'utf8');
  it('substitutes build id and precache list and leaves no placeholders', () => {
    const out = renderServiceWorker(tpl, 'abc123', ['index.html', 'assets/a.js']);
    expect(out).toContain('const BUILD_ID = "abc123";');
    expect(out).toContain('const PRECACHE = ["index.html","assets/a.js"];');
    expect(out).not.toMatch(/__BUILD_ID__|__PRECACHE__/);
  });
  it('never activates on its own: skipWaiting only on user message', () => {
    const installBlock = tpl.slice(tpl.indexOf("addEventListener('install'"), tpl.indexOf("addEventListener('message'"));
    expect(installBlock).not.toMatch(/skipWaiting\(\)/);
    expect(tpl).toMatch(/SKIP_WAITING/);
  });
  it('produces valid JavaScript', () => {
    expect(() => new Function(renderServiceWorker(tpl, 'x', ['a']))).not.toThrow();
  });
});

describe('release identity', () => {
  it('ships the package.json version as the single version source', () => {
    const cfg = readFileSync('vite.config.ts', 'utf8');
    expect(cfg).toContain("JSON.parse(readFileSync('package.json'");
    expect(cfg).toContain('releasePlugin(BUILD_ID, VERSION)');
    expect(readFileSync('scripts/release-plugin.ts', 'utf8')).toContain('{ version, buildId');
  });
});
