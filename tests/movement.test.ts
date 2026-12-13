import { AnimationClip, Group, Object3D, PerspectiveCamera } from 'three';
import { afterEach, expect, it, vi } from 'vitest';
import { MotionPlayer } from '../src/features/viewer/motion';
import { bindMovement } from '../src/features/viewer/movement';

afterEach(() => vi.unstubAllGlobals());

function setup() {
  vi.stubGlobal('window', new EventTarget());
  vi.stubGlobal('document', new EventTarget());
  const canvas = new EventTarget() as HTMLCanvasElement;
  const camera = new PerspectiveCamera();
  const studio = new Group();
  const root = new Group();
  const hips = new Object3D();
  hips.name = 'Hips';
  hips.position.z = 0.2;
  root.add(hips);
  root.userData = { followNode: hips.name, movement: { idle: 'rest', walk: 'step', run: 'sprint' }, shadowFloor: 0 };
  const player = new MotionPlayer(root, ['rest', 'step', 'sprint'].map(name => new AnimationClip(name, 1, [])));
  const movement = bindMovement(root, player, canvas, camera, studio, vi.fn())!;
  function key(code: string, down = true, shiftKey = false) {
    const event = new Event(down ? 'keydown' : 'keyup', { cancelable: true });
    canvas.dispatchEvent(Object.assign(event, { code, key: code === 'ShiftLeft' ? 'Shift' : code, shiftKey }));
  }
  return { studio, root, camera, player, movement, key };
}

it('moves relative to the camera, normalizes diagonals and stops on opposite keys', () => {
  const { studio, camera, player, movement, key } = setup();
  key('KeyW');
  movement.advance(1);
  const step = studio.position.length();
  expect(step).toBeGreaterThan(0);
  expect(studio.position.z).toBeCloseTo(-step);
  expect(player.index).toBe(1);
  const start = studio.position.clone();
  key('KeyD');
  movement.advance(1);
  expect(studio.position.distanceTo(start)).toBeCloseTo(step);
  expect(studio.position.x).toBeGreaterThan(0);
  key('KeyD', false);
  key('KeyS');
  expect(player.index).toBe(0);
  expect(movement.active).toBe(false);
  key('KeyS', false);
  key('ShiftLeft', true, true);
  expect(player.index).toBe(2);
  camera.rotation.y = Math.PI / 2;
  start.copy(studio.position);
  movement.advance(1);
  expect(studio.position.x).toBeLessThan(start.x - step);
  expect(studio.position.z).toBeCloseTo(start.z);
  movement.dispose();
  player.dispose();
});

it('clears held keys on blur, restores the origin and unregisters controls on disposal', () => {
  const { studio, root, movement, player, key } = setup();
  key('KeyA');
  movement.advance(1);
  const start = studio.position.clone();
  window.dispatchEvent(new Event('blur'));
  movement.advance(1);
  expect(studio.position.equals(start)).toBe(true);
  expect(player.index).toBe(0);
  movement.reset();
  expect(studio.position.length()).toBe(0);
  expect(root.position.length()).toBe(0);
  expect(root.rotation.y).toBe(0);
  movement.dispose();
  key('KeyW');
  expect(movement.active).toBe(false);
  expect(studio.children).toHaveLength(0);
  player.dispose();
});
