import { readFileSync } from 'node:fs';
import { AnimationClip, Group, NumberKeyframeTrack } from 'three';
import { describe, expect, it } from 'vitest';
import { PANELS } from '../src/features/viewer/lifecycle';
import { vehicleMotion } from '../src/features/viewer/vehicle';

function clip(name: string, axis: 'x' | 'y') {
  return new AnimationClip(name, 1, [new NumberKeyframeTrack('.position[' + axis + ']', [0, 1], [0, 1])]);
}

describe('interactive panels', () => {
  it('leaves static models and unrelated clips alone', () => {
    const root = new Group();
    expect(vehicleMotion(root, [])).toBeUndefined();
    expect(vehicleMotion(root, [clip('Walk', 'x')])).toBeUndefined();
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
    const bytes = readFileSync('public/models/proton-saga-1985-coachwork.glb');
    const gltf = JSON.parse(bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)));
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
