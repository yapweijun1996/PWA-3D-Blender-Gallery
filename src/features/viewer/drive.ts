import type { bindWipers } from './wipers';

/** Metres and radians, Three.js Y-up. At the start the nose points along +Z, left is +X. */
export const TRACK_RADIUS = 35;
export const STRAIGHT = 52;
export const HALF_WIDTH = 8;
export const WHEELBASE = 2.38;
export const TYRE_RADIUS = 0.289;
export const LIGHTS = ['head', 'fog', 'left', 'hazard', 'right', 'stop', 'welcome'] as const;
export type Light = (typeof LIGHTS)[number];
export type Pedal = 'gas' | 'brake' | 'reverse' | 'steerLeft' | 'steerRight';
export type DriveCamera = 'chase' | 'cabin' | 'side';

export function roadOffset(x: number, z: number) {
  return Math.hypot(x - TRACK_RADIUS, Math.max(0, Math.abs(z) - STRAIGHT)) - TRACK_RADIUS;
}

const pose = () => ({ x: 0, z: 0, yaw: 0, steer: 0, speed: 0, roll: 0 });
const approach = (v: number, goal: number, step: number) => v + Math.min(step, Math.max(-step, goal - v));

export class Drive {
  car = pose();
  active = false;
  camera: DriveCamera = 'chase';
  lights = new Set<Light>();
  held = new Set<Pedal>();
  flash = 0;
  onChange?: () => void;

  constructor(private wake: () => void, readonly wipers?: ReturnType<typeof bindWipers>) {}

  toggleWipers() {
    if (!this.wipers) return;
    this.wipers.toggle();
    this.change();
  }

  weather(action: 'rain' | 'fast' | 'wash') {
    if (!this.wipers) return;
    if (action === 'wash') this.wipers.wash();
    else this.wipers[action] = !this.wipers[action];
    this.change();
  }

  get signal() {
    return this.lights.has('left') || this.lights.has('right') || this.lights.has('hazard');
  }
  get braking() {
    return this.held.has('brake') || this.lights.has('stop');
  }
  get kmh() {
    return Math.round(Math.abs(this.car.speed) * 3.6);
  }

  toggle(light: Light) {
    const on = !this.lights.has(light);
    if (light === 'left' || light === 'right' || light === 'hazard') {
      for (const key of ['left', 'right', 'hazard'] as const) this.lights.delete(key);
      this.flash = 0;
    }
    if (on) this.lights.add(light);
    else this.lights.delete(light);
    this.change();
  }

  reset() {
    this.car = pose();
    this.camera = 'chase';
    this.held.clear();
    this.lights.delete('stop');
    this.change();
  }

  change() {
    this.onChange?.();
    this.wake();
  }

  step(dt: number) {
    const washing = this.wipers?.washing;
    const wiping = this.wipers?.step(dt, this.car.speed) ?? false;
    if (washing !== this.wipers?.washing) this.onChange?.();
    if (this.signal) this.flash = (this.flash + dt) % 0.9;
    if (!this.active) return wiping || this.signal;
    const prev = this.kmh;
    const gear = Math.sign(this.car.speed);
    const car = this.car;
    const direction = Number(this.held.has('steerLeft')) - Number(this.held.has('steerRight'));
    const target = this.held.has('gas') ? 25 : this.held.has('reverse') ? -6 : 0;
    // Small substeps keep the steering arc and the track boundary stable on slow devices.
    while (dt > 0) {
      const t = Math.min(1 / 90, dt);
      dt -= t;
      const limit = 0.36 / (1 + 0.007 * car.speed ** 2);
      car.steer = approach(car.steer, direction * limit, t * 1.25);
      car.speed = approach(
        car.speed,
        this.braking ? 0 : target,
        t * (this.braking ? 11 : !target ? 2.1 : target * car.speed < 0 ? 8 : 5),
      );
      const distance = car.speed * t;
      const turn = (distance * Math.tan(car.steer)) / WHEELBASE;
      const x = car.x + Math.sin(car.yaw + turn / 2) * distance;
      const z = car.z + Math.cos(car.yaw + turn / 2) * distance;
      if (Math.abs(roadOffset(x, z)) > HALF_WIDTH + 1.6) {
        car.speed = 0;
        break;
      }
      car.x = x;
      car.z = z;
      car.yaw += turn;
      car.roll = (car.roll + distance / TYRE_RADIUS) % (2 * Math.PI);
    }
    if (this.kmh !== prev || gear !== Math.sign(car.speed)) this.onChange?.();
    return !!(wiping || this.signal || car.speed || car.steer || this.held.size);
  }
}
