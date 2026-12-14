import type { AnimationClip, AnimationAction, Group } from 'three';
import { AnimationMixer, LoopOnce } from 'three';
import type { Panel } from './lifecycle';
import { PANELS } from './lifecycle';

/** Each named clip drives a separate hinge. Keep time when reversing mid-swing. */
export function vehicleMotion(root: Group, clips: AnimationClip[]) {
  if (!clips.length) return;
  const mixer = new AnimationMixer(root);
  const actions = new Map<Panel, AnimationAction>();
  const open = new Set<Panel>();
  for (const panel of PANELS) {
    const clip = clips.find((c) => c.name === 'Open' + panel && c.duration > 0);
    if (!clip) continue;
    const action = mixer.clipAction(clip).setLoop(LoopOnce, 1);
    action.clampWhenFinished = true;
    action.paused = true;
    action.play();
    actions.set(panel, action);
  }
  if (!actions.size) return;
  // The full showcase also keys the doors. Only mix the independent axle track here.
  const spin = clips.find((clip) => clip.name === 'Wheel_spin' && clip.duration > 0);
  const wheels = spin && mixer.clipAction(spin);
  if (wheels) {
    wheels.paused = true;
    wheels.play();
  }
  let moving = false;
  return {
    panels: [...actions.keys()],
    toggleWheels: wheels ? () => {
      wheels.paused = !wheels.paused;
      return !wheels.paused;
    } : undefined,
    isOpen: (panel: Panel) => open.has(panel),
    setOpen(panel: Panel, value: boolean) {
      if (!actions.has(panel)) return;
      if (value) open.add(panel);
      else open.delete(panel);
      moving = true;
    },
    step(seconds: number, instantPanels = false) {
      const spinning = !!wheels && !wheels.paused;
      if (!moving && !spinning) return false;
      moving = false;
      for (const [panel, action] of actions) {
        const end = open.has(panel) ? action.getClip().duration : 0;
        const delta = end - action.time;
        action.time = instantPanels || Math.abs(delta) <= seconds ? end : action.time + Math.sign(delta) * seconds;
        if (action.time !== end) moving = true;
      }
      mixer.update(spinning && Number.isFinite(seconds) ? seconds : 0);
      return moving || spinning;
    },
    dispose() {
      mixer.stopAllAction();
      mixer.uncacheRoot(root);
    },
  };
}
