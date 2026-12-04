import '../ui/app.css';
import { loadCatalog, CatalogError } from '../domain/catalog/repository';
import type { ModelRecord } from '../domain/catalog/types';
import { renderDetail } from '../features/detail/view';
import { renderGallery, takeLastCard } from '../features/gallery/view';
import { getLocale, setLocale, t, type MessageKey } from '../i18n';
import { renderCategories, renderError, renderLoading, renderNotFound, renderProse } from '../ui/pages';
import { syncThemeColor, watchSystemTheme } from '../ui/theme';
import { parseHash } from './router';
import { registerServiceWorker } from './pwa/update';
import { buildShell, type Shell } from './shell';

const BASE = import.meta.env.BASE_URL;

type Catalog = { status: 'loading' } | { status: 'ready'; models: ModelRecord[] } | { status: 'error'; key: MessageKey };
let catalog: Catalog = { status: 'loading' };
let shell: Shell;
/** Cleanup for the currently rendered page (e.g. disposes the 3D viewer). Always runs before the next render. */
let pageCleanup: (() => void) | null = null;
function runPageCleanup() {
  const c = pageCleanup;
  pageCleanup = null;
  c?.();
}

function setTitle(parts: string[]) {
  document.title = [...parts, t('app.name')].join(' · ');
}

/** focus: move focus to the new page heading. Only true for user-initiated navigation, never on first load. */
function route(focus = false) {
  runPageCleanup();
  document.querySelectorAll('dialog.transient').forEach((d) => d.remove());
  const r = parseHash(location.hash);
  const main = shell.main;
  shell.setCurrentNav(r.name === 'model' ? 'gallery' : r.name);
  let focusHeading = focus;

  if (r.name === 'about') {
    renderProse(main, 'about.title', 'about.body');
    setTitle([t('about.title')]);
  } else if (r.name === 'license') {
    renderProse(main, 'license.title', 'license.body');
    setTitle([t('license.title')]);
  } else if (r.name === 'notfound') {
    renderNotFound(main, false);
    setTitle([t('notfound.title')]);
  } else if (catalog.status === 'loading') {
    renderLoading(main);
  } else if (catalog.status === 'error') {
    renderError(main, catalog.key, () => void load(true));
  } else if (r.name === 'categories') {
    renderCategories(main, catalog.models);
    setTitle([t('categories.title')]);
  } else if (r.name === 'model') {
    const m = catalog.models.find((x) => x.id === r.id);
    if (m) {
      pageCleanup = renderDetail(main, m, BASE);
      setTitle([m.title]);
    } else {
      renderNotFound(main, true);
      setTitle([t('notfound.model')]);
    }
  } else {
    const restore = takeLastCard();
    pageCleanup = renderGallery(main, catalog.models, r.query, restore);
    setTitle([t('gallery.title')]);
    if (restore) focusHeading = false;
  }
  // Move focus to the new page heading on navigation, but never steal focus on first load.
  if (focusHeading) {
    main.querySelector<HTMLElement>('h1')?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }
}

async function load(userInitiated = false) {
  catalog = { status: 'loading' };
  route();
  try {
    catalog = { status: 'ready', models: await loadCatalog(BASE, __BUILD_ID__) };
  } catch (e) {
    const kind = e instanceof CatalogError ? e.kind : 'network';
    catalog = { status: 'error', key: kind === 'network' ? 'error.catalog' : 'error.integrity' };
  }
  route(userInitiated);
}

function mount() {
  runPageCleanup();
  shell?.dispose();
  shell = buildShell(() => {
    mount();
    route();
  });
  const app = document.getElementById('app')!;
  app.replaceChildren(shell.root);
  document.documentElement.lang = getLocale();
}

// Keep the installed PWA at scale 1 on iOS Safari, which can ignore the viewport meta for pinch zoom.
document.addEventListener('gesturestart', (e) => e.preventDefault(), { passive: false });

setLocale(getLocale());
watchSystemTheme();
syncThemeColor();
mount();
window.addEventListener('hashchange', () => route(true));
void registerServiceWorker(BASE);
void load();
