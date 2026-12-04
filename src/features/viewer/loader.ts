import type { ModelAsset } from '../../domain/catalog/types';
import { MAX_GLB_BYTES } from '../../domain/catalog/types';
import { validateGlb, type GlbRejection } from './glb';

export type AssetErrorCode = 'network' | 'size' | 'integrity' | 'invalid' | 'unsupported' | 'aborted';

export class AssetError extends Error {
  constructor(public code: AssetErrorCode, message: string, public detail?: GlbRejection) {
    super(message);
  }
}

export interface FetchHooks {
  signal?: AbortSignal;
  onProgress?: (received: number, total: number) => void;
  onPhase?: (phase: 'verifying') => void;
}

export async function sha256Hex(bytes: ArrayBuffer): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/**
 * Download the asset, enforce size on DECODED bytes (Content-Length may describe compressed bytes),
 * verify SHA-256 against the registry, then validate the GLB structure.
 * The returned buffer is the only thing that may be decoded: callers never re-fetch by URL.
 */
export async function fetchVerifiedAsset(url: string, asset: ModelAsset, hooks: FetchHooks = {}): Promise<ArrayBuffer> {
  const { signal, onProgress, onPhase } = hooks;
  const limit = Math.min(asset.bytes, MAX_GLB_BYTES);
  let res: Response;
  try {
    res = await fetch(url, { signal, credentials: 'omit', cache: 'no-cache' });
  } catch (e) {
    if (signal?.aborted) throw new AssetError('aborted', 'aborted');
    throw new AssetError('network', String(e));
  }
  if (!res.ok) throw new AssetError('network', `HTTP ${res.status}`);

  const out = new Uint8Array(limit);
  let received = 0;
  try {
    if (res.body) {
      const reader = res.body.getReader();
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        received += value.byteLength;
        if (received > limit) {
          await reader.cancel().catch(() => undefined);
          throw new AssetError('size', 'asset larger than declared size');
        }
        out.set(value, received - value.byteLength);
        onProgress?.(received, asset.bytes);
      }
    } else {
      const buf = new Uint8Array(await res.arrayBuffer());
      if (buf.byteLength > limit) throw new AssetError('size', 'asset larger than declared size');
      out.set(buf);
      received = buf.byteLength;
    }
  } catch (e) {
    if (e instanceof AssetError) throw e;
    if (signal?.aborted) throw new AssetError('aborted', 'aborted');
    throw new AssetError('network', String(e));
  }
  if (received !== asset.bytes) throw new AssetError('size', 'asset size does not match registry');

  onPhase?.('verifying');
  if (!globalThis.crypto?.subtle) throw new AssetError('integrity', 'cannot verify digest in this context');
  const buffer = out.buffer.slice(0, received);
  if ((await sha256Hex(buffer)) !== asset.sha256) throw new AssetError('integrity', 'digest mismatch');
  if (signal?.aborted) throw new AssetError('aborted', 'aborted');

  const check = validateGlb(buffer);
  if (!check.ok) {
    throw new AssetError(check.reason === 'unsupported-extension' ? 'unsupported' : 'invalid', `glb rejected: ${check.reason}`, check.reason);
  }
  return buffer;
}
