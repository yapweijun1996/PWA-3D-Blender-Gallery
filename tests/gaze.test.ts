import { AnimationClip, Group, Mesh, Object3D, PerspectiveCamera } from 'three';
import { afterEach, expect, it, vi } from 'vitest';
import { bindGaze } from '../src/features/viewer/gaze';
import { MotionPlayer } from '../src/features/viewer/motion';

afterEach(() => vi.unstubAllGlobals());

it('layers gaze over the authored pose, suppresses it during typing and releases listeners', () => {
  vi.stubGlobal('window', new EventTarget());
  const camera = new PerspectiveCamera();
  camera.position.z = 3;
  camera.updateMatrixWorld();
  const root = new Group();
  const head = new Object3D();
  head.name = 'Head';
  head.rotation.y = 0.1;
  const rest = head.quaternion.clone();
  const eye = new Mesh();
  eye.morphTargetDictionary = { Blink: 0, LookX: 1, LookY: 2 };
  eye.morphTargetInfluences = [0, 0, 0];
  root.add(head);
  head.add(eye);
  root.userData.gaze = { head: 'Head', ignore: ['laptop'] };
  const player = new MotionPlayer(root, ['talk', 'laptop'].map(name => new AnimationClip(name, 1, [])));
  const canvas = Object.assign(new EventTarget(), {
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }),
  }) as HTMLCanvasElement;
  const gaze = bindGaze(root, player, canvas, camera)!;
  const point = () => canvas.dispatchEvent(Object.assign(new Event('pointermove'), {
    pointerType: 'mouse', clientX: 90, clientY: 25, buttons: 0,
  }));
  player.select(0);
  point();
  gaze.pose(0.1);
  expect(head.rotation.y).toBeGreaterThan(0.1);
  expect(eye.morphTargetInfluences[1]).toBeGreaterThan(0);
  gaze.restore();
  expect(head.quaternion.equals(rest)).toBe(true);
  expect(eye.morphTargetInfluences).toEqual([0, 0, 0]);
  eye.morphTargetInfluences[0] = 1;
  gaze.pose(0.1);
  expect(eye.morphTargetInfluences[1]).toBe(0);
  gaze.restore();
  player.select(1);
  gaze.pose(0.1);
  expect(head.quaternion.equals(rest)).toBe(true);
  gaze.reset();
  gaze.dispose();
  player.select(0);
  point();
  gaze.pose(0.1);
  expect(head.quaternion.equals(rest)).toBe(true);
  player.dispose();
  eye.geometry.dispose();
});
