import { Group, PerspectiveCamera, Scene, Sprite, Texture, type WebGLRenderer } from 'three';
import { expect, it, vi } from 'vitest';
import { Drive } from '../src/features/viewer/drive';
import { driveScene } from '../src/features/viewer/drive-scene';

vi.mock('../src/features/viewer/circuit', () => ({ paintTexture: () => new Texture() }));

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
