import { readFileSync } from 'node:fs';
import { Group, Line3, MathUtils, Mesh, Raycaster, Vector3 } from 'three';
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
    // Both arms must travel through a near-upright, coordinated stroke.
    for (const blade of blades) {
      expect(2 * Math.acos(blade.quaternion.w)).toBeGreaterThan(MathUtils.degToRad(75));
    }
    expect(blades[0].quaternion.angleTo(blades[1].quaternion)).toBeLessThan(MathUtils.degToRad(3));
    expect(rig.sweep).toBeCloseTo(1);
  });

  it('clears the driver\'s forward sight lines in the wet-glass projection', async () => {
    const car = await saga();
    expect.hasAssertions();
    const eye = new Vector3(-.303, 1.14, -.083); // Cabin camera in drive-scene
    const rig = bindWipers(car, (_root, pane, normal, [driver]) => {
      const points = [];
      for (const yaw of [-8, -4, 0, 4, 8]) {
        for (const pitch of [-9, -6, -3, 0, 2, 4]) {
          const direction = new Vector3(
            Math.tan(MathUtils.degToRad(yaw)), Math.tan(MathUtils.degToRad(pitch)), 1,
          ).normalize();
          const hit = new Raycaster(eye, direction).intersectObject(pane, false)[0];
          expect(hit).toBeDefined();
          points.push({ yaw, pitch, target: hit.point.projectOnPlane(normal), gap: Infinity });
        }
      }
      const path = driver.samples.map(() => new Vector3());
      const segment = new Line3();
      const nearest = new Vector3();
      for (let step = 0; step <= 240; step++) {
        driver.trace(step / 240, path);
        for (const p of path) p.projectOnPlane(normal);
        for (let i = 1; i < path.length; i++) {
          segment.set(path[i - 1], path[i]);
          for (const sample of points) {
            segment.closestPointToPoint(sample.target, true, nearest);
            sample.gap = Math.min(sample.gap, nearest.distanceTo(sample.target));
          }
        }
      }
      // The wet film erases a five-pixel stroke across a 1.36 m / 768 px projection.
      for (const { gap, yaw, pitch } of points) {
        expect(gap, `yaw ${yaw}, pitch ${pitch}`).toBeLessThan(2.5 * 1.36 / 768);
      }
      return { update: () => false };
    })!;
    rig.rain = true;
    rig.step(0);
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

  it('changes speed without a jump and keeps continuous wiping after a wash', async () => {
    const rig = bindWipers(await saga())!;
    const drive = new Drive(() => {}, rig);
    drive.toggleWipers();
    drive.step(.375);
    expect(rig.sweep).toBeCloseTo(.5);
    drive.weather('fast');
    drive.step(0);
    expect(rig.sweep).toBeCloseTo(.5);
    drive.step(.85 / 4);
    expect(rig.sweep).toBeCloseTo(1);
    drive.weather('wash');
    drive.step(.25);
    expect(rig.spraying).toBe(true);
    drive.step(2);
    expect(rig.washing).toBe(false);
    expect(rig.fast && rig.enabled).toBe(true);
    expect(drive.step(0)).toBe(true);
    drive.toggleWipers();
    expect(drive.step(.85)).toBe(false);
    expect(rig.sweep).toBe(0);
  });

  it('sprays first, then wipes twice, and allows interruption and replay', async () => {
    const rig = bindWipers(await saga())!;
    const drive = new Drive(() => {}, rig);
    drive.weather('wash');
    expect(drive.step(.2)).toBe(true);
    expect(rig.spraying).toBe(true);
    expect(rig.sweep).toBe(0);
    drive.step(.79);
    expect(rig.spraying).toBe(false);
    expect(rig.sweep).toBeCloseTo(1);
    expect(drive.step(1.5)).toBe(true);
    expect(rig.sweep).toBeCloseTo(1);
    expect(drive.step(.76)).toBe(false);
    expect(rig.washing).toBe(false);
    expect(rig.sweep).toBe(0);
    drive.weather('wash');
    drive.step(.4);
    drive.toggleWipers();
    expect(rig.washing || rig.spraying).toBe(false);
    expect(drive.step(1.5)).toBe(false);
    expect(rig.sweep).toBe(0);
  });

  it('lazily creates one wet surface and traces both blades through a wrap in phase', async () => {
    const update = vi.fn(() => false);
    const create = vi.fn(() => ({ update }));
    const rig = bindWipers(await saga(), create)!;
    const drive = new Drive(() => {}, rig);
    drive.toggleWipers();
    drive.step(1.35);
    expect(create).not.toHaveBeenCalled();
    drive.weather('rain');
    expect(drive.step(.3)).toBe(true);
    expect(create).toHaveBeenCalledOnce();
    expect(update).toHaveBeenLastCalledWith(.3, 0, true, 0, expect.closeTo(.9), expect.closeTo(1.1));
    drive.weather('rain');
    drive.toggleWipers();
    update.mockReturnValueOnce(true);
    expect(drive.step(1.5)).toBe(true);
    expect(drive.step(.1)).toBe(false);
    drive.weather('wash');
    drive.step(.2);
    expect(create).toHaveBeenCalledOnce();
    expect(update).toHaveBeenLastCalledWith(.2, 0, false, .2, 0, 0);
  });
});
