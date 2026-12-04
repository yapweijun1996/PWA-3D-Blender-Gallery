// Generates simple cube icons (no dependencies). Output is committed; run `npm run icons` to regenerate.
import { deflateSync } from 'node:zlib';
import { writeFileSync, mkdirSync } from 'node:fs';

const crcTable = new Uint32Array(256).map((_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});
const crc = (buf) => {
  let c = 0xffffffff;
  for (const b of buf) c = crcTable[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
};
const chunk = (type, data) => {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type), data]);
  const c = Buffer.alloc(4);
  c.writeUInt32BE(crc(td));
  return Buffer.concat([len, td, c]);
};
const png = (size, pixel) => {
  const raw = Buffer.alloc((size * 4 + 1) * size);
  for (let y = 0; y < size; y++) {
    raw[y * (size * 4 + 1)] = 0;
    for (let x = 0; x < size; x++) {
      const [r, g, b, a] = pixel(x / size, y / size);
      raw.set([r, g, b, a], y * (size * 4 + 1) + 1 + x * 4);
    }
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(size, 0);
  ihdr.writeUInt32BE(size, 4);
  ihdr.set([8, 6, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
};

// Isometric cube: hexagon split into three faces. `scale` shrinks the glyph (maskable safe zone).
const inTri = (p, a, b, c) => {
  const s = (p1, p2, p3) => (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1]);
  const d1 = s(p, a, b), d2 = s(p, b, c), d3 = s(p, c, a);
  return !((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0));
};
const cube = (scale, roundedBg) => (u, v) => {
  const bg = [15, 118, 110, 255];
  if (roundedBg) {
    const r = 0.18, cx = Math.min(Math.max(u, r), 1 - r), cy = Math.min(Math.max(v, r), 1 - r);
    if ((u - cx) ** 2 + (v - cy) ** 2 > r * r) return [0, 0, 0, 0];
  }
  const x = (u - 0.5) / scale, y = (v - 0.5) / scale;
  const k = 0.3;
  const top = [[0, -k], [k * 0.866, -k / 2], [0, 0], [-k * 0.866, -k / 2]];
  const left = [[-k * 0.866, -k / 2], [0, 0], [0, k], [-k * 0.866, k / 2]];
  const right = [[0, 0], [k * 0.866, -k / 2], [k * 0.866, k / 2], [0, k]];
  const inQuad = (q) => inTri([x, y], q[0], q[1], q[2]) || inTri([x, y], q[0], q[2], q[3]);
  if (inQuad(top)) return [255, 255, 255, 255];
  if (inQuad(left)) return [204, 251, 241, 255];
  if (inQuad(right)) return [153, 246, 228, 255];
  return bg;
};

mkdirSync('public/icons', { recursive: true });
writeFileSync('public/icons/icon-192.png', png(192, cube(1, true)));
writeFileSync('public/icons/icon-512.png', png(512, cube(1, true)));
writeFileSync('public/icons/icon-maskable-512.png', png(512, cube(0.75, false)));
console.log('icons written');
