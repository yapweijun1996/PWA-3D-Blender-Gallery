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
  let moving = false;
  return {
    panels: [...actions.keys()],
    isOpen: (panel: Panel) => open.has(panel),
    setOpen(panel: Panel, value: boolean) {
      if (!actions.has(panel)) return;
      if (value) open.add(panel);
      else open.delete(panel);
      moving = true;
    },
    step(seconds: number) {
      if (!moving) return false;
      moving = false;
      for (const [panel, action] of actions) {
        const end = open.has(panel) ? action.getClip().duration : 0;
        const delta = end - action.time;
        action.time = Math.abs(delta) <= seconds ? end : action.time + Math.sign(delta) * seconds;
        if (action.time !== end) moving = true;
      }
      mixer.update(0);
      return moving;
    },
    dispose() {
      mixer.stopAllAction();
      mixer.uncacheRoot(root);
    },
  };
}
