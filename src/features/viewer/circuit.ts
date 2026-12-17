import {
  AdditiveBlending,
  BoxGeometry,
  CanvasTexture,
  Color,
  ConeGeometry,
  CylinderGeometry,
  Group,
  InstancedMesh,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  Object3D,
  PlaneGeometry,
  SRGBColorSpace,
} from 'three';
import { HALF_WIDTH, STRAIGHT, TRACK_RADIUS } from './drive';

export function paintTexture(size: number, draw: (ctx: CanvasRenderingContext2D) => void) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  draw(c.getContext('2d')!);
  const texture = new CanvasTexture(c);
  texture.colorSpace = SRGBColorSpace;
  return texture;
}

/** The road drawing and the physics share a capsule centreline. Canvas down is world +Z. */
export function circuit(title = 'SAGA   /   1985') {
  const group = new Group();
  const r = TRACK_RADIUS,
    s = STRAIGHT,
    w = HALF_WIDTH;
  const ground = paintTexture(2048, (c) => {
    c.fillStyle = '#689263';
    c.fillRect(0, 0, 2048, 2048);
    c.translate(1024, 1024);
    c.scale(8, 8);
    function loop(radius: number, width: number, color: string, dash: number[] = []) {
      c.beginPath();
      c.arc(0, -s, radius, Math.PI, Math.PI * 2);
      c.arc(0, s, radius, 0, Math.PI);
      c.closePath();
      c.setLineDash(dash);
      c.strokeStyle = color;
      c.lineWidth = width;
      c.stroke();
    }
    loop(r, 2 * w + 6, '#b3b392');
    loop(r, 2 * w + 2, '#f4eee1');
    loop(r, 2 * w + 2, '#d73331', [2.5, 2.5]);
    loop(r, 2 * w, '#454955');
    for (const side of [-1, 1]) {
      loop(r + side * (w - 0.4), 0.23, '#fffbe4');
      loop(r + side * 2.9, 0.17, '#f4f0db', [3.2, 4.8]);
    }
    for (let j = 0; j < 2; j++)
      for (let i = 0; i < 32; i++) {
        c.fillStyle = (i + j) % 2 ? '#fff' : '#171926';
        c.fillRect(-r - w + i * 0.5, 29 + j * 0.5, 0.5, 0.5);
      }
    c.fillStyle = '#101f3538';
    c.beginPath();
    c.moveTo(-r - 9, 27);
    c.lineTo(-r + 9, 27);
    c.lineTo(-r + 10, 28);
    c.lineTo(-r - 8, 28);
    c.fill();
    // Fine deterministic grain breaks up the broad asphalt and grass surfaces.
    const data = c.getImageData(0, 0, 2048, 2048);
    for (let i = 0; i < data.data.length; i += 4) {
      let hash = Math.imul(i / 4, 0x45d9f3b);
      hash = Math.imul(hash ^ (hash >>> 16), 0x45d9f3b);
      const n = ((hash >>> 24) - 128) / 19;
      for (let j = 0; j < 3; j++) data.data[i + j] += n;
    }
    c.putImageData(data, 0, 0);
  });
  ground.anisotropy = 8;
  const road = new Mesh(new PlaneGeometry(256, 256), new MeshBasicMaterial({ map: ground }));
  road.rotation.x = -Math.PI / 2;
  road.position.set(r, -0.012, 0);
  group.add(road);
  const sky = paintTexture(256, (c) => {
    const grad = c.createLinearGradient(0, 0, 0, 256);
    grad.addColorStop(0, '#315f9f');
    grad.addColorStop(0.32, '#91c8ed');
    grad.addColorStop(0.6, '#ffebcc');
    grad.addColorStop(1, '#96b59f');
    c.fillStyle = grad;
    c.fillRect(0, 0, 256, 256);
  });
  const dummy = new Object3D();
  function batch(geometry: BoxGeometry | ConeGeometry | CylinderGeometry, capacity: number) {
    const mesh = new InstancedMesh(geometry, new MeshStandardMaterial({ roughness: 1 }), capacity);
    mesh.count = 0;
    group.add(mesh);
    return (
      color: number,
      x: number,
      y: number,
      z: number,
      a: number,
      b: number,
      d: number,
      angle = 0,
      tilt = 0,
    ) => {
      dummy.position.set(x, y, z);
      dummy.rotation.set(0, angle, tilt, 'YXZ');
      dummy.scale.set(a, b, d);
      dummy.updateMatrix();
      mesh.setMatrixAt(mesh.count, dummy.matrix);
      mesh.setColorAt(mesh.count++, new Color(color));
    };
  }
  const slab = batch(new BoxGeometry(), 600);
  const hill = batch(new ConeGeometry(1, 1, 8), 80);
  const trunk = batch(new CylinderGeometry(0.65, 1, 1, 7), 120);
  const canopy = batch(new ConeGeometry(1, 1, 7), 250);
  const frond = batch(new ConeGeometry(1, 1, 5), 1000);
  for (let i = 0; i < 64; i++) {
    const t = (i * Math.PI) / 32;
    const height = 8 + 13 * Math.sin(i * 13) ** 2;
    hill(i % 2 ? 0x426589 : 0x42766b, r + 124 * Math.cos(t), -6, 134 * Math.sin(t), 53, height * 2, 48, t);
  }
  function palm(x: number, z: number, i: number) {
    const h = 5 + 2 * Math.sin(i * 17) ** 2;
    trunk(0x805844, x, h / 2, z, 0.18, h, 0.18);
    for (let k = 0; k < 8; k++) {
      const angle = (k * Math.PI) / 4 + i;
      const reach = k % 2 ? 1.45 : 1.1;
      frond(
        k % 2 ? 0x1e664b : 0x478543,
        x + reach * Math.cos(angle),
        h + (k % 2 ? -0.19 : 0.5),
        z - reach * Math.sin(angle),
        0.25,
        reach * 2.7,
        0.6,
        angle,
        k % 2 ? -1.73 : -1.1,
      );
    }
  }
  for (const sign of [-1, 1]) {
    const radius = r + sign * (w + 4);
    for (const end of [-1, 1]) {
      for (let i = 0; i < 26; i++) {
        const z = -s + (i + 0.5) * 4;
        slab(i % 4 < 2 ? 0xe8ebea : 0x148a88, r + end * radius, 0.39, z, 0.48, 0.81, 4);
        if (i % 3 === 0) palm(r + end * (radius + sign * 4), z, i);
      }
      for (let i = 0; i < 32; i++) {
        const a = ((i + 0.5) * Math.PI) / 32;
        const x = Math.cos(a),
          z = end * Math.sin(a);
        slab(
          i % 4 < 2 ? 0xe8ebea : 0xd6463c,
          r + radius * x,
          0.39,
          end * s + radius * z,
          0.48,
          0.81,
          radius * 0.101,
          -end * a,
        );
        if (i % 3 === 0) palm(r + (radius + sign * 6) * x, end * s + (radius + sign * 6) * z, i);
      }
    }
  }
  for (let i = 0; i < 210; i++) {
    const a = i * 2.4;
    const x = r + (69 + Math.sin(i * 7) * 10) * Math.cos(a),
      z = (119 + Math.cos(i * 7) * 6) * Math.sin(a);
    canopy(i % 2 ? 0x2c6552 : 0x427e55, x, 1, z, 5, 6 + Math.sin(i * 17) * 4, 5, a);
  }
  const sign = paintTexture(512, (c) => {
    c.fillStyle = '#083a44';
    c.fillRect(0, 0, 512, 512);
    c.fillStyle = '#ffffff';
    c.font = 'italic 900 54px sans-serif';
    c.textAlign = 'center';
    c.fillText(title, 256, 99);
    c.fillStyle = '#ef5746';
    c.fillRect(0, 137, 512, 16);
  });
  sign.repeat.y = 0.3;
  sign.offset.y = 0.7;
  const board = new Mesh(new PlaneGeometry(18, 1.8), new MeshBasicMaterial({ map: sign }));
  board.position.set(0, 5.9, 29.5);
  board.rotation.y = Math.PI;
  group.add(board);
  for (const side of [-1, 1]) slab(0x204355, 9 * side, 3.4, 29.7, 0.46, 6.8, 0.56);
  const nightSky = paintTexture(512, (c) => {
    const gradient = c.createLinearGradient(0, 0, 0, 512);
    gradient.addColorStop(0, '#04091c');
    gradient.addColorStop(0.36, '#152d58');
    gradient.addColorStop(0.56, '#724860');
    gradient.addColorStop(1, '#10192d');
    c.fillStyle = gradient;
    c.fillRect(0, 0, 512, 512);
    c.fillStyle = '#c7deff88';
    for (let i = 1; i <= 112; i++) {
      const hash = Math.imul(i ^ 0x732d, 0x45d9f3b);
      const star = Math.imul(hash ^ (hash >>> 16), 0x45d9f3b);
      c.fillRect(star & 511, (star >>> 12) % 220, 1, 1);
    }
  });
  const halo = paintTexture(128, (c) => {
    const glow = c.createRadialGradient(64, 64, 0, 64, 64, 64);
    glow.addColorStop(0, '#fff7d8');
    glow.addColorStop(0.35, '#ffc88d88');
    glow.addColorStop(1, '#ffc88d00');
    c.fillStyle = glow;
    c.fillRect(0, 0, 128, 128);
  });
  // Batch the sodium lamps and their pools of light into two draw calls.
  const bulbs = new InstancedMesh(new BoxGeometry(0.84, 0.14, 0.38),
    new MeshBasicMaterial({ color: 0xffe5a5 }), 40);
  const pools = new InstancedMesh(new PlaneGeometry(20, 19), new MeshBasicMaterial({
    map: halo, transparent: true, depthWrite: false, blending: AdditiveBlending, opacity: 0.18,
  }), bulbs.count);
  let index = 0;
  function lamp(x: number, z: number, a: number) {
    const dx = Math.cos(a), dz = Math.sin(a);
    slab(0x718299, x, 3.5, z, 0.15, 7, 0.15);
    slab(0x718299, x - dx * 1.6, 7, z - dz * 1.6, 3.36, 0.18, 0.17, -a);
    dummy.scale.setScalar(1);
    dummy.position.set(x - dx * 3, 6.84, z - dz * 3);
    dummy.rotation.set(0, -a, 0);
    dummy.updateMatrix();
    bulbs.setMatrixAt(index, dummy.matrix);
    dummy.position.set(x - dx * 6.5, -0.008, z - dz * 6.5);
    dummy.rotation.set(-Math.PI / 2, 0, 0);
    dummy.updateMatrix();
    pools.setMatrixAt(index++, dummy.matrix);
  }
  for (const end of [-1, 1]) {
    const radius = r + w + 3;
    for (let i = 0; i < 6; i++) lamp(r + end * radius, s * (2 * i - 5) / 6, end > 0 ? 0 : Math.PI);
    for (let i = 0; i < 8; i++) {
      const a = end * Math.PI * (i + 0.5) / 8;
      lamp(r + radius * Math.cos(a), end * s + radius * Math.sin(a), a);
    }
  }
  pools.count = bulbs.count = index;
  group.add(bulbs, pools);
  return {
    group, sky, nightSky,
    lighting(night: boolean) {
      road.material.color.setHex(night ? 0x6076a3 : 0xffffff);
      pools.visible = bulbs.visible = night;
    },
  };
}
