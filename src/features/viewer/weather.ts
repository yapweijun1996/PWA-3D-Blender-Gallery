import {
  BufferGeometry, CanvasTexture, DoubleSide, Float32BufferAttribute, Group, LinearFilter,
  LineBasicMaterial, LineSegments, Mesh, MeshBasicMaterial, SRGBColorSpace, Vector3,
} from 'three';
import { sweepAt } from './wipers';

type Blade = { samples: Vector3[]; trace(sweep: number, points: Vector3[]): void };

function streaks(root: Group, count: number, opacity: number) {
  const geometry = new BufferGeometry();
  const positions = new Float32BufferAttribute(new Float32Array(count * 6), 3);
  geometry.setAttribute('position', positions);
  const lines = new LineSegments(geometry, new LineBasicMaterial({
    color: 0xcdeaff, transparent: true, depthWrite: false, opacity,
  }));
  lines.visible = false;
  lines.frustumCulled = false;
  root.add(lines);
  return { lines, positions };
}

function shower(root: Group) {
  const count = 1450;
  const { lines, positions } = streaks(root, count, .36);
  const drops = Array.from({ length: count }, () =>
    new Vector3(Math.random() * 16 - 8, Math.random() * 7, Math.random() * 24 - 10));
  return (dt: number, speed: number, rain: boolean) => {
    lines.visible = rain;
    if (!rain) return;
    let i = 0;
    for (const d of drops) {
      d.y = (d.y + 7 - (dt * 8) % 7) % 7;
      d.z = (d.z + 34 - (speed * dt) % 24) % 24 - 10;
      d.x = (d.x + 24 + dt * .65) % 16 - 8;
      // Keep the cabin free of airborne rain, including the ends of the streaks.
      if (d.y < 1.53 && Math.abs(d.x) < .9 && Math.abs(d.z) < 2.5) continue;
      positions.setXYZ(i++, d.x, d.y, d.z);
      positions.setXYZ(i++, d.x - .011, d.y + .135, d.z + speed * .017);
    }
    lines.geometry.setDrawRange(0, i);
    positions.needsUpdate = true;
  };
}

function bead() {
  const stamp = document.createElement('canvas');
  stamp.width = stamp.height = 32;
  const c = stamp.getContext('2d')!;
  const g = c.createLinearGradient(0, 2, 0, 30);
  g.addColorStop(0, '#09243cc9');
  g.addColorStop(.5, '#608da645');
  g.addColorStop(.85, '#d1f2ffd4');
  g.addColorStop(1, '#f8fdff');
  c.fillStyle = g;
  c.beginPath();
  c.arc(16, 16, 14, 0, Math.PI * 2);
  c.fill();
  c.fillStyle = '#fff';
  c.beginPath();
  c.ellipse(11, 10, 4, 2.5, -.55, 0, 2 * Math.PI);
  c.fill();
  return stamp;
}

