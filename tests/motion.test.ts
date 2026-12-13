import { readFileSync } from 'node:fs';
import { AnimationClip, Group, Object3D, VectorKeyframeTrack } from 'three';
import { describe, expect, it } from 'vitest';
import { MotionPlayer } from '../src/features/viewer/motion';

function setup() {
  const root = new Group();
  const actor = new Object3D();
  const prop = new Object3D();
  actor.name = 'Actor';
  prop.name = 'Seat';
  root.add(actor, prop);
  root.userData = { motionSequences: { approach: ['sit', 'idle'] }, visibilityNode: 'Seat', followNode: 'Actor' };
  const clips = ['idle', 'approach', 'sit', 'run'].map((name, i) => {
    const scale = i === 1 || i === 2 ? 1 : 0;
    return new AnimationClip(name, 1, [
      new VectorKeyframeTrack('Actor.position', [0, 1], [i, 0, 0, i, 1, 0]),
      new VectorKeyframeTrack('Seat.scale', [0, 1], Array(6).fill(scale)),
    ]);
  });
  return { actor, prop, player: new MotionPlayer(root, clips) };
}

describe('motion playback', () => {
  it('blends from the displayed pose, including reversal, without resizing the prop', () => {
    const { player, actor, prop } = setup();
    expect(player.focus).toBe(actor);
    expect(prop.visible).toBe(false);
    player.select(1);
    expect(actor.position.x).toBe(0);
    player.advance(0.12);
    const pose = actor.position.clone();
    expect(pose.x).toBeGreaterThan(0);
    expect(pose.x).toBeLessThan(1);
    expect(prop.scale.x).toBe(0);
    player.select(0);
    expect(actor.position.distanceTo(pose)).toBeLessThan(1e-6);
    player.advance(0.06);
    player.select(2);
    player.advance(0.4);
    expect(actor.position.x).toBeCloseTo(2);
    expect(prop.scale.x).toBe(1);
    expect(prop.visible).toBe(true);
    player.dispose();
  });

  it('carries excess time across authored clips and cancels a chain on manual selection', () => {
    const { player } = setup();
    player.select(1);
    player.advance(1.05);
    expect(player.index).toBe(2);
    expect(player.time).toBeCloseTo(0.05);
    player.advance(1);
    expect(player.index).toBe(0);
    player.select(1);
    player.advance(0.25);
    player.select(3);
    player.advance(1.25);
    expect(player.index).toBe(3);
    expect(player.time).toBeCloseTo(0.25);
  });

  it('holds, seeks, resumes and stops on the last frame with looping off', () => {
    const { player, actor } = setup();
    player.select(2);
    player.toggle();
    player.seek(0.6);
    player.advance(0.2);
    expect(actor.position.y).toBeCloseTo(0.6);
    player.loop = false;
    player.toggle();
    player.advance(0.5);
    expect(player.playing).toBe(false);
    expect(actor.position.y).toBeCloseTo(1);
    player.toggle();
    expect(player.time).toBe(0);
  });

  it('ships the complete boy sequence and keeps the chair out of unrelated clips', () => {
    const file = readFileSync('public/models/boy-character.glb');
    const length = file.readUInt32LE(12);
    const gltf = JSON.parse(file.subarray(20, 20 + length).toString());
    const clips = gltf.animations;
    expect(clips.map((clip: AnimationClip) => clip.name)).toEqual([
      'idle', 'clap', 'dance_02', 'run', 'fold_arms', 'walk', 'fall', 'walk_to_chair', 'sit_down', 'sit', 'stand_up', 'laptop', 'walk_to_laptop', 'talk',
    ]);
    expect(gltf.scenes[0].extras.motionSequences.walk_to_chair).toEqual(['sit_down', 'sit', 'stand_up', 'idle']);
    expect(gltf.scenes[0].extras.motionSequences.walk_to_laptop).toEqual(['laptop']);
    const hinge = gltf.nodes.findIndex((node: { name: string }) => node.name === 'DisplayHinge');
    const chair = gltf.nodes.findIndex((node: { name: string }) => node.name === 'SitChair');
    const laptop = gltf.nodes.findIndex((node: { name: string }) => node.name === 'Laptop');
    expect(gltf.scenes[0].extras.visibilityNodes).toEqual(['SitChair', 'Laptop']);
    expect(gltf.scenes[0].extras.movement).toEqual({ idle: 'idle', walk: 'walk', run: 'run' });
    for (const clip of clips) {
      const props = clip.channels.find(({ target }: { target: { node: number; path: string } }) =>
        target.node === laptop && target.path === 'scale');
      const scale = gltf.accessors[clip.samplers[props.sampler].output];
      expect(scale.min).toEqual(Array(3).fill(Number(clip.name === 'laptop')));
      expect(scale.max).toEqual(Array(3).fill(Number(['laptop', 'walk_to_laptop'].includes(clip.name))));
      if (clip.name === 'walk_to_laptop') {
        const lid = clip.channels.find(({ target }: { target: { node: number; path: string } }) =>
          target.node === hinge && target.path === 'rotation');
        const rotation = gltf.accessors[clip.samplers[lid.sampler].output];
        const offset = 28 + length + gltf.bufferViews[rotation.bufferView].byteOffset;
        expect(Math.abs(file.readFloatLE(offset + 150 * 16))).toBeGreaterThan(0.69);
        expect(Math.abs(file.readFloatLE(offset + 206 * 16))).toBeLessThan(0.13);
        expect(clip.samplers[props.sampler].interpolation).toBe('STEP');
      }
      const names = new Set<string>();
      for (const { target, sampler } of clip.channels) {
        if (target.path !== 'weights') continue;
        const weights = gltf.accessors[clip.samplers[sampler].output];
        expect(weights.min[0]).toBe(0);
        expect(weights.max[0]).toBeGreaterThan(0);
        const channels: string[] = gltf.meshes[gltf.nodes[target.node].mesh].extras.targetNames;
        channels.forEach((name, index) => {
          names.add(name);
          if (name !== 'JawOpen' && name !== 'Pucker') return;
          const offset = 28 + length + gltf.bufferViews[weights.bufferView].byteOffset;
          const values = Array.from({ length: weights.count / channels.length },
            (_, frame) => file.readFloatLE(offset + 4 * (frame * channels.length + index)));
          expect(Math.max(...values) > 0.8).toBe(clip.name === 'talk');
        });
      }
      expect(names).toEqual(new Set(['Smile', 'Blink', 'BrowRaise', 'JawOpen', 'Pucker', 'LookX', 'LookY']));
      const channel = clip.channels.find(({ target }: { target: { node: number } }) => target.node === chair);
      const output = gltf.accessors[clip.samplers[channel.sampler].output];
      const offset = 28 + length + gltf.bufferViews[output.bufferView].byteOffset + (output.byteOffset ?? 0);
      const present = ['walk_to_chair', 'sit_down', 'sit', 'stand_up', 'laptop', 'walk_to_laptop'].includes(clip.name);
      expect(file.readFloatLE(offset)).toBe(Number(present));
      expect(file.readFloatLE(offset + (output.count - 1) * 12)).toBe(Number(present && clip.name !== 'stand_up'));
    }
  });
});
