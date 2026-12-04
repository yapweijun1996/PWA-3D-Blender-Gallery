import type { ModelRecord } from './types';
import { validateRegistry } from './validate';

export type CatalogErrorKind = 'network' | 'integrity' | 'invalid';
export class CatalogError extends Error {
  constructor(public kind: CatalogErrorKind, message: string) {
    super(message);
  }
}

async function sha256Hex(bytes: ArrayBuffer): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/**
 * Load the catalog and verify it against the release manifest digest.
 * The same ?v= build token is used for both files so they are always a matching pair.
 */
export async function loadCatalog(base: string, buildId: string, signal?: AbortSignal): Promise<ModelRecord[]> {
  const v = encodeURIComponent(buildId);
  let registryBytes: ArrayBuffer;
  let release: { registryDigest?: unknown } | null = null;
  try {
    const [r, rel] = await Promise.all([
      fetch(`${base}catalog/registry.json?v=${v}`, { signal }),
      fetch(`${base}release.json?v=${v}`, { signal }),
    ]);
    if (!r.ok) throw new CatalogError('network', `registry ${r.status}`);
    registryBytes = await r.arrayBuffer();
    // `vite dev` has no release.json and answers with the SPA fallback (HTML, 200): treat that as "absent".
    const isJson = rel.ok && /json/i.test(rel.headers.get('content-type') ?? '');
    release = isJson ? ((await rel.json()) as { registryDigest?: unknown }) : null;
  } catch (e) {
    if (e instanceof CatalogError) throw e;
    throw new CatalogError('network', String(e));
  }

  if (release) {
    if (typeof release.registryDigest !== 'string' || !globalThis.crypto?.subtle) {
      throw new CatalogError('integrity', 'cannot verify catalog digest');
    }
    if ((await sha256Hex(registryBytes)) !== release.registryDigest) {
      throw new CatalogError('integrity', 'catalog digest mismatch');
    }
  } else if (import.meta.env.PROD) {
    throw new CatalogError('integrity', 'release manifest unavailable');
  }

  let json: unknown;
  try {
    json = JSON.parse(new TextDecoder().decode(registryBytes));
  } catch {
    throw new CatalogError('invalid', 'registry is not valid JSON');
  }
  const result = validateRegistry(json);
  if (!result.ok) throw new CatalogError('invalid', result.errors.slice(0, 3).join('; '));
  return result.registry.models;
}