export function createWeather(root: Group, pane: Mesh, normal: Vector3, blades: Blade[]) {
  const canvas = document.createElement('canvas');
  const w = canvas.width = 768;
  const h = canvas.height = 384;
  const ctx = canvas.getContext('2d')!;
  const stamp = bead();
  const map = new CanvasTexture(canvas);
  map.colorSpace = SRGBColorSpace;
  map.generateMipmaps = false;
  map.minFilter = LinearFilter;
  // Project the glass and the moving blade centres into the same car-local plane.
  const up = new Vector3(0, normal.z, -normal.y);
  const x = (p: Vector3) => (p.x + .68) * w / 1.36;
  const y = (p: Vector3) => (.56 - p.dot(up)) * h / .78;
  const geometry = pane.geometry.clone();
  const positions = geometry.getAttribute('position');
  const uv = new Float32BufferAttribute(new Float32Array(positions.count * 2), 2);
  const point = new Vector3();
  for (let i = 0; i < positions.count; i++) {
    point.fromBufferAttribute(positions, i);
    uv.setXY(i, x(point) / w, 1 - y(point) / h);
  }
  geometry.setAttribute('uv', uv);
  const film = new Mesh(geometry, new MeshBasicMaterial({
    map, transparent: true, alphaTest: .035, depthWrite: false, side: DoubleSide, toneMapped: false,
  }));
  film.renderOrder = 2;
  root.add(film);

  function splash(px: number, py: number, size: number) {
    ctx.drawImage(stamp, px - size / 2, py - size / 2, size, size * 1.18);
  }
  const tracks = blades.map(blade => {
    const path = blade.samples.map(() => new Vector3());
    const aim: Vector3[] = [];
    for (const sweep of [.55, .65, .75, .85, .95]) {
      const arc = blade.samples.map(() => new Vector3());
      blade.trace(sweep, arc);
      aim.push(...arc.slice(9, 18));
    }
    return { blade, path, aim };
  });
  function wipe(start: number, end: number) {
    ctx.globalCompositeOperation = 'destination-out';
    ctx.fillStyle = ctx.strokeStyle = '#000';
    ctx.lineWidth = 5;
    ctx.lineJoin = 'round';
    for (const { blade, path } of tracks) {
      blade.trace(sweepAt(start), path);
      // Subdivide long frames and split at reversals so the tips leave no gaps.
      for (let a = start; a < Math.min(end, start + 1);) {
        const b = Math.min(end, a + 1 / 48, (Math.floor(a * 2) + 1) / 2);
        ctx.beginPath();
        for (const p of path) ctx.lineTo(x(p), y(p));
        blade.trace(sweepAt(b), path);
        for (let i = path.length - 1; i >= 0; i--) ctx.lineTo(x(path[i]), y(path[i]));
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        a = b;
      }
    }
    ctx.globalCompositeOperation = 'source-over';
  }

  const rainField = shower(root);
  const jets = streaks(root, 180, .76);
  const nozzles = ['Washer_jet', 'Washer_jet001'].map(name => root.getObjectByName(name));
  const from = new Vector3();
  function spray(duration: number) {
    jets.lines.visible = duration > 0;
    if (!duration) return;
    let index = 0;
    nozzles.forEach((nozzle, side) => {
      if (!(nozzle instanceof Mesh)) return;
      nozzle.geometry.computeBoundingBox();
      const bounds = nozzle.geometry.boundingBox;
      bounds.getCenter(from);
      from.y = bounds.max.y;
      nozzle.updateWorldMatrix(true, false);
      root.worldToLocal(nozzle.localToWorld(from));
      const { aim } = tracks[side];
      for (let i = 0; i < 90; i++) {
        const target = i % 3 ? aim[Math.floor(Math.random() * aim.length)] : aim[Math.floor(aim.length / 2)];
        const t = (i + Math.random()) / 90;
        for (const f of [t, Math.min(1, t + .024)]) {
          point.lerpVectors(from, target, f);
          point.y += .26 * f * (1 - f);
          jets.positions.setXYZ(index++, point.x, point.y, point.z);
        }
      }
      for (let j = 0; j < Math.ceil(620 * duration); j++) {
        const p = aim[Math.floor(Math.random() * aim.length)];
        splash(x(p) + Math.random() * 40 - 20, y(p) + Math.random() * 40 - 20, 2 + Math.random() * 6);
      }
    });
    jets.lines.geometry.setDrawRange(0, index);
    jets.positions.needsUpdate = true;
  }

  let dryIn = 0;
  let fadeTime = 0;
  return {
    update(dt: number, speed: number, rain: boolean, duration: number, start: number, end: number) {
      rainField(dt, speed, rain);
      if (!rain && !duration && !dryIn) return false;
      dryIn = rain || duration ? 5 : Math.max(0, dryIn - dt);
      film.visible = dryIn > 0;
      // Larger fade steps avoid accumulating rounded 8-bit alpha on long runs.
      fadeTime += dt;
      if (fadeTime >= .1) {
        ctx.globalCompositeOperation = 'destination-out';
        ctx.fillStyle = 'rgba(0,0,0,' + (1 - Math.exp(-fadeTime)) + ')';
        ctx.fillRect(0, 0, w, h);
        ctx.globalCompositeOperation = 'source-over';
        fadeTime = 0;
      }
      if (!dryIn) ctx.clearRect(0, 0, w, h);
      if (rain) {
        const count = Math.floor((1050 + Math.abs(speed) * 28) * dt + Math.random());
        for (let i = 0; i < count; i++) splash(Math.random() * w, Math.random() * h, 2 + 5 * Math.random() ** 2);
      }
      spray(duration);
      if (end > start) wipe(start, end);
      map.needsUpdate = true;
      return dryIn > 0;
    },
  };
}
