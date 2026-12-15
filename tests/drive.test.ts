import { describe, expect, it } from 'vitest';
import { Drive, HALF_WIDTH, roadOffset, TRACK_RADIUS, TYRE_RADIUS } from '../src/features/viewer/drive';

function start() {
  const drive = new Drive(() => {});
  drive.active = true;
  return drive;
}

describe('Saga test drive', () => {
  it('coasts, brakes to rest, and reverses only when requested', () => {
    const d = start();
    d.held.add('gas');
    d.step(1);
    expect(d.kmh).toBe(18);
    expect(d.car.z).toBeGreaterThan(2.49);
    expect(d.car.roll).toBeCloseTo((d.car.z / TYRE_RADIUS) % (2 * Math.PI));
    d.held.clear();
    d.step(0.3);
    expect(d.kmh).toBeLessThan(18);
    d.held.add('brake');
    d.step(1);
    expect(d.braking).toBe(true);
    expect(d.kmh).toBe(0);
    const stop = d.car.z;
    d.held.clear();
    d.held.add('reverse');
    d.step(1);
    expect(d.car.z).toBeLessThan(stop);
    expect(d.car.speed).toBeLessThan(0);
  });

  it('steers both ways and recentres without turning in place', () => {
    for (const sign of [1, -1]) {
      const d = start();
      d.held.add(sign === 1 ? 'steerLeft' : 'steerRight');
      d.step(0.5);
      expect(d.car.steer * sign).toBeGreaterThan(0.3);
      expect(d.car.yaw).toBe(0);
      d.held.add('gas');
      d.step(1);
      expect(d.car.x * sign).toBeGreaterThan(0);
      d.held.clear();
      d.step(0.5);
      expect(d.car.steer).toBe(0);
    }
  });

  it('stays inside the barriers on the bends and allows recovery', () => {
    const d = start();
    d.held.add('gas');
    d.step(15);
    expect(d.kmh).toBe(0);
    expect(roadOffset(d.car.x, d.car.z)).toBeLessThanOrEqual(HALF_WIDTH + 1.6);
    expect(roadOffset(d.car.x, d.car.z)).toBeGreaterThan(HALF_WIDTH);
    const wall = d.car.z;
    d.held.clear();
    d.held.add('reverse');
    d.step(0.6);
    expect(d.car.z).toBeLessThan(wall);
    expect(roadOffset(TRACK_RADIUS * 2, 0)).toBe(0);
    d.reset();
    expect(d.held.size).toBe(0);
    expect(d.car.z).toBe(0);
    expect(d.kmh).toBe(0);
  });

  it('flashes one circuit or both, and idles with no moving parts', () => {
    const d = new Drive(() => {});
    d.toggle('head');
    d.toggle('fog');
    expect(d.step(0.2)).toBe(false);
    d.toggle('left');
    expect(d.step(0.5)).toBe(true);
    expect(d.flash).toBeCloseTo(0.5);
    d.toggle('right');
    expect(d.lights.has('left')).toBe(false);
    expect(d.flash).toBe(0);
    d.toggle('hazard');
    expect(d.lights.has('right')).toBe(false);
    d.toggle('hazard');
    expect(d.step(0.1)).toBe(false);
    d.toggle('stop');
    d.reset();
    expect(d.braking).toBe(false);
    expect([...d.lights]).toEqual(['head', 'fog']);
  });
});

it('runs wide under combined braking and steering, with less grip in rain', () => {
  const run = (rain: boolean, brake: boolean) => {
    const road = new Drive(() => {}, {
      rain, enabled: false, fast: false, sweep: 0, washing: false, spraying: false,
      step: () => false, wash() {}, toggle() {},
    });
    road.active = true;
    road.car.speed = 16;
    road.held.add('steerLeft');
    if (brake) road.held.add('brake');
    road.step(0.6);
    return road.car;
  };
  const coast = run(false, false);
  const dry = run(false, true);
  const wet = run(true, true);
  expect(wet.yaw).toBeGreaterThan(0);
  expect(wet.yaw).toBeLessThan(dry.yaw);
  expect(dry.yaw).toBeLessThan(coast.yaw);
  expect(wet.z).toBeGreaterThan(dry.z);
  expect(wet.speed).toBeGreaterThan(dry.speed);
});

