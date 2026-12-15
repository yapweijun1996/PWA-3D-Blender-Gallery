import { readFileSync } from 'node:fs';
import { Group, Mesh, MeshStandardMaterial, PerspectiveCamera, Scene, Sprite, Texture, type WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { expect, it, vi } from 'vitest';
import { Drive } from '../src/features/viewer/drive';
import { driveScene } from '../src/features/viewer/drive-scene';

vi.mock('../src/features/viewer/circuit', () => ({
  paintTexture: () => new Texture(),
  circuit: () => ({ group: new Group(), sky: new Texture() }),
}));

it('keeps Saga flares in front of the bumper and hides the far end as the car turns', () => {
  const scene = new Scene();
  const car = new Group();
  scene.add(car);
  const camera = new PerspectiveCamera();
  const drive = new Drive(() => {});
  const road = driveScene(car, scene, drive, camera);
  drive.toggle('head');
  drive.toggle('stop');
  camera.position.set(0, 1, 5);
  camera.updateMatrixWorld();
  for (const yaw of [0, Math.PI / 2, Math.PI]) {
    drive.car.yaw = yaw;
    road.render(1);
    scene.updateMatrixWorld();
    const lit = car.children.filter((o): o is Sprite => o instanceof Sprite && o.visible);
    expect(lit).toHaveLength(4);
    for (const lamp of lit) {
      lamp.onBeforeRender({} as WebGLRenderer, scene, camera, lamp.geometry, lamp.material, car);
      expect(lamp.material.depthTest).toBe(false);
      const facing = yaw === 0 ? lamp.position.z > 0 : yaw === Math.PI && lamp.position.z < 0;
      expect(lamp.material.opacity > 0).toBe(facing);
    }
  }
});

it('drives the exported needles and dashboard lights independently of the horn and trim', async () => {
  const bytes = readFileSync('public/models/proton-saga-1985-coachwork.glb');
  vi.stubGlobal('self', globalThis);
  vi.stubGlobal('createImageBitmap', async () => ({}));
  try {
    const car = (await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, '')).scene;
    const drive = new Drive(() => {});
    const road = driveScene(car, new Scene(), drive, new PerspectiveCamera());
    const speed = car.getObjectByName('Speed_needle')!;
    const tach = car.getObjectByName('Tach_needle')!;
    const lamp = (name: string) => {
      const led = car.getObjectByName('Tell_' + name);
      if (!(led instanceof Mesh && led.material instanceof MeshStandardMaterial)) throw Error(name);
      return led.material.emissiveIntensity;
    };
    drive.toggle('head');
    drive.toggle('left');
    road.render(1);
    expect(lamp('left')).toBeGreaterThan(0);
    expect(lamp('right')).toBe(0);
    expect(lamp('head')).toBeGreaterThan(0);
    expect(lamp('fog')).toBe(0);
    expect(tach.rotation.z).toBe(0);
    drive.step(0.5);
    road.render(1);
    expect(lamp('left')).toBe(0);
    drive.toggle('hazard');
    drive.toggle('fog');
    drive.active = true;
    drive.car.rpm = 4000;
    drive.car.speed = 12.5;
    road.render(1);
    expect(lamp('left')).toBeGreaterThan(0);
    expect(lamp('right')).toBeGreaterThan(0);
    expect(lamp('fog')).toBeGreaterThan(0);
    expect(speed.rotation.z).toBeCloseTo(Math.PI / 3);
    expect(tach.rotation.z).toBeCloseTo(2 * Math.PI / 3);
    expect(speed.position.x).toBeCloseTo(-0.239, 3);
    expect(car.getObjectByName('Steering_crest')!.parent).toBe(car.getObjectByName('Steering_rim')!.parent);
  } finally {
    vi.unstubAllGlobals();
  }
});
