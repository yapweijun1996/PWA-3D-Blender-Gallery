// Generates the sample orientation-test model as a self-contained GLB (no dependencies).
// Up = +Y, front = +Z. Asymmetric on purpose: orange nose = front, long red arm = +X, green stub arm = -X.
// Output is deterministic; tests/sample-glb.test.ts checks the committed file against the registry.
import { createHash } from 'node:crypto';
import { mkdirSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const FACES = [
  { n: [1, 0, 0], u: [0, 1, 0], v: [0, 0, 1] },
  { n: [-1, 0, 0], u: [0, 0, 1], v: [0, 1, 0] },
  { n: [0, 1, 0], u: [0, 0, 1], v: [1, 0, 0] },
  { n: [0, -1, 0], u: [1, 0, 0], v: [0, 0, 1] },
  { n: [0, 0, 1], u: [1, 0, 0], v: [0, 1, 0] },
  { n: [0, 0, -1], u: [0, 1, 0], v: [1, 0, 0] },
];

function box([cx, cy, cz], [hx, hy, hz]) {
  const h = [hx, hy, hz], c = [cx, cy, cz];
  const pos = [], nor = [], idx = [];
  FACES.forEach((f, fi) => {
    const axis = (vec) => vec.findIndex((x) => x !== 0);
    for (const [su, sv] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      const p = [0, 1, 2].map((i) => c[i] + f.n[i] * h[i] + su * f.u[i] * h[axis(f.u)] * Math.abs(f.u[i]) + sv * f.v[i] * h[axis(f.v)] * Math.abs(f.v[i]));
      pos.push(...p);
      nor.push(...f.n);
    }
    const b = fi * 4;
    idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
  });
  return { pos, nor, idx };
}

const PARTS = [
  { name: 'body', color: [0.16, 0.36, 0.78, 1], c: [0, 0, 0], h: [0.5, 0.6, 0.3] },
  { name: 'head', color: [0.92, 0.92, 0.92, 1], c: [0, 0.95, 0], h: [0.3, 0.3, 0.3] },
  { name: 'nose-front', color: [0.95, 0.5, 0.1, 1], c: [0, 0.95, 0.4], h: [0.1, 0.1, 0.1] },
  { name: 'arm-long-plus-x', color: [0.8, 0.15, 0.15, 1], c: [1.05, 0.2, 0], h: [0.55, 0.12, 0.12] },
  { name: 'arm-short-minus-x', color: [0.15, 0.65, 0.3, 1], c: [-0.7, 0.2, 0], h: [0.2, 0.12, 0.12] },
];

export function buildSampleGlb() {
  const chunks = [];
  const bufferViews = [], accessors = [], primitives = [], materials = [];
  let offset = 0;
  const addView = (data, target) => {
    const buf = Buffer.from(data.buffer, data.byteOffset, data.byteLength);
    bufferViews.push({ buffer: 0, byteOffset: offset, byteLength: buf.length, target });
    chunks.push(buf);
    offset += buf.length;
    return bufferViews.length - 1;
  };
  const minMax = (arr) => {
    const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < arr.length; i += 3) for (let k = 0; k < 3; k++) { min[k] = Math.min(min[k], arr[i + k]); max[k] = Math.max(max[k], arr[i + k]); }
    return { min, max };
  };
  let triangles = 0;
  PARTS.forEach((part, i) => {
    const g = box(part.c, part.h);
    const pos = new Float32Array(g.pos), nor = new Float32Array(g.nor), idx = new Uint16Array(g.idx);
    accessors.push({ bufferView: addView(pos, 34962), componentType: 5126, count: pos.length / 3, type: 'VEC3', ...minMax(g.pos) });
    const pa = accessors.length - 1;
    accessors.push({ bufferView: addView(nor, 34962), componentType: 5126, count: nor.length / 3, type: 'VEC3' });
    accessors.push({ bufferView: addView(idx, 34963), componentType: 5123, count: idx.length, type: 'SCALAR' });
    materials.push({ name: part.name, pbrMetallicRoughness: { baseColorFactor: part.color, metallicFactor: 0.1, roughnessFactor: 0.7 } });
    primitives.push({ attributes: { POSITION: pa, NORMAL: pa + 1 }, indices: pa + 2, material: i });
    triangles += idx.length / 3;
  });
  const bin = Buffer.concat(chunks);
  const json = {
    asset: { version: '2.0', generator: 'p3bg make-sample-glb' },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes: [{ name: 'orientation-test', mesh: 0 }],
    meshes: [{ name: 'orientation-test', primitives }],
    materials, accessors, bufferViews,
    buffers: [{ byteLength: bin.length }],
  };
  let jsonBuf = Buffer.from(JSON.stringify(json), 'utf8');
  jsonBuf = Buffer.concat([jsonBuf, Buffer.alloc((4 - (jsonBuf.length % 4)) % 4, 0x20)]);
  const binPad = Buffer.concat([bin, Buffer.alloc((4 - (bin.length % 4)) % 4, 0)]);
  const total = 12 + 8 + jsonBuf.length + 8 + binPad.length;
  const header = Buffer.alloc(12);
  header.writeUInt32LE(0x46546c67, 0); // 'glTF'
  header.writeUInt32LE(2, 4);
  header.writeUInt32LE(total, 8);
  const ch = (len, type) => { const b = Buffer.alloc(8); b.writeUInt32LE(len, 0); b.writeUInt32LE(type, 4); return b; };
  const glb = Buffer.concat([header, ch(jsonBuf.length, 0x4e4f534a), jsonBuf, ch(binPad.length, 0x004e4942), binPad]);
  return { glb, triangles };
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const { glb, triangles } = buildSampleGlb();
  mkdirSync('public/models', { recursive: true });
  writeFileSync('public/models/sample-orientation-test.glb', glb);
  console.log(JSON.stringify({ bytes: glb.length, triangles, sha256: createHash('sha256').update(glb).digest('hex') }));
}
