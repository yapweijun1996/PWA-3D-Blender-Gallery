/**
 * Structural validation of a GLB before it is handed to any decoder.
 * Pure function: only looks at bytes. Rejects anything that could pull in external resources
 * or needs decoders we do not ship (Draco, Basis).
 */
export type GlbRejection =
  | 'too-small'
  | 'bad-magic'
  | 'bad-version'
  | 'length-mismatch'
  | 'bad-json-chunk'
  | 'bad-json'
  | 'external-uri'
  | 'unsupported-extension'
  | 'over-limit';

export type GlbCheck = { ok: true } | { ok: false; reason: GlbRejection; detail?: string };

/** Extensions supported by the gallery's local loader. Anything else in extensionsRequired is refused. */
export const ALLOWED_REQUIRED_EXTENSIONS: ReadonlySet<string> = new Set([
  'KHR_materials_unlit',
  'KHR_texture_transform',
  'KHR_materials_emissive_strength',
  'KHR_mesh_quantization',
  'EXT_meshopt_compression',
  // WebP textures are decoded by the browser itself (no extra decoder code), supported natively by GLTFLoader.
  'EXT_texture_webp',
]);

export const GLB_LIMITS = {
  maxNodes: 10_000,
  maxAccessors: 20_000,
  maxImages: 32,
  maxMeshes: 5_000,
  /** Sum of accessor element counts: a coarse pre-decode bound on allocation. */
  maxAccessorElements: 8_000_000,
} as const;

const MAGIC = 0x46546c67; // 'glTF'
const CHUNK_JSON = 0x4e4f534a; // 'JSON'

const arr = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);

/** Facts derived from the GLB JSON chunk. The registry mirrors these; tests keep them in sync. */
export interface GlbFacts {
  animated: boolean;
  rigged: boolean;
}

/** Call only on bytes that already passed validateGlb. */
function header(bytes: ArrayBuffer): Record<string, unknown> {
  const jsonLen = new DataView(bytes).getUint32(12, true);
  return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(new Uint8Array(bytes, 20, jsonLen)));
}

export function requiresMeshopt(bytes: ArrayBuffer): boolean {
  return arr(header(bytes).extensionsRequired).includes('EXT_meshopt_compression');
}

export function inspectGlb(bytes: ArrayBuffer): GlbFacts {
  const json = header(bytes);
  return { animated: arr(json.animations).length > 0, rigged: arr(json.skins).length > 0 };
}

export function validateGlb(bytes: ArrayBuffer): GlbCheck {
  if (bytes.byteLength < 20) return { ok: false, reason: 'too-small' };
  const dv = new DataView(bytes);
  if (dv.getUint32(0, true) !== MAGIC) return { ok: false, reason: 'bad-magic' };
  if (dv.getUint32(4, true) !== 2) return { ok: false, reason: 'bad-version' };
  if (dv.getUint32(8, true) !== bytes.byteLength) return { ok: false, reason: 'length-mismatch' };
  const jsonLen = dv.getUint32(12, true);
  if (dv.getUint32(16, true) !== CHUNK_JSON || 20 + jsonLen > bytes.byteLength) return { ok: false, reason: 'bad-json-chunk' };

  let json: Record<string, unknown>;
  try {
    const parsed: unknown = header(bytes);
    if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) return { ok: false, reason: 'bad-json' };
    json = parsed as Record<string, unknown>;
  } catch {
    return { ok: false, reason: 'bad-json' };
  }

  const asset = json.asset as { version?: unknown } | undefined;
  if (typeof asset?.version !== 'string' || !asset.version.startsWith('2')) return { ok: false, reason: 'bad-version' };

  // Self-contained only: no buffer or image may reference a URI (external or data:).
  for (const b of arr(json.buffers)) if ((b as { uri?: unknown })?.uri !== undefined) return { ok: false, reason: 'external-uri', detail: 'buffers' };
  for (const i of arr(json.images)) if ((i as { uri?: unknown })?.uri !== undefined) return { ok: false, reason: 'external-uri', detail: 'images' };

  for (const ext of arr(json.extensionsRequired)) {
    if (typeof ext !== 'string' || !ALLOWED_REQUIRED_EXTENSIONS.has(ext)) return { ok: false, reason: 'unsupported-extension', detail: String(ext) };
  }

  if (arr(json.nodes).length > GLB_LIMITS.maxNodes || arr(json.meshes).length > GLB_LIMITS.maxMeshes || arr(json.accessors).length > GLB_LIMITS.maxAccessors || arr(json.images).length > GLB_LIMITS.maxImages) {
    return { ok: false, reason: 'over-limit' };
  }
  // The encoded file size does not bound the memory allocated by the decoder.
  // Support only self-contained, unfiltered index sequences and vertex streams.
  if (arr(json.extensionsRequired).includes('EXT_meshopt_compression')) {
    let decodedBytes = 0;
    const binBytes = bytes.byteLength - 28 - jsonLen;
    for (const item of arr(json.bufferViews)) {
      const view = item as { byteLength?: number; extensions?: Record<string, unknown> };
      const ext = view?.extensions?.EXT_meshopt_compression;
      if (view?.extensions?.KHR_meshopt_compression) return { ok: false, reason: 'unsupported-extension' };
      if (!ext) continue;
      const { count, byteStride, byteOffset = 0, byteLength, buffer, mode, filter } = ext as Record<string, unknown>;
      const validStride = mode === 'INDICES' ? byteStride === 2 : mode === 'ATTRIBUTES' && (byteStride === 4 || byteStride === 8 || byteStride === 12);
      if (!validStride || filter !== undefined || buffer !== 0 ||
          typeof count !== 'number' || !Number.isSafeInteger(count) || count <= 0 ||
          typeof byteStride !== 'number' || count * byteStride !== view.byteLength ||
          typeof byteOffset !== 'number' || !Number.isSafeInteger(byteOffset) || byteOffset < 0 ||
          typeof byteLength !== 'number' || !Number.isSafeInteger(byteLength) || byteLength <= 0 ||
          byteOffset + byteLength > binBytes) {
        return { ok: false, reason: 'bad-json', detail: 'meshopt view' };
      }
      decodedBytes += view.byteLength;
      if (decodedBytes > 25 * 1024 * 1024) return { ok: false, reason: 'over-limit', detail: 'meshopt bytes' };
    }
  }
  let elements = 0;
  for (const a of arr(json.accessors)) {
    const c = (a as { count?: unknown })?.count;
    if (typeof c !== 'number' || !Number.isFinite(c) || c < 0) return { ok: false, reason: 'bad-json', detail: 'accessor count' };
    elements += c;
    if (elements > GLB_LIMITS.maxAccessorElements) return { ok: false, reason: 'over-limit' };
  }
  return { ok: true };
}
