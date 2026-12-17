import {
  Box3, Color, DirectionalLight, Group, HemisphereLight, Material, Mesh, PCFShadowMap, PlaneGeometry, PMREMGenerator,
  PerspectiveCamera, Scene, ShadowMaterial, SkinnedMesh, Spherical, Texture, Vector3,
  WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { parseGalleryGlb } from './parse-glb';
import { myviRig } from './myvi-setup';
import { disposeMirrorTarget } from './wing-mirrors';
import { createWeather } from './weather';
import { bindWipers } from './wipers';
import { Drive } from './drive';
import { driveScene } from './drive-scene';
import { vehicleMotion } from './vehicle';
import { bindGaze } from './gaze';
import { bindMovement } from './movement';
import { MotionPlayer, clipLabel } from './motion';
import type { Engine, MotionControls, VehicleControls } from './lifecycle';

/** Loaded lazily as its own chunk; nothing from three.js is imported by the gallery shell. */

export class BoundsError extends Error {
  override name = 'BoundsError';
}

const FOV = 40;
const FIT_MARGIN = 1.1; // 10% margin around the finite bounds
const PHI_EPS = 0.05;
const RESTORE_WAIT_MS = 2500;
/** Strength of the procedural studio reflections; the lights below stay the main source of shading. */
const ENV_INTENSITY = 0.7;

function disposeObject(root: Group): void {
  root.traverse((obj) => {
    const mesh = obj as Mesh;
    mesh.geometry?.dispose();
    disposeMirrorTarget(mesh);
    if (mesh instanceof SkinnedMesh) mesh.skeleton.dispose();
    const mats = Array.isArray(mesh.material) ? mesh.material : mesh.material ? [mesh.material] : [];
    for (const m of mats as Material[]) {
      for (const v of Object.values(m)) if (v instanceof Texture) v.dispose();
      m.dispose();
    }
  });
}

export interface ThreeEngineOptions {
  host: HTMLElement;
  onContextLost: () => void;
  onMotionChange?: () => void;
}

export function createThreeEngine({ host, onContextLost, onMotionChange }: ThreeEngineOptions): Engine<Group> {
  const renderer = new WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(new Color(0x000000), 0);
  const canvas = renderer.domElement;
  canvas.tabIndex = 0;
  canvas.style.cssText = 'display:block;width:100%;height:100%;';
  host.append(canvas);

  const scene = new Scene();
  // Procedural studio environment (no asset to fetch): gives glossy and metallic materials something to reflect.
  const pmrem = new PMREMGenerator(renderer);
  const envTexture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  pmrem.dispose();
  scene.environment = envTexture;
  scene.environmentIntensity = ENV_INTENSITY;
  const fill = new HemisphereLight(0xffffff, 0x666677, 1.6);
  scene.add(fill);
  const sun = new DirectionalLight(0xffffff, 2.2);
  sun.position.set(3, 5, 4);
  const studio = new Group();
  studio.add(sun, sun.target);
  scene.add(studio);
  let gaze: ReturnType<typeof bindGaze>;
  let movement: ReturnType<typeof bindMovement>;

  const camera = new PerspectiveCamera(FOV, 1, 0.01, 1000);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = false; // Static and paused models render on demand.
  controls.enabled = false;
  controls.enableZoom = false; // wheel zoom only while the canvas is focused, so page scroll is never hijacked
  canvas.style.touchAction = 'pan-y';

  let content: Group | null = null;
  let center = new Vector3();
  let radius = 1;
  let fitDistance = 3;
  let suspended = false;
  let destroyed = false;
  let raf = 0;
  let motion: ReturnType<typeof vehicleMotion>;
  let vehicle: VehicleControls | undefined;
  let cabin: PerspectiveCamera | undefined;
  let drive: Drive | undefined;
  let road: ReturnType<typeof driveScene> | undefined;
  let inside = false;
  let engaged = false;
  let lastFrame = 0;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');

  let player: MotionPlayer | undefined;
  let playback: MotionControls | undefined;
  let floor: Mesh<PlaneGeometry, ShadowMaterial> | undefined;
  const offset = new Vector3();
  const focus = new Vector3();

  function addShadowFloor(height: number) {
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = PCFShadowMap;
    scene.environmentIntensity = 0.16;
    sun.position.set(-2, 4, 2.5);
    sun.castShadow = true;
    const span = radius * 3;
    Object.assign(sun.shadow.camera, { left: -span, right: span, bottom: -span, top: span });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.bias = -0.0003;
    sun.shadow.radius = 4;
    floor = new Mesh(new PlaneGeometry(span * 4, span * 4), new ShadowMaterial({ opacity: 0.16 }));
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = height;
    floor.receiveShadow = true;
    studio.add(floor);
  }

  function bindMotion(root: Group, current: MotionPlayer): MotionControls {
    function changed() {
      lastFrame = 0;
      onMotionChange?.();
      requestRender();
    }
    gaze = bindGaze(root, current, canvas, camera);
    movement = bindMovement(root, current, canvas, camera, studio, changed);
    return {
      canMove: !!movement,
      labels: current.clips.map(c => clipLabel(c.name)),
      get index() { return current.index; },
      get playing() { return current.playing; },
      select(index) { movement?.stop(); current.select(index); changed(); },
      toggle() { movement?.stop(); current.toggle(); changed(); },
    };
  }

  const size = () => ({ w: Math.max(1, host.clientWidth), h: Math.max(1, host.clientHeight) });

  function renderNow(forcedSeconds?: number) {
    if (destroyed || suspended || renderer.getContext().isContextLost()) return;
    const now = performance.now();
    const seconds = forcedSeconds ?? (lastFrame ? Math.min((now - lastFrame) / 1000, 0.1) : 0);
    if (player?.playing) {
      const index = player.index;
      movement?.advance(seconds);
      player.advance(seconds);
      if (index !== player.index || !player.playing) onMotionChange?.();
    }
    if (player?.focus) {
      // Follow horizontal travel while keeping the floor level and preserving user pan.
      player.focus.getWorldPosition(focus);
      focus.y = center.y;
      focus.x = (focus.x + center.x + studio.position.x) / 2;
      focus.sub(center).sub(offset);
      controls.target.add(focus);
      camera.position.add(focus);
      offset.add(focus);
    }
    controls.update();
    const swinging = motion?.step(seconds, reduced.matches || drive?.active);
    const moving = drive?.step(seconds) || swinging || player?.playing;
    const startingDrive = drive?.active && !scene.fog;
    const view = road?.render(camera.aspect, canvas.clientHeight);
    if (drive) {
      const night = drive.active && drive.night;
      fill.intensity = night ? 0.32 : 1.6;
      sun.color.setHex(night ? 0xa5c7ff : 0xffffff);
      sun.intensity = night ? 0.54 : drive.wipers?.rain ? .95 : drive.active ? 1.7 : 2.2;
      scene.environmentIntensity = night ? 0.018 : drive.active ? 0.055 : ENV_INTENSITY;
      if (startingDrive) requestRender();
    }
    lastFrame = moving ? now : 0;
    if (moving) requestRender();
    gaze?.pose(seconds);
    const eye = view ?? (inside && cabin ? cabin : camera);
    road?.reflect(renderer, eye, drive?.active ? drive.camera === 'cabin' : inside);
    renderer.render(scene, eye);
    gaze?.restore();
  }
  function requestRender() {
    if (destroyed || suspended || raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      renderNow();
    });
  }
  function resize() {
    const { w, h } = size();
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    if (cabin) {
      cabin.aspect = camera.aspect;
      cabin.updateProjectionMatrix();
    }
    camera.updateProjectionMatrix();
  }
  function fit() {
    offset.set(0, 0, 0);
    const vHalf = (FOV * Math.PI) / 360;
    const hHalf = Math.atan(Math.tan(vHalf) * camera.aspect);
    fitDistance = Math.max(radius / Math.sin(vHalf), radius / Math.sin(hHalf)) * FIT_MARGIN;
    const dir = new Vector3(0.35, 0.25, 1);
    if (vehicle) {
      dir.set(0.84, 0.38, 1);
      fitDistance *= 0.68;
    }
    dir.normalize();
    camera.position.copy(center).addScaledVector(dir, fitDistance);
    camera.near = Math.max(fitDistance / 1000, 1e-4);
    camera.far = fitDistance + radius * 20;
    camera.updateProjectionMatrix();
    controls.target.copy(center);
    controls.minDistance = radius * 0.2;
    controls.maxDistance = fitDistance * 4;
    camera.lookAt(center);
    controls.update();
  }

  const ro = new ResizeObserver(() => {
    resize();
    requestRender();
  });
  ro.observe(host);
  resize();

  controls.addEventListener('change', requestRender);
  const onFocus = () => (controls.enableZoom = true);
  const onBlur = () => (controls.enableZoom = false);
  canvas.addEventListener('focus', onFocus);
  canvas.addEventListener('blur', onBlur);

  let restoreWaiter: (() => void) | null = null;
  const onLost = (e: Event) => {
    e.preventDefault();
    cancelAnimationFrame(raf);
    raf = 0;
    onContextLost();
  };
  const onRestored = () => {
    requestRender();
    restoreWaiter?.();
  };
  canvas.addEventListener('webglcontextlost', onLost);
  canvas.addEventListener('webglcontextrestored', onRestored);

  const hooks = window as Window & {
    render_game_to_text?: () => string;
    advanceTime?: (ms: number) => void;
  };
  function installTestHooks(state: Drive) {
    hooks.render_game_to_text = () => JSON.stringify({
      mode: state.active ? state.camera : 'showroom', axes: '+Z forward at start, +X left, metres',
      night: state.night, gear: state.gear, glance: state.glance,
      inspectingGear: state.inspectShift, lever: state.lever, manual: !!state.manualGear,
      ...state.car, kmh: state.kmh, lights: [...state.lights], braking: state.braking,
      rain: state.wipers?.rain, fast: state.wipers?.fast, washing: state.wipers?.washing,
      spraying: state.wipers?.spraying, wipers: state.wipers?.enabled, sweep: state.wipers?.sweep,
      pedals: [...state.held], blink: state.flash < .45 && state.signal,
    });
    hooks.advanceTime = ms => renderNow(ms / 1000);
  }
  const engine: Engine<Group> = {
    get vehicle() { return vehicle; },
    get motion() { return playback; },
    async decode(buffer) {
      const gltf = await parseGalleryGlb(buffer);
      const root = gltf.scene;
      root.animations = gltf.animations.filter(clip => Number.isFinite(clip.duration) && clip.duration > 0);
      const box = new Box3().setFromObject(root);
      const s = box.getSize(new Vector3());
      const finite = [box.min, box.max].every((v) => Number.isFinite(v.x + v.y + v.z));
      if (box.isEmpty() || !finite || Math.max(s.x, s.y, s.z) <= 1e-9) {
        disposeObject(root);
        throw new BoundsError('degenerate bounds');
      }
      if (destroyed) return root;
      const controlsForModel = vehicleMotion(root, gltf.animations);
      if (controlsForModel) {
        motion = controlsForModel;
        const view = root.getObjectByName('Cabin');
        if (view instanceof PerspectiveCamera) cabin = view;
        const myvi = myviRig(root);
        if (cabin && (myvi || root.getObjectByName('Sport_wheel_front_left'))) {
          drive = new Drive(
            requestRender, myvi ? undefined : bindWipers(root, createWeather), myvi?.wheelbase, myvi?.tyreRadius,
          );
          road = driveScene(root, scene, drive, cabin, myvi);
          if (import.meta.env.DEV) installTestHooks(drive);
        }
        const toggleWheels = controlsForModel.toggleWheels;
        vehicle = {
          drive,
          panels: motion.panels,
          isOpen: motion.isOpen,
          toggleWheels: (!drive || myvi) && toggleWheels ? () => {
            requestRender();
            return toggleWheels();
          } : undefined,
          setOpen(panel, value) {
            controlsForModel.setOpen(panel, value);
            requestRender();
          },
          cabin: cabin ? (value) => {
            inside = value;
            engine.setEngaged(engaged);
            requestRender();
          } : undefined,
        };
      }
      center = box.getCenter(new Vector3());
      radius = s.length() / 2;
      if (vehicle) center.y -= radius * 0.055;
      return root;
    },
    async present(handle) {
      if (destroyed) return;
      content = handle;
      scene.add(handle);
      if (!vehicle && handle.animations.length) {
        player = new MotionPlayer(handle, handle.animations);
        playback = bindMotion(handle, player);
        if (player.focus) {
          // Skinned bounds from the rest pose do not follow the walking character.
          handle.traverse(obj => {
            if (obj instanceof Mesh) {
              obj.frustumCulled = false;
              obj.castShadow = true;
            }
          });
          const posed = new Box3().setFromObject(handle, true);
          center = posed.getCenter(new Vector3());
          radius = posed.getSize(new Vector3()).length() / 2;
          if (Number.isFinite(handle.userData.shadowFloor)) addShadowFloor(handle.userData.shadowFloor);
          player.playing = !reduced.matches;
        }
      }
      resize();
      fit();
      renderNow();
    },
    disposeHandle(handle) {
      handle.removeFromParent();
      disposeObject(handle);
    },
    suspend() {
      suspended = true;
      lastFrame = 0;
      gaze?.reset();
      movement?.stop();
      cancelAnimationFrame(raf);
      raf = 0;
    },
    resume() {
      suspended = false;
      lastFrame = 0;
      resize();
      requestRender();
    },
    async restoreContext() {
      const wait = () =>
        new Promise<boolean>((resolve) => {
          const t = setTimeout(() => { restoreWaiter = null; resolve(false); }, RESTORE_WAIT_MS);
          restoreWaiter = () => { clearTimeout(t); restoreWaiter = null; resolve(true); };
        });
      if (!renderer.getContext().isContextLost()) return true;
      if (await wait()) return true;
      try { renderer.forceContextRestore(); } catch { /* not restorable */ }
      return wait();
    },
    rotate(dTheta, dPhi) {
      const off = camera.position.clone().sub(controls.target);
      const sph = new Spherical().setFromVector3(off);
      sph.theta += dTheta;
      sph.phi = Math.min(Math.PI - PHI_EPS, Math.max(PHI_EPS, sph.phi + dPhi));
      camera.position.copy(controls.target).add(off.setFromSpherical(sph));
      camera.lookAt(controls.target);
      requestRender();
    },
    pan(fx, fy) {
      const dist = camera.position.distanceTo(controls.target);
      const viewH = 2 * dist * Math.tan((FOV * Math.PI) / 360);
      const right = new Vector3().setFromMatrixColumn(camera.matrix, 0);
      const up = new Vector3().setFromMatrixColumn(camera.matrix, 1);
      const move = right.multiplyScalar(fx * viewH * camera.aspect).add(up.multiplyScalar(fy * viewH));
      camera.position.add(move);
      controls.target.add(move);
      requestRender();
    },
    zoom(factor) {
      const off = camera.position.clone().sub(controls.target);
      const d = Math.min(controls.maxDistance, Math.max(controls.minDistance, off.length() / factor));
      camera.position.copy(controls.target).add(off.setLength(d));
      requestRender();
    },
    reset() {
      gaze?.reset();
      movement?.reset();
      fit();
      requestRender();
    },
    setEngaged(on) {
      engaged = on;
      controls.enabled = on && !inside;
      canvas.style.touchAction = controls.enabled ? 'none' : 'pan-y';
    },
    destroy() {
      if (destroyed) return;
      destroyed = true;
      cancelAnimationFrame(raf);
      ro.disconnect();
      canvas.removeEventListener('focus', onFocus);
      canvas.removeEventListener('blur', onBlur);
      canvas.removeEventListener('webglcontextlost', onLost);
      canvas.removeEventListener('webglcontextrestored', onRestored);
      restoreWaiter?.();
      if (drive && import.meta.env.DEV) {
        delete hooks.advanceTime;
        delete hooks.render_game_to_text;
      }
      road?.dispose();
      motion?.dispose();
      controls.dispose();
      gaze?.dispose();
      movement?.dispose();
      player?.dispose();
      player = undefined;
      playback = undefined;
      if (content) {
        scene.remove(content);
        disposeObject(content);
        content = null;
      }
      floor?.geometry.dispose();
      floor?.material.dispose();
      sun.shadow.dispose();
      envTexture.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      canvas.remove();
    },
  };
  return engine;
}
