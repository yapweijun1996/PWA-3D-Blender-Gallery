import '../../ui/drive.css';
import { t } from '../../i18n';
import { h } from '../../ui/dom';
import { LIGHTS, type Drive, type Pedal, type Light } from './drive';

const KEYS: Record<string, Pedal> = {
  ArrowUp: 'gas',
  KeyW: 'gas',
  ArrowDown: 'brake',
  KeyS: 'brake',
  Space: 'brake',
  KeyR: 'reverse',
  ArrowLeft: 'steerLeft',
  KeyA: 'steerLeft',
  ArrowRight: 'steerRight',
  KeyD: 'steerRight',
};
const SHORTCUTS: Record<string, Light> = { KeyQ: 'left', KeyE: 'right', KeyH: 'head', KeyG: 'fog', KeyX: 'hazard' };

export function driveControls(
  drive: Drive,
  host: HTMLElement,
  panels: HTMLElement,
  beforeStart: () => void,
  welcome: (on: boolean) => void,
  running: (active: boolean) => void,
) {
  const button = (label: string, onclick: () => void, cls = '') =>
    h('button', { type: 'button', class: 'btn ' + cls, onclick }, label);
  const garage = host.parentElement!;
  const tools = h('div', { class: 'drive-tools' });
  const lamps = h('div', { class: 'vehicle-controls lamp-controls', hidden: true });
  const select = (show: boolean) => {
    panels.hidden = show;
    lamps.hidden = !show;
    body.setAttribute('aria-pressed', String(!show));
    lights.setAttribute('aria-pressed', String(show));
  };
  const body = button(t('vehicle.parts'), () => select(false));
  const lights = button(t('drive.lights'), () => select(true));
  const start = button(t('drive.start'), () => enter(), 'btn-primary drive-start');
  tools.append(body, lights, start);
  select(false);
  const modal = h('dialog', { class: 'drive-modal', 'aria-label': t('drive.start') });
  const speed = h('strong', {}, '0');
  const gear = h('span', { class: 'drive-gear' }, 'N');
  const dial = h('div', { class: 'drive-dial' }, gear, speed, h('span', {}, 'km/h'));
  const view = button(t('vehicle.inside'), cycle);
  const reset = button(t('drive.reset'), () => {
    held.clear();
    drive.reset();
  });
  const exit = button(t('drive.exit'), leave);
  const bar = h('div', { class: 'drive-bar' }, dial, view, reset, exit);
  const lightButtons: [Light, HTMLButtonElement][] = [];
  const switches = h('div', { class: 'drive-switches' });
  for (const light of LIGHTS) {
    const label = t(`drive.${light}`);
    const toggle = () => {
      drive.toggle(light);
      if (light === 'welcome') welcome(drive.lights.has(light));
    };
    const b = button(label, toggle);
    lamps.append(b);
    lightButtons.push([light, b]);
    if (light === 'welcome' || light === 'stop') continue;
    const compact = button(
      light === 'left' ? '←' : light === 'right' ? '→' : light === 'hazard' ? '△' : label,
      toggle,
    );
    compact.setAttribute('aria-label', label);
    compact.title = label;
    if (light === 'left' || light === 'right') {
      compact.classList.add('drive-indicator');
      compact.append(h('span', {}, label));
    }
    switches.append(compact);
    lightButtons.push([light, compact]);
  }
  const weatherKeys = { rain: 'N', wipers: 'V', fast: 'B', wash: 'J' } as const;
  type WeatherAction = keyof typeof weatherKeys;
  const weatherActions = Object.keys(weatherKeys) as WeatherAction[];
  const weatherButtons: [WeatherAction, HTMLButtonElement][] = [];
  function weather(action: WeatherAction) {
    if (action === 'wipers') drive.toggleWipers();
    else drive.weather(action);
  }
  if (drive.wipers) {
    for (const parent of [tools, switches]) {
      const row = h('div', { class: 'drive-weather' });
      for (const key of weatherActions) {
        const label = t(`drive.${key}`);
        const b = button(label, () => weather(key), 'drive-' + key);
        if (key === 'fast') b.setAttribute('aria-label', t('drive.fastWipers'));
        if (parent === switches) {
          b.title = (b.getAttribute('aria-label') ?? label) + ' (' + weatherKeys[key] + ')';
          b.setAttribute('aria-keyshortcuts', weatherKeys[key]);
        }
        weatherButtons.push([key, b]);
        row.append(b);
      }
      parent.append(row);
    }
  }
  lamps.append(
    button(t('drive.off'), () => {
      if (drive.lights.has('welcome')) welcome(false);
      drive.lights.clear();
      drive.change();
    }),
  );
  const move = h('div', { class: 'drive-move' });
  const pedals = h('div', { class: 'drive-pedals' });
  const held = new Map<string, Pedal>();
  const buttons = new Map<Pedal, HTMLButtonElement>();
  function press(source: string, pedal?: Pedal) {
    if (pedal) held.set(source, pedal);
    else held.delete(source);
    drive.held = new Set(held.values());
    drive.change();
  }
  function release() {
    held.clear();
    drive.held.clear();
    drive.change();
  }
  for (const action of ['steerLeft', 'steerRight', 'reverse', 'brake', 'gas'] as const) {
    const label = t(`drive.${action}`);
    const key = h(
      'button',
      { class: 'btn drive-' + action, type: 'button', 'aria-label': label, title: label },
      action === 'steerLeft' ? '◀' : action === 'steerRight' ? '▶' : label,
    );
    buttons.set(action, key);
    key.onpointerdown = (e) => {
      if (e.button !== 0) return;
      key.setPointerCapture(e.pointerId);
      press('touch' + e.pointerId, action);
    };
    key.onlostpointercapture = key.onpointerup = key.onpointercancel = (e) => press('touch' + e.pointerId);
    key.oncontextmenu = (e) => e.preventDefault();
    key.onkeydown = (e) => {
      if (e.key === 'Enter' && !e.repeat) press('enter', action);
    };
    key.onkeyup = (e) => {
      if (e.key === 'Enter') press('enter');
    };
    key.onblur = () => press('enter');
    (action.startsWith('steer') ? move : pedals).append(key);
  }
  const hint = h('span', { class: 'drive-hint' }, t('drive.hint'));
  modal.append(bar, switches, h('div', { class: 'drive-bottom' }, move, hint, pedals));
  modal.oncancel = (e) => {
    e.preventDefault();
    leave();
  };
  modal.onkeydown = (e) => {
    if (e.altKey || e.metaKey || e.ctrlKey) return;
    const k = e.code;
    if (KEYS[k]) {
      e.preventDefault();
      if (!e.repeat) press(k, KEYS[k]);
    } else if (!e.repeat) {
      if (SHORTCUTS[k]) drive.toggle(SHORTCUTS[k]);
      for (const action of weatherActions) {
        if (k === 'Key' + weatherKeys[action]) weather(action);
      }
      if (k === 'KeyC') cycle();
      if (k === 'KeyF' && document.fullscreenEnabled) {
        const action = document.fullscreenElement
          ? document.exitFullscreen()
          : document.documentElement.requestFullscreen();
        void action.catch(() => {});
      }
    }
  };
  modal.onkeyup = (e) => {
    if (KEYS[e.code]) press(e.code);
  };
  function cycle() {
    drive.camera = drive.camera === 'chase' ? 'cabin' : drive.camera === 'cabin' ? 'side' : 'chase';
    drive.change();
  }
  function enter() {
    beforeStart();
    drive.reset();
    drive.lights.delete('welcome');
    drive.active = true;
    modal.prepend(host);
    modal.showModal();
    running(true);
    window.addEventListener('blur', release);
    document.addEventListener('visibilitychange', release);
    drive.change();
  }
  function leave() {
    if (!drive.active) return;
    window.removeEventListener('blur', release);
    document.removeEventListener('visibilitychange', release);
    release();
    drive.active = false;
    drive.reset();
    garage.prepend(host);
    modal.close();
    running(false);
  }

  drive.onChange = () => {
    const rig = drive.wipers;
    if (rig) {
      for (const [key, b] of weatherButtons) {
        const active = key === 'wipers' ? rig.enabled || rig.washing : key === 'wash' ? rig.washing : rig[key];
        b.setAttribute('aria-pressed', String(active));
        if (key === 'fast') b.textContent = t(rig.fast ? 'drive.fast' : 'drive.slow');
      }
    }
    for (const [light, b] of lightButtons) b.setAttribute('aria-pressed', String(drive.lights.has(light)));
    for (const [key, b] of buttons) b.setAttribute('aria-pressed', String(drive.held.has(key)));
    speed.textContent = String(drive.kmh);
    gear.textContent = drive.car.speed < 0 ? 'R' : drive.car.speed > 0 ? 'D' : 'N';
    view.textContent = t(
      drive.camera === 'chase' ? 'vehicle.inside' : drive.camera === 'cabin' ? 'drive.side' : 'drive.chase',
    );
  };
  drive.onChange();
  panels.before(tools);
  panels.after(lamps, modal);
  return {
    update(visible: boolean) {
      tools.hidden = !visible;
      if (!visible) leave();
      select(visible && lights.getAttribute('aria-pressed') === 'true');
      if (!visible) panels.hidden = true;
    },
    destroy() {
      leave();
      drive.onChange = undefined;
      tools.remove();
      lamps.remove();
      modal.remove();
    },
  };
}
