import { Mesh, PlaneGeometry, ShaderMaterial, Vector3, type Camera, type Object3D } from 'three';
import { addJoystick } from './joystick';
import type { MotionPlayer } from './motion';

// Move the shadow receiver and lighting with the actor. World-space lines stay fixed underfoot.
function groundGrid(height: number) {
  const grid = new Mesh(new PlaneGeometry(4, 4), new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    vertexShader: `
      varying vec2 local, world;
      void main() {
        local = position.xy;
        vec4 p = modelMatrix * vec4(position, 1.);
        world = p.xz;
        gl_Position = projectionMatrix * viewMatrix * p;
      }`,
    fragmentShader: `
      varying vec2 local, world;
      void main() {
        vec2 q = world * 6.;
        vec2 a = abs(fract(q - .5) - .5) / fwidth(q);
        float line = 1. - min(min(a.x, a.y), 1.);
        float fade = 1. - smoothstep(.15, 1.42, length(local));
        gl_FragColor = vec4(.3, .26, .18, line * .105 * fade);
      }`,
  }));
  grid.renderOrder = -1;
  grid.rotation.x = -Math.PI / 2;
  grid.position.y = height - 0.001;
  return grid;
}

export function bindMovement(root: Object3D, player: MotionPlayer, canvas: HTMLCanvasElement,
  camera: Camera, studio: Object3D, changed: () => void) {
  const { movement, shadowFloor } = root.userData;
  if (!movement || !player.focus || !Number.isFinite(shadowFloor)) return;
  const [idle, walk, run] = [movement.idle, movement.walk, movement.run]
    .map(name => player.clips.findIndex(clip => clip.name === name));
  if (Math.min(idle, walk, run) < 0) return;

  const grid = groundGrid(shadowFloor);
  studio.add(grid);
  const pivot = player.focus.getWorldPosition(new Vector3());
  pivot.y = 0;
  const forward = new Vector3();
  const direction = new Vector3();
  const keys = new Set<string>();
  let x = 0, z = 0, speed = 0;

  function update(fast: boolean, stickX?: number, stickZ?: number) {
    x = stickX ?? (Number(keys.has('KeyD')) - Number(keys.has('KeyA')));
    z = stickZ ?? (Number(keys.has('KeyW')) - Number(keys.has('KeyS')));
    // Speeds reflect the distance the supporting foot travels in each in-place clip.
    const next = x || z ? (fast ? 1.82 : 0.52) : 0;
    if (speed === next) return;
    speed = next;
    player.select(speed ? (fast ? run : walk) : idle);
    changed();
  }
  function stop() {
    keys.clear();
    releaseStick?.();
    update(false);
  }
  function key(event: KeyboardEvent) {
    const down = event.type === 'keydown';
    if (event.repeat || (down && (event.metaKey || event.altKey || event.ctrlKey))) return;
    if (event.key === 'Escape') return stop();
    if (/^Key[WASD]$/.test(event.code)) {
      event.preventDefault();
      if (down) keys.add(event.code);
      else keys.delete(event.code);
    } else if (event.key !== 'Shift' || !keys.size) return;
    update(event.shiftKey);
  }
  const listeners = new AbortController();
  const options = { signal: listeners.signal };
  const releaseStick = canvas.parentElement && addJoystick(canvas.parentElement, (x, z, fast) => {
    keys.clear();
    update(fast, x, z);
  }, listeners.signal);
  canvas.addEventListener('pointerdown', () => canvas.focus({ preventScroll: true }), options);
  canvas.addEventListener('keydown', key, options);
  canvas.addEventListener('keyup', key, options);
  canvas.addEventListener('blur', stop, options);
  window.addEventListener('blur', stop, options);
  document.addEventListener('visibilitychange', stop, options);

  return {
    get active() { return speed > 0; },
    stop,
    reset() {
      stop();
      root.rotation.y = 0;
      root.position.setScalar(0);
      studio.position.setScalar(0);
    },
    advance(seconds: number) {
      if (!speed || !player.playing) return;
      camera.getWorldDirection(forward);
      direction.set(forward.x * z - forward.z * x, 0, forward.z * z + forward.x * x).normalize();
      const turn = Math.atan2(direction.x, direction.z) - root.rotation.y;
      root.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * (1 - Math.exp(-17 * seconds));
      studio.position.addScaledVector(direction, speed * seconds);
      root.position.copy(pivot).applyQuaternion(root.quaternion).negate().add(pivot).add(studio.position);
    },
    dispose() {
      listeners.abort();
      grid.removeFromParent();
      grid.geometry.dispose();
      grid.material.dispose();
    },
  };
}
