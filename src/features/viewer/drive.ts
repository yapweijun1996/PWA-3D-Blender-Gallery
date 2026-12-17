import type { bindWipers } from './wipers';

/** Metres and radians, Three.js Y-up. At the start the nose points along +Z, left is +X. */
export const TRACK_RADIUS = 35;
export const STRAIGHT = 52;
export const HALF_WIDTH = 8;
export const WHEELBASE = 2.38;
// The GLB origin is 1.062 m ahead of the non-steering axle.
const REAR_OFFSET = 1.062;
export const TYRE_RADIUS = 0.289;
export const LIGHTS = ['head', 'fog', 'left', 'hazard', 'right', 'stop', 'welcome'] as const;
export type Light = (typeof LIGHTS)[number];
export type Pedal = 'gas' | 'brake' | 'reverse' | 'steerLeft' | 'steerRight';
export type DriveCamera = 'chase' | 'cabin' | 'side';

export function roadOffset(x: number, z: number) {
  return Math.hypot(x - TRACK_RADIUS, Math.max(0, Math.abs(z) - STRAIGHT)) - TRACK_RADIUS;
}

const REDLINE = 6500;
const RATIOS = [13, 0, 14, 9, 6, 4.6, 3.6];
const pose = () => ({ x: 0, z: 0, yaw: 0, steer: 0, speed: 0, roll: 0, rpm: 850, metres: 0, fuel: 0.82, coolant: 0.04 });
const approach = (v: number, goal: number, step: number) => v + Math.min(step, Math.max(-step, goal - v));

export class Drive {
  car = pose();
  active = false;
  inspectShift = false;
  manualGear = 0;
  // Gate coordinates in the driver's view. Positive values are left and forward.
  readonly lever = { lane: 0, stroke: 0 };
  camera: DriveCamera = 'chase';
  lights = new Set<Light>();
  held = new Set<Pedal>();
  glance = 0;
  pitch = 0;
  night = false;
  private autoHead = false;
  onEngine?: () => void;
  flash = 0;
  onChange?: () => void;

  constructor(
    private wake: () => void,
    readonly wipers?: ReturnType<typeof bindWipers>,
    readonly wheelbase = WHEELBASE,
    readonly tyreRadius = TYRE_RADIUS,
  ) {}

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

  toggleNight() {
    this.night = !this.night;
    if (this.night) {
      this.autoHead = !this.lights.has('head');
      this.lights.add('head');
    } else if (this.autoHead) this.lights.delete('head');
    this.change();
  }

  toggle(light: Light) {
    if (light === 'head') this.autoHead = false;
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
    this.glance = this.pitch = 0;
    this.car = pose();
    this.inspectShift = false;
    this.manualGear = this.lever.lane = this.lever.stroke = 0;
    this.onEngine?.();
    this.camera = 'chase';
    this.held.clear();
    this.lights.delete('stop');
    this.change();
  }

  change() {
    this.onChange?.();
    this.wake();
  }

  get gear() {
    const speed = this.car.speed;
    if (speed < 0) return -1;
    return this.manualGear || (speed === 0 ? 0 : speed < 7 ? 1 : speed < 12 ? 2 : speed < 17 ? 3 : speed < 22 ? 4 : 5);
  }

  selectGear(gear: number) {
    if (!Number.isInteger(gear) || gear < 0 || gear > 5) return;
    if (gear && (this.car.speed < 0 || this.engineSpeed(gear) > REDLINE)) return;
    this.manualGear = gear;
    this.onEngine?.();
    this.change();
  }

  private engineSpeed(gear = this.gear) {
    return Math.max(850, Math.abs(this.car.speed) * RATIOS[gear + 1] * 30 / (Math.PI * this.tyreRadius));
  }

  private shift(dt: number) {
    const gear = this.gear;
    const lane = gear === -1 || gear === 5 ? -1 : gear === 1 || gear === 2 ? 1 : 0;
    const stroke = gear === 0 ? 0 : gear % 2 === 1 ? 1 : -1;
    const stick = this.lever;
    // A diagonal shortcut would pass through the gate wall. Even an interrupted
    // change must reach the neutral crossbar before changing lanes.
    if (stick.lane === lane) stick.stroke = approach(stick.stroke, stroke, 8 * dt);
    else if (stick.stroke) stick.stroke = approach(stick.stroke, 0, 8 * dt);
    else stick.lane = approach(stick.lane, lane, 9 * dt);
    return stick.stroke !== stroke || stick.lane !== lane;
  }

