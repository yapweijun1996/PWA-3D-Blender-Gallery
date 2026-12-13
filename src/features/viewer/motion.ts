import { AnimationMixer, LoopOnce, MathUtils, type AnimationAction, type AnimationClip, type Object3D } from 'three';

const BLEND_SECONDS = 0.36;

/** Clip time is driven explicitly so suspension, seeking and slow playback share one clock. */
export class MotionPlayer {
  private readonly mixer: AnimationMixer;
  private readonly sequences = new Map<number, number[]>();
  private readonly actions: AnimationAction[];
  private outgoing: { action: AnimationAction; weight: number }[] = [];
  private elapsed = 0;
  private incomingWeight = 0;
  private next: number[] = [];
  private readonly props: Object3D[];
  readonly focus: Object3D | undefined;
  index = 0;
  playing = false;
  loop = true;

  constructor(root: Object3D, readonly clips: AnimationClip[]) {
    this.mixer = new AnimationMixer(root);
    this.actions = clips.map(clip => {
      const action = this.mixer.clipAction(clip).setLoop(LoopOnce, 1);
      action.clampWhenFinished = true;
      return action;
    });
    const { motionSequences, followNode, visibilityNode, visibilityNodes } = root.userData;
    this.focus = typeof followNode === 'string' ? root.getObjectByName(followNode) : undefined;
    const names = Array.isArray(visibilityNodes) ? visibilityNodes : [visibilityNode];
    this.props = names.flatMap(name => typeof name === 'string' ? root.getObjectByName(name) ?? [] : []);
    // Only follow complete chains of known clips authored in the GLB scene extras.
    if (motionSequences && typeof motionSequences === 'object') {
      for (const [name, names] of Object.entries(motionSequences)) {
        if (!Array.isArray(names) || names.length > clips.length) continue;
        const start = clips.findIndex(c => c.name === name);
        const sequence = names.map(label => clips.findIndex(c => c.name === label));
        if (start >= 0 && !sequence.includes(-1)) this.sequences.set(start, sequence);
      }
    }
    this.start(0, false);
  }

  get time() { return this.actions[this.index].time; }
  get duration() { return this.clips[this.index].duration; }

  select(index: number) {
    if (!this.actions[index]) return;
    this.next = [...(this.sequences.get(index) ?? [])];
    this.start(index, true);
    this.playing = true;
  }

  private start(index: number, blend: boolean) {
    const incoming = this.actions[index];
    // Reversing a fade must retain the current pose, including partly faded actions.
    const reverse = blend && index !== this.index && incoming.isScheduled();
    this.incomingWeight = reverse ? incoming.getEffectiveWeight() : 0;
    this.outgoing = [];
    for (const action of this.actions) {
      if (!action.isScheduled() || (reverse && action === incoming)) continue;
      if (blend && action !== incoming && action.getEffectiveWeight() > 0) {
        this.outgoing.push({ action, weight: action.getEffectiveWeight() });
      } else action.stop();
    }
    this.index = index;
    this.elapsed = 0;
    if (!reverse) incoming.reset().play();
    incoming.paused = true;
    this.evaluate();
  }

  private evaluate() {
    const weight = this.outgoing.length ? MathUtils.smoothstep(this.elapsed, 0, BLEND_SECONDS) : 1;
    for (const previous of this.outgoing) {
      if (weight === 1) previous.action.stop();
      else previous.action.setEffectiveWeight((1 - weight) * previous.weight);
    }
    if (weight === 1) this.outgoing = [];
    this.actions[this.index].setEffectiveWeight(MathUtils.lerp(this.incomingWeight, 1, weight));
    this.mixer.update(0);
    // A binary prop must not shrink or grow while blending the character's bones.
    for (const prop of this.props) {
      const visible = prop.scale.x >= 0.5;
      prop.visible = visible;
      prop.scale.setScalar(visible ? 1 : 0);
    }
  }

  seek(time: number) {
    this.elapsed = BLEND_SECONDS;
    this.actions[this.index].time = MathUtils.clamp(time, 0, this.duration);
    this.evaluate();
  }

  toggle() {
    if (!this.playing && this.time >= this.duration) this.seek(0);
    this.playing = !this.playing;
  }

  advance(seconds: number, loop = this.loop) {
    if (!this.playing) return;
    let time = this.time + seconds;
    this.elapsed += seconds;
    if (time >= this.duration) {
      const next = this.next.shift();
      if (next !== undefined) {
        time -= this.duration;
        this.start(next, false);
      } else if (loop && this.duration > 0) {
        time %= this.duration;
      } else {
        time = this.duration;
        this.playing = false;
      }
    }
    this.actions[this.index].time = Math.min(time, this.duration);
    this.evaluate();
  }

  dispose() {
    this.mixer.stopAllAction();
    this.mixer.uncacheRoot(this.mixer.getRoot());
  }
}

export function clipLabel(name: string) {
  return name.replaceAll('_', ' ').replace(/^./, c => c.toUpperCase());
}