it('drops revs on upshift and returns to idle on reset', () => {
  const d = new Drive(() => {});
  d.active = true;
  const idle = d.car.rpm;
  d.held.add('gas');
  d.step(1.4);
  const before = { ...d.car };
  d.step(0.2);
  expect(before.rpm).toBeGreaterThan(idle);
  expect(d.car.speed).toBeGreaterThan(before.speed);
  expect(d.car.rpm).toBeLessThan(before.rpm);
  d.reset();
  expect(d.car.rpm).toBe(idle);
});

it('measures accepted travel in both directions and resets the session instruments', () => {
  const drive = start();
  const initial = { ...drive.car };
  drive.held.add('reverse');
  drive.step(8);
  const back = drive.car.z;
  expect(drive.car.metres).toBeCloseTo(-back);
  drive.held.clear();
  drive.held.add('brake');
  drive.step(1);
  const turn = drive.car.z;
  drive.held.clear();
  drive.held.add('gas');
  drive.step(8);
  expect(drive.car.metres).toBeCloseTo(drive.car.z - 2 * turn);
  expect(drive.car.metres).toBeGreaterThan(100);
  expect(drive.car.fuel).toBeLessThan(initial.fuel);
  expect(drive.car.coolant).toBeGreaterThan(initial.coolant);
  expect(drive.car.speed).toBe(0);
  drive.held.clear();
  const stopped = drive.car.metres;
  drive.step(2);
  expect(drive.car.metres).toBe(stopped);
  drive.reset();
  expect(drive.car).toEqual(initial);
  expect(drive.step(1)).toBe(false);
});

it('restores the headlight setting after night driving and honours manual changes', () => {
  const drive = start();
  drive.toggleNight();
  expect(drive.lights.has('head')).toBe(true);
  drive.toggleNight();
  expect(drive.lights.has('head')).toBe(false);
  drive.toggle('head');
  drive.toggleNight();
  drive.toggleNight();
  expect(drive.lights.has('head')).toBe(true);
  drive.toggleNight();
  drive.toggle('head');
  drive.toggleNight();
  expect(drive.lights.has('head')).toBe(false);
});

describe('Saga H-pattern selector', () => {
  it('wakes at rest, selects each gate and stops rendering once seated', () => {
    const d = start();
    for (const [gear, lane, stroke] of [[1, 1, 1], [2, 1, -1], [3, 0, 1], [4, 0, -1], [5, -1, 1], [0, 0, 0]]) {
      d.selectGear(gear);
      expect(d.step(0)).toBe(true);
      for (let i = 0; i < 60; i++) {
        const prev = { ...d.lever };
        d.step(1 / 120);
        if (d.lever.lane !== prev.lane) expect([prev.stroke, d.lever.stroke]).toEqual([0, 0]);
      }
      expect(d.lever).toEqual({ lane, stroke });
      expect(d.step(0)).toBe(false);
      expect(d.kmh).toBe(0);
    }
  });

  it('can interrupt a shift, engages reverse and resets the gear view', () => {
    const d = start();
    d.inspectShift = true;
    d.selectGear(1);
    d.step(0.18);
    d.selectGear(5);
    d.step(0.6);
    expect(d.lever).toEqual({ lane: -1, stroke: 1 });
    d.held.add('reverse');
    d.step(0.5);
    expect(d.manualGear).toBe(0);
    expect(d.gear).toBe(-1);
    expect(d.lever).toEqual({ lane: -1, stroke: -1 });
    d.selectGear(2);
    expect(d.manualGear).toBe(0);
    d.reset();
    expect(d.inspectShift).toBe(false);
    expect(d.lever).toEqual({ lane: 0, stroke: 0 });
  });

  it('holds the chosen ratio under load, rejects over-revving and resumes automatic shifts', () => {
    const d = start();
    d.selectGear(1);
    d.held.add('gas');
    d.step(3.5);
    expect(d.gear).toBe(1);
    expect(d.car.rpm).toBeCloseTo(6500);
    d.selectGear(0);
    d.step(0.7);
    expect(d.gear).toBe(3);
    expect(d.lever).toEqual({ lane: 0, stroke: 1 });
    d.selectGear(1);
    expect(d.manualGear).toBe(0);
    d.selectGear(4);
    d.selectGear(6);
    expect(d.gear).toBe(4);
    d.step(0.6);
    expect(d.car.rpm).toBeLessThan(4000);
  });
});
