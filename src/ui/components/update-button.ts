import { APP_VERSION, applyUpdate, checkForUpdate, getAvailableVersion, getUpdateState, onUpdateState, type UpdateState } from '../../app/pwa/update';
import { t, type MessageKey } from '../../i18n';
import { h } from '../dom';
import { icon, type IconName } from '../icons';

const TEXT: Record<UpdateState, MessageKey> = {
  unsupported: 'update.unsupported',
  idle: 'update.idle',
  checking: 'update.checking',
  current: 'update.current',
  available: 'update.available',
  applying: 'update.applying',
  failed: 'update.failed',
};
const CURRENT_FLASH_MS = 1500;

/**
 * Header "Check for updates" control (pwa:versioned-update-button): refresh SVG + vX.Y.Z chip, a popover with the
 * status text (role=status) and one action. Never reloads by itself; the action button is the only way to apply.
 */
export function updateButton(): { el: HTMLElement; dispose(): void } {
  const ico = h('span', { class: 'upd-ico' });
  const dot = h('span', { class: 'upd-dot' });
  dot.hidden = true;
  const ver = h('span', { class: 'upd-ver' }, `v${APP_VERSION}`);
  const btn = h('button', { type: 'button', class: 'btn btn-quiet upd-btn', 'aria-expanded': 'false', 'aria-controls': 'upd-pop' }, ico, dot, ver);
  const msg = h('p', { role: 'status', 'aria-live': 'polite' });
  const act = h('button', { type: 'button', class: 'btn btn-sm' });
  const pop = h('div', { id: 'upd-pop', class: 'upd-pop' }, msg, act);
  pop.hidden = true;
  const el = h('div', { class: 'upd', 'data-state': 'idle' }, btn, pop);

  let flash: ReturnType<typeof setTimeout> | undefined;
  const setIcon = (name: IconName) => ico.replaceChildren(icon(name, 18));

  const render = (s: UpdateState) => {
    clearTimeout(flash);
    el.hidden = s === 'unsupported';
    // "current" shows a check mark for 1.5 s, then returns to the idle look; the text stays in the popover.
    let look: UpdateState = s;
    if (s === 'current') flash = setTimeout(() => el.setAttribute('data-look', 'idle'), CURRENT_FLASH_MS);
    if (s === 'idle') look = 'idle';
    el.setAttribute('data-state', s);
    el.setAttribute('data-look', look);
    setIcon(s === 'current' ? 'check' : s === 'failed' ? 'alert' : 'refresh');
    dot.hidden = s !== 'available';
    const v = getAvailableVersion();
    msg.textContent = s === 'available' ? (v ? t('update.available', { v }) : t('update.availableBuild')) : t(TEXT[s]);
    btn.setAttribute('aria-label', t('update.aria', { v: APP_VERSION }));
    btn.title = t('update.check');
    btn.setAttribute('aria-busy', String(s === 'checking'));
    btn.disabled = s === 'checking' || s === 'applying';
    act.hidden = s === 'checking' || s === 'applying' || s === 'unsupported';
    act.textContent = s === 'available' ? t('update.apply') : t('update.recheck');
    act.classList.toggle('btn-primary', s === 'available');
    if (s === 'available') setOpen(true);
  };

  function setOpen(open: boolean) {
    pop.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
  }

  btn.addEventListener('click', () => {
    const opening = pop.hidden === true;
    setOpen(opening);
    // Opening on a settled state starts a check (a click bypasses the auto-check throttle).
    const s = getUpdateState();
    if (opening && (s === 'idle' || s === 'current' || s === 'failed')) void checkForUpdate();
  });
  act.addEventListener('click', () => (getUpdateState() === 'available' ? applyUpdate() : void checkForUpdate()));
  const onDoc = (e: Event) => !pop.hidden && !el.contains(e.target as Node) && setOpen(false);
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Escape' && !pop.hidden) {
      setOpen(false);
      btn.focus();
    }
  };
  document.addEventListener('click', onDoc);
  document.addEventListener('keydown', onKey);
  const off = onUpdateState(render);
  render(getUpdateState());
  setOpen(false);

  return {
    el,
    dispose() {
      off();
      clearTimeout(flash);
      document.removeEventListener('click', onDoc);
      document.removeEventListener('keydown', onKey);
    },
  };
}
