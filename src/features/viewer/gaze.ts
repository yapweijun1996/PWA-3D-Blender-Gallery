import { Euler, MathUtils, Mesh, Quaternion, Vector2, Vector3, type Camera, type Object3D } from 'three';
import type { MotionPlayer } from './motion';

/** Apply a transient look over the current clip. Restore the rig before its next mixer evaluation. */
export function bindGaze(root: Object3D, player: MotionPlayer, canvas: HTMLCanvasElement, camera: Camera) {
  const spec = root.userData.gaze;
  const head = typeof spec?.head === 'string' ? root.getObjectByName(spec.head) : undefined;
  if (!head?.parent) return;
  const parent = head.parent;
  const eyes: Mesh[] = [];
  root.traverse(obj => {
    if (obj instanceof Mesh && obj.morphTargetDictionary?.LookX !== undefined &&
        obj.morphTargetDictionary.LookY !== undefined) eyes.push(obj);
  });
  const pointer = new Vector2();
  const aim = new Vector2();
  const look = new Vector2();
  const position = new Vector3();
  const base = new Quaternion();
  const basis = new Quaternion();
  const turn = new Quaternion();
  const angles = new Euler();
  let tracking = false;
  let posed = false;

  function clear() { tracking = false; }
  function move(e: PointerEvent) {
    if (e.pointerType !== 'mouse' || e.buttons) return clear();
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return clear();
    pointer.set((e.clientX - rect.left) * 2 / rect.width - 1, 1 - (e.clientY - rect.top) * 2 / rect.height);
    tracking = true;
  }
  const listeners = new AbortController();
  const options = { signal: listeners.signal };
  canvas.addEventListener('pointermove', move, options);
  canvas.addEventListener('pointerleave', clear, options);
  canvas.addEventListener('pointerdown', clear, options);
  window.addEventListener('blur', clear, options);

  function pupils(x: number, y: number) {
    for (const eye of eyes) {
      const slots = eye.morphTargetDictionary!;
      const values = eye.morphTargetInfluences!;
      const open = 1 - (values[slots.Blink] ?? 0);
      values[slots.LookX] = x * open;
      values[slots.LookY] = y * open;
    }
  }
  return {
    pose(seconds: number) {
      if (!player.playing || spec.ignore?.includes(player.clips[player.index].name)) {
        look.set(0, 0);
        return;
      }
      aim.set(0, 0);
      if (tracking) {
        head.getWorldPosition(position).project(camera);
        aim.set(pointer.x - position.x, pointer.y - position.y - 0.12).multiplyScalar(1.4).clampScalar(-1, 1);
      }
      look.lerp(aim, 1 - Math.exp(-seconds * 9));
      if (look.lengthSq() < 1e-6) return;
      posed = true;
      base.copy(head.quaternion);
      // Convert camera-space yaw and pitch into the animated parent's local axes.
      parent.getWorldQuaternion(basis).invert();
      basis.multiply(camera.getWorldQuaternion(turn));
      angles.set(-look.y * MathUtils.degToRad(10), look.x * MathUtils.degToRad(19), 0, 'YXZ');
      turn.setFromEuler(angles).premultiply(basis).multiply(basis.invert());
      head.quaternion.premultiply(turn);
      pupils(look.x, look.y);
    },
    restore() {
      if (!posed) return;
      head.quaternion.copy(base);
      pupils(0, 0);
      posed = false;
    },
    reset() { clear(); look.set(0, 0); },
    dispose() { listeners.abort(); },
  };
}
