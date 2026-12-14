import { readFileSync } from 'node:fs';
import { Group, Mesh, Raycaster, Vector3 } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { describe, expect, it, vi } from 'vitest';
import { Drive } from '../src/features/viewer/drive';
import { bindWipers } from '../src/features/viewer/wipers';

async function saga() {
  const bytes = readFileSync('public/models/proton-saga-1985-coachwork.glb');
  vi.stubGlobal('self', globalThis);
  vi.stubGlobal('createImageBitmap', async () => ({}));
  try {
    return (await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, '')).scene;
  } finally {
    vi.unstubAllGlobals();
  }
}

describe('Saga wipers', () => {
  it('does not enable a partial or unrelated rig', async () => {
    expect(bindWipers(new Group())).toBeUndefined();
    const car = await saga();
    car.getObjectByName('Blade_yoke003')!.removeFromParent();
    expect(bindWipers(car)).toBeUndefined();
  });

  it('sweeps both blades across the curved pane without crossing the frame or each other', async () => {
    const car = await saga();
    const rig = bindWipers(car)!;
    rig.enabled = true;
    const pane = car.getObjectByName('Windshield_glass')!;
    const blades = ['Wiper_blade', 'Wiper_blade001'].map(name => car.getObjectByName(name) as Mesh);
    const normal = new Vector3(0, .83, .55).normalize();
    const ray = new Raycaster();
    ray.ray.direction.copy(normal).negate();
    const point = new Vector3();
    for (let step = 0; step <= 12; step++) {
      rig.step(step ? .75 / 12 : 0);
      car.updateMatrixWorld(true);
      const spans = blades.map(blade => {
        const positions = blade.geometry.getAttribute('position');
        const distances = [];
        const xs = [];
        for (let i = 0; i < positions.count; i++) {
          point.fromBufferAttribute(positions, i).applyMatrix4(blade.matrixWorld);
          xs.push(point.x);
          ray.ray.origin.copy(point).addScaledVector(normal, .18);
          distances.push(ray.intersectObject(pane, false)[0]?.distance - .18);
        }
        // Include the thickness and slight compression of the parked rubber.
        expect(Math.min(...distances)).toBeGreaterThan(-.002);
        expect(Math.max(...distances)).toBeLessThan(.012);
        return { min: Math.min(...xs), max: Math.max(...xs) };
      });
      expect(spans[0].max).toBeLessThan(spans[1].min);
    }
    expect(blades[0].quaternion.angleTo(blades[1].quaternion)).toBeGreaterThan(.5);
    expect(rig.sweep).toBeCloseTo(1);
  });

  it('shares the cycle across modes, completes the return and releases the render loop', async () => {
    const car = await saga();
    const parts = car.children.filter((m): m is Mesh => m instanceof Mesh && /^(Wiper_|Blade_|Coupler_)/.test(m.name));
    const initial = parts.map(m => m.geometry.getAttribute('position').array.slice());
    const wake = vi.fn();
    const drive = new Drive(wake, bindWipers(car));
    expect(drive.step(0)).toBe(false);
    drive.toggleWipers();
    expect(wake).toHaveBeenCalledOnce();
    expect(drive.step(0)).toBe(true);
    drive.step(.375);
    drive.active = true;
    drive.reset();
    car.rotation.y = 1;
    car.position.z = 12;
    car.updateMatrixWorld(true);
    drive.toggleWipers();
    expect(drive.step(.375)).toBe(true);
    expect(drive.wipers!.sweep).toBeCloseTo(1);
    for (const m of parts) {
      expect(m.quaternion.w === 1).toBe(m.name.startsWith('Wiper_pivot'));
    }
    drive.toggleWipers();
    drive.step(.375);
    expect(drive.wipers!.sweep).toBeCloseTo(.5);
    drive.toggleWipers();
    expect(drive.step(.5)).toBe(false);
    expect(drive.step(1)).toBe(false);
    parts.forEach((m, i) => {
      expect(m.position.length() === 0).toBe(!m.name.startsWith('Wiper_pivot'));
      expect(m.quaternion.w).toBe(1);
      expect(m.geometry.getAttribute('position').array).toEqual(initial[i]);
    });
  });
});
