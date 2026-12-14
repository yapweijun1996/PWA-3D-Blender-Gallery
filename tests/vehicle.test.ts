import { readFileSync } from 'node:fs';
import { AnimationClip, Group, NumberKeyframeTrack } from 'three';
import { describe, expect, it } from 'vitest';
import { PANELS } from '../src/features/viewer/lifecycle';
import { vehicleMotion } from '../src/features/viewer/vehicle';

function saga() {
  const bytes = readFileSync('public/models/proton-saga-1985-coachwork.glb');
  return JSON.parse(bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)));
}

function clip(name: string, axis: 'x' | 'y') {
  return new AnimationClip(name, 1, [new NumberKeyframeTrack('.position[' + axis + ']', [0, 1], [0, 1])]);
}

describe('interactive panels', () => {
  it('leaves static models and unrelated clips alone', () => {
    const root = new Group();
    expect(vehicleMotion(root, [])).toBeUndefined();
    expect(vehicleMotion(root, [clip('Walk', 'x')])).toBeUndefined();
    expect(vehicleMotion(root, [clip('OpenBoot', 'x')])?.toggleWheels).toBeUndefined();
  });

  it('spins only on request, independently of instant and animated door changes', () => {
    const root = new Group();
    const motion = vehicleMotion(root, [clip('OpenFrontLeft', 'x'), clip('Wheel_spin', 'y')])!;
    expect(motion.step(0.2)).toBe(false);
    expect(motion.toggleWheels?.()).toBe(true);
    motion.setOpen('FrontLeft', true);
    expect(motion.step(0.25, true)).toBe(true);
    expect(root.position.toArray()).toEqual([1, 0.25, 0]);
    motion.setOpen('FrontLeft', false);
    motion.step(0.5);
    expect(root.position.toArray()).toEqual([0.5, 0.75, 0]);
    expect(motion.toggleWheels?.()).toBe(false);
    expect(motion.step(0.5)).toBe(false);
    expect(root.position.toArray()).toEqual([0, 0.75, 0]);
    motion.dispose();
    expect(root.position.toArray()).toEqual([0, 0, 0]);
  });

  it('reverses mid-swing, moves independently and restores the original pose on disposal', () => {
    const root = new Group();
    const motion = vehicleMotion(root, [clip('OpenBoot', 'x'), clip('OpenFrontLeft', 'y')])!;
    expect(motion.panels).toEqual(['FrontLeft', 'Boot']);
    motion.setOpen('RearRight', true);
    expect(motion.isOpen('RearRight')).toBe(false);
    motion.setOpen('Boot', true);
    expect(motion.step(0.5)).toBe(true);
    expect(root.position.x).toBe(0.5);
    motion.setOpen('Boot', false);
    motion.setOpen('FrontLeft', true);
    expect(motion.step(0.125)).toBe(true);
    expect(root.position.toArray()).toEqual([0.375, 0.125, 0]);
    expect(motion.step(Infinity)).toBe(false);
    expect(root.position.toArray()).toEqual([0, 1, 0]);
    motion.setOpen('FrontLeft', false);
    motion.step(0.25);
    expect(root.position.y).toBe(0.75);
    motion.dispose();
    expect(root.position.toArray()).toEqual([0, 0, 0]);
  });

  it('ships six distinct animated hinges and the cabin camera in the Saga', () => {
    const gltf = saga();
    expect(gltf.animations).toHaveLength(PANELS.length);
    for (const panel of PANELS) {
      const clip = gltf.animations.find((a: { name: string }) => a.name === 'Open' + panel);
      expect(clip.channels).toHaveLength(1);
      const target = clip.channels[0].target;
      expect(target.path).toBe('rotation');
      const hinge = gltf.nodes[target.node];
      expect(hinge.name).toBe(panel + 'Hinge');
      expect(hinge.children.length).toBeGreaterThan(0);
    }
    const cabin = gltf.nodes.find((n: { name: string }) => n.name === 'Cabin');
    expect(gltf.cameras[cabin.camera].type).toBe('perspective');
  });
});

it('ships four pivoted wheels and independently addressable lamp materials', () => {
  const gltf = saga();
  const names = gltf.nodes.map((n: { name: string }) => n.name);
  for (const axle of ['front', 'rear'])
    for (const side of ['left', 'right']) {
      expect(names).toContain('Sport wheel ' + axle + ' ' + side);
    }
  const materials = gltf.materials.map((m: { name: string }) => m.name);
  for (const name of [
    'Left indicator 3',
    'Right indicator 3',
    'Ruby lens',
    'Fluted clear headlamp lens',
    'Tread blocks',
  ]) {
    expect(materials).toContain(name);
  }
  expect(names).toContain('Fog lamp');
  expect(names).not.toContain('Window channel');
});