  step(dt: number) {
    const washing = this.wipers?.washing;
    const wiping = this.wipers?.step(dt, this.car.speed) ?? false;
    if (washing !== this.wipers?.washing) this.onChange?.();
    if (this.signal) this.flash = (this.flash + dt) % 0.9;
    if (!this.active) return wiping || this.signal;
    const prev = this.kmh;
    const gear = this.gear;
    let shifting = false;
    const car = this.car;
    const direction = Number(this.held.has('steerLeft')) - Number(this.held.has('steerRight'));
    if (this.held.has('reverse')) this.manualGear = 0;
    if (dt === 0) shifting = this.shift(0);
    const top = this.manualGear ? Math.min(25, REDLINE * Math.PI * this.tyreRadius / (30 * RATIOS[this.manualGear + 1])) : 25;
    const target = this.held.has('gas') ? top : this.held.has('reverse') ? -6 : 0;
    // Small substeps keep the steering arc and the track boundary stable on slow devices.
    while (dt > 0) {
      const t = Math.min(1 / 90, dt);
      dt -= t;
      const wet = this.wipers?.rain;
      const speed = Math.abs(car.speed);
      const limit = 0.36 / (1 + 0.007 * speed ** 2);
      car.steer = approach(car.steer, direction * limit, t * (direction ? 1.25 : 1.5));
      // Tyres share their available grip between cornering and braking.
      // The road wheels retain their commanded angle when the car runs wide.
      const grip = wet ? 5.7 : 9.1;
      const demand = this.braking ? grip : !target ? 1.45 + 0.003 * speed ** 2
        : target * car.speed < 0 ? 7.5 : 5 / (1 + 0.004 * Math.max(0, speed - 5) ** 2);
      const torque = this.manualGear && target > 0 && !this.braking ? 1 / (1 + 0.32 * (this.manualGear - 1)) : 1;
      const accel = Math.min(grip, demand * torque);
      car.speed = approach(car.speed, this.braking ? 0 : target, t * accel);
      const lateral = Math.sqrt(grip ** 2 - (0.9 * accel) ** 2);
      const curvature = Math.min(Math.abs(Math.tan(car.steer)) / this.wheelbase,
        lateral / Math.max(1, car.speed ** 2)) * Math.sign(car.steer);
      const distance = car.speed * t;
      const turn = distance * curvature;
      // Integrate the rear axle, then carry the model origin around it.
      const x = car.x + Math.sin(car.yaw + turn / 2) * distance
        + REAR_OFFSET * (Math.sin(car.yaw + turn) - Math.sin(car.yaw));
      const z = car.z + Math.cos(car.yaw + turn / 2) * distance
        + REAR_OFFSET * (Math.cos(car.yaw + turn) - Math.cos(car.yaw));
      if (Math.abs(roadOffset(x, z)) > HALF_WIDTH + 1.6) {
        car.speed = 0;
        car.rpm = 850;
        shifting = this.shift(t + dt);
        break;
      }
      shifting = this.shift(t);
      car.rpm = approach(car.rpm, this.engineSpeed(), t * 6500);
      // Compress the gauge timescales for a short circuit session. Only
      // accepted travel counts, including reversing away from a barrier.
      car.metres += Math.abs(distance);
      car.fuel = Math.max(0, car.fuel - Math.abs(distance) * (target ? 0.00032 : 0.00012));
      const operating = 0.47 + 0.1 * car.rpm / 4000;
      if (distance) car.coolant = approach(car.coolant, operating, t * (0.017 + car.rpm / 95000));
      car.x = x;
      car.z = z;
      car.yaw += turn;
      car.roll = (car.roll + distance / this.tyreRadius) % (2 * Math.PI);
    }
    this.onEngine?.();
    if (this.kmh !== prev || gear !== this.gear) this.onChange?.();
    return !!(shifting || wiping || this.signal || car.speed || car.rpm !== 850 || car.steer || this.held.size);
  }
}
