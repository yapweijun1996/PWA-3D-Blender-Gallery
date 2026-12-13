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
