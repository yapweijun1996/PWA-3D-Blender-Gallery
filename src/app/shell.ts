import { LOCALES, getLocale, isLocale, setLocale, t, type MessageKey } from '../i18n';
import { h } from '../ui/dom';
import { icon } from '../ui/icons';
import { PALETTE_IDS, THEME_PREFS, isPalette, isThemePref } from '../ui/palettes';
import { getPalette, getThemePref, setPalette, setThemePref } from '../ui/theme';
import { applyUpdate, checkForUpdate, getUpdateState, onUpdateState, type UpdateState } from './pwa/update';

export interface Shell {
  root: HTMLElement;
  main: HTMLElement;
  setCurrentNav(name: string): void;
  dispose(): void;
}

const NAV: { name: string; hash: string; key: MessageKey }[] = [
  { name: 'gallery', hash: '#/gallery', key: 'nav.gallery' },
  { name: 'categories', hash: '#/categories', key: 'nav.categories' },
  { name: 'about', hash: '#/about', key: 'nav.about' },
  { name: 'license', hash: '#/license', key: 'nav.license' },
];

const UPDATE_TEXT: Record<UpdateState, MessageKey> = {
  unsupported: 'update.unsupported',
  current: 'update.current',
  checking: 'update.checking',
  available: 'update.available',
  applying: 'update.applying',
  failed: 'update.failed',
};

function settingsDialog(onLocale: () => void): HTMLDialogElement {
  const warn = h('p', { class: 'note', role: 'status', hidden: true }, t('settings.storageWarn'));
  const note = (ok: boolean) => {
    if (!ok) warn.hidden = false;
  };
  const select = (id: string, label: string, options: [string, string][], value: string, onChange: (v: string) => void) => {
    const sel = h('select', { id }, ...options.map(([v, l]) => h('option', { value: v }, l))) as HTMLSelectElement;
    sel.value = value;
    sel.addEventListener('change', () => onChange(sel.value));
    return h('div', { class: 'field', style: 'margin-bottom:16px' }, h('label', { for: id }, label), sel);
  };
  const dlg = h('dialog', { 'aria-labelledby': 'set-title' }) as HTMLDialogElement;
  dlg.append(
    h('div', { class: 'dlg-head' }, h('h2', { id: 'set-title' }, t('settings.title'))),
    h(
      'div',
      { class: 'dlg-body' },
      select('set-lang', t('settings.language'), LOCALES.map((l) => [l, t(`lang.${l}` as MessageKey)]), getLocale(), (v) => {
        if (!isLocale(v)) return;
        note(setLocale(v));
        dlg.close();
        onLocale();
      }),
      select('set-theme', t('settings.theme'), THEME_PREFS.map((p) => [p, t(`theme.${p}` as MessageKey)]), getThemePref(), (v) => isThemePref(v) && note(setThemePref(v))),
      select('set-palette', t('settings.palette'), PALETTE_IDS.map((p) => [p, t(`palette.${p}` as MessageKey)]), getPalette(), (v) => isPalette(v) && note(setPalette(v))),
      warn,
    ),
    h('div', { class: 'dlg-foot' }, h('button', { type: 'button', class: 'btn btn-primary', onclick: () => dlg.close() }, t('settings.close'))),
  );
  return dlg;
}

export function buildShell(onLocale: () => void): Shell {
  const main = h('main', { id: 'main', tabindex: '-1' });
  const navLinks = NAV.map((n) => h('a', { href: n.hash, 'data-nav': n.name }, t(n.key)));
  const offline = h('div', { class: 'banner', role: 'status', hidden: !navigator.onLine }, t('status.offline'));
  offline.hidden = navigator.onLine;
  const setOnline = () => (offline.hidden = navigator.onLine);
  window.addEventListener('online', setOnline);
  window.addEventListener('offline', setOnline);

  const dlg = settingsDialog(onLocale);
  const settingsBtn = h('button', { type: 'button', class: 'btn btn-quiet btn-icon', 'aria-label': t('settings.open'), title: t('settings.open'), onclick: () => dlg.showModal() }, icon('settings', 20));

  const updateMsg = h('span', { role: 'status', 'aria-live': 'polite' });
  const updateBtn = h('button', { type: 'button', class: 'btn' });
  const renderUpdate = (s: UpdateState) => {
    updateMsg.textContent = t(UPDATE_TEXT[s]);
    updateBtn.hidden = s === 'unsupported';
    updateBtn.disabled = s === 'checking' || s === 'applying';
    updateBtn.textContent = s === 'available' ? t('update.apply') : t('update.check');
    updateBtn.classList.toggle('btn-primary', s === 'available');
  };
  updateBtn.addEventListener('click', () => (getUpdateState() === 'available' ? applyUpdate() : void checkForUpdate()));
  const off = onUpdateState(renderUpdate);
  renderUpdate(getUpdateState());

  const root = h(
    'div',
    { class: 'shell' },
    h('a', { class: 'skip', href: '#main', onclick: (e: Event) => { e.preventDefault(); main.focus(); } }, t('skip')),
    offline,
    h(
      'header',
      { class: 'topbar' },
      h(
        'div',
        { class: 'topbar-in' },
        h('a', { class: 'brand', href: '#/gallery' }, h('img', { src: `${import.meta.env.BASE_URL}icons/icon-192.png`, alt: '' }), h('span', {}, t('app.name'))),
        h('nav', { class: 'nav', 'aria-label': t('nav.main') }, ...navLinks),
        settingsBtn,
      ),
    ),
    main,
    h('footer', { class: 'footer' }, h('div', { class: 'footer-in' }, h('span', {}, t('footer.version', { id: __BUILD_ID__ })), updateBtn, updateMsg)),
  );
  root.append(dlg);

  return {
    root,
    main,
    setCurrentNav(name) {
      navLinks.forEach((a) => (a.dataset.nav === name ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')));
    },
    dispose() {
      off();
      window.removeEventListener('online', setOnline);
      window.removeEventListener('offline', setOnline);
    },
  };
}
