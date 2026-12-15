import { readFileSync } from 'node:fs';
import { CanvasTexture, Group, Mesh, MeshStandardMaterial, PerspectiveCamera, PlaneGeometry, Scene, Sprite, Texture, type WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { expect, it, vi } from 'vitest';
import { Drive } from '../src/features/viewer/drive';
import { paintTexture } from '../src/features/viewer/circuit';
import { driveScene } from '../src/features/viewer/drive-scene';

vi.mock('../src/features/viewer/circuit', () => ({
  paintTexture: vi.fn(() => new Texture()),
  circuit: () => ({ group: new Group(), sky: new Texture(), nightSky: new Texture(), lighting: vi.fn() }),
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

it('advances the contrasting odometer drum every 100 metres and relights it at night', () => {
  const car = new Group();
  const digits = new Group();
  digits.name = 'Odometer_digits';
  car.add(digits);
  const ctx = {
    canvas: {}, fillStyle: '', fillRect: vi.fn(), fillText: vi.fn(),
    createLinearGradient: () => ({ addColorStop: vi.fn() }),
  };
  const map = new CanvasTexture({ getContext: () => ctx } as unknown as HTMLCanvasElement);
  vi.mocked(paintTexture).mockReturnValueOnce(map);
  const drive = new Drive(() => {});
  const road = driveScene(car, new Scene(), drive, new PerspectiveCamera());
  const reading = () => ctx.fillText.mock.calls.slice(-6).map(([digit]) => digit).join('');
  road.render(1);
  expect(digits.visible).toBe(false);
  expect(reading()).toBe('019850');
  drive.car.metres = 99.9;
  road.render(1);
  expect(ctx.fillText).toHaveBeenCalledTimes(6);
  drive.car.metres = 100;
  road.render(1);
  expect(reading()).toBe('019851');
  drive.toggle('head');
  road.render(1);
  expect(ctx.fillText).toHaveBeenCalledTimes(18);
  expect(reading()).toBe('019851');
  drive.car.metres = 1000;
  road.render(1);
  expect(reading()).toBe('019860');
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
    const repeaters: number[] = [];
    const optics: string[] = [];
    car.traverse((part) => {
      if (!(part instanceof Mesh) || !(part.material instanceof MeshStandardMaterial)) return;
      const mat = part.material;
      if (mat.name === 'Plain Tangerine lens') repeaters.push(mat.emissiveIntensity);
      if (mat.name === 'Fluted clear headlamp lens' || mat.name === 'Ruby lens') {
        expect(mat.emissiveMap).toBeTruthy();
        optics.push(mat.name);
      }
    });
    expect(repeaters.filter(v => v > 0)).toHaveLength(2);
    expect(repeaters.filter(v => v === 0)).toHaveLength(2);
    expect(optics.sort()).toEqual(['Fluted clear headlamp lens', 'Fluted clear headlamp lens', 'Ruby lens', 'Ruby lens']);
    expect(tach.rotation.z).toBe(0);
    drive.step(0.5);
    road.render(1);
    expect(lamp('left')).toBe(0);
    const fuel = car.getObjectByName('Fuel_needle')!;
    const temperature = car.getObjectByName('Temperature_needle')!;
    expect(fuel.rotation.z).toBeLessThan(0);
    expect(temperature.rotation.z).toBeGreaterThan(0);
    drive.car.fuel = 0.25;
    drive.car.coolant = 0.5;
    road.render(1);
    expect(fuel.rotation.z).toBeGreaterThan(0);
    expect(temperature.rotation.z).toBeCloseTo(0);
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
    const column = car.getObjectByName('Steering_rim')!.parent!;
    for (const name of ['Steering_crest', 'Steering_spoke_rib', 'Horn_pad_face', 'Horn_logo']) {
      expect(car.getObjectByName(name)!.parent).toBe(column);
    }
    const rest = column.quaternion.clone();
    drive.car.steer = 0.25;
    drive.car.roll = 0.8;
    road.render(1);
    expect(column.quaternion.angleTo(rest)).toBeCloseTo(1.75);
    const front = car.getObjectByName('Sport_wheel_front_left')!;
    expect(front.rotation.y).toBeGreaterThan(0.25);
    expect(car.getObjectByName('Sport_wheel_rear_left')!.rotation.y).toBe(0);
    expect(front.rotation.x).toBeCloseTo(0.8);
  } finally {
    vi.unstubAllGlobals();
  }
});

it('renders only visible mirror views and restores the renderer and showroom glass', () => {
  const scene = new Scene();
  const root = new Group();
  const cabin = new PerspectiveCamera(60, 1, 0.1, 100);
  scene.add(root);
  root.add(cabin);
  const silver = new MeshStandardMaterial();
  const panes = ['Rearview_glass', 'Mirror_pane_L', 'Mirror_pane_R'].map((name, i) => {
    const pane = new Mesh(new PlaneGeometry(0.2, 0.08), silver);
    pane.name = name;
    pane.position.set(i * 2, 0, -1);
    root.add(pane);
    return pane;
  });
  const road = driveScene(root, scene, new Drive(() => {}), cabin);
  const previous = {};
  const render = vi.fn(() => expect(panes.every(p => !p.visible)).toBe(true));
  const setRenderTarget = vi.fn();
  const renderer = { render, setRenderTarget, getRenderTarget: () => previous } as unknown as WebGLRenderer;
  road.reflect(renderer, cabin, true);
  expect(render).toHaveBeenCalledTimes(1);
  expect(setRenderTarget).toHaveBeenLastCalledWith(previous);
  expect(panes.every(p => p.visible && p.material !== silver)).toBe(true);
  road.reflect(renderer, cabin, false);
  expect(panes.every(p => p.material === silver)).toBe(true);
  road.dispose();
});

it('keeps showroom window reflections off the road and restores them on exit', () => {
  const car = new Group();
  const materials = ['Refinished bonnet enamel', 'Laminated windscreen', 'Side glazing',
    'Smoky blue glazing', 'Silvered mirror glass', 'Interior silvered glass', 'Black impact moulding']
    .map(name => {
      const material = new MeshStandardMaterial({ name });
      car.add(new Mesh(new PlaneGeometry(), material));
      return material;
    });
  const trim = materials.pop()!;
  const drive = new Drive(() => {});
  const road = driveScene(car, new Scene(), drive, new PerspectiveCamera());
  road.render(1);
  const windows = materials[0].envMap!;
  expect(windows).toBeInstanceOf(Texture);
  expect(materials.every(m => m.envMap === windows)).toBe(true);
  expect(trim.envMap).toBeNull();
  const dispose = vi.fn();
  windows.addEventListener('dispose', dispose);
  drive.active = true;
  road.render(1);
  expect(materials.every(m => !m.envMap && m.envMapIntensity === 1)).toBe(true);
  drive.active = false;
  road.render(1);
  expect(materials.every(m => m.envMap === windows)).toBe(true);
  road.dispose();
  expect(dispose).toHaveBeenCalledOnce();
  expect(materials.every(m => !m.envMap)).toBe(true);
});
