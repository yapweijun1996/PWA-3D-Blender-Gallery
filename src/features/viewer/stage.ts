import type { ModelRecord } from '../../domain/catalog/types';
import { t, type MessageKey } from '../../i18n';
import { h } from '../../ui/dom';
import { webglSupported } from './capability';
import { ViewerSession, type Engine, type ViewerErrorKind, type ViewerSnapshot, type ViewerState } from './lifecycle';
import { fetchVerifiedAsset } from './loader';

const ROTATE_STEP = (15 * Math.PI) / 180;
const PAN_STEP = 0.05;
const ZOOM_STEP = 1.15;

const STATE_TEXT: Partial<Record<ViewerState, MessageKey>> = {
  fetching: 'viewer.state.fetching',
  verifying: 'viewer.state.verifying',
  decoding: 'viewer.state.decoding',
  'first-frame': 'viewer.state.firstFrame',
  ready: 'viewer.state.ready',
  suspended: 'viewer.state.suspended',
  'context-lost': 'viewer.state.contextLost',
  cancelled: 'viewer.state.cancelled',
  unsupported: 'viewer.state.unsupported',
};
const ERROR_TEXT: Record<ViewerErrorKind, MessageKey> = {
  network: 'viewer.err.network',
  size: 'viewer.err.size',
  integrity: 'viewer.err.integrity',
  invalid: 'viewer.err.invalid',
  'unsupported-asset': 'viewer.err.unsupportedAsset',
  timeout: 'viewer.err.timeout',
  bounds: 'viewer.err.bounds',
  context: 'viewer.err.context',
  generic: 'viewer.err.generic',
};
const BUSY: ReadonlySet<ViewerState> = new Set(['fetching', 'verifying', 'decoding', 'first-frame']);
const LIVE: ReadonlySet<ViewerState> = new Set(['ready', 'suspended', 'context-lost']);

/** Diagnostic: number of live viewer engines. The MDS contract allows at most one. */
let liveEngines = 0;
function trackEngines(delta: number) {
  liveEngines += delta;
  document.body.dataset.viewerEngines = String(liveEngines);
}

export interface ViewerStage {
  el: HTMLElement;
  destroy(): void;
}

export function createViewerStage(m: ModelRecord, base: string): ViewerStage {
  const asset = m.asset;
  const host = h('div', { class: 'viewer-host' });
  const poster = h('span', { class: 'viewer-poster' }, t('card.noThumb'));
  const stage = h('div', { class: 'stage viewer-surface', role: 'group', 'aria-label': `${t('detail.poster')}: ${m.title}` }, host, poster);
  const status = h('p', { class: 'meta viewer-status', role: 'status', 'aria-live': 'polite' });
  const progress = h('progress', { class: 'viewer-progress', hidden: true, 'aria-label': t('viewer.state.fetching') });
  const primary = h('button', { type: 'button', class: 'btn btn-primary' });
  const root = h('div', { class: 'viewer', 'data-viewer-state': 'poster' }, stage, status, progress);

  if (!asset) {
    root.append(h('p', { class: 'meta' }, t('detail.view3dUnavailable')));
    return { el: root, destroy() {} };
  }

  // ---- session -------------------------------------------------------------------------------
  let session: ViewerSession<unknown>;
  const loadEngine = async (): Promise<Engine<unknown>> => {
    const { createThreeEngine } = await import('./three-engine');
    const engine = createThreeEngine({ host, onContextLost: () => session.contextLost() }) as Engine<unknown>;
    trackEngines(1);
    const destroy = engine.destroy.bind(engine);
    let done = false;
    engine.destroy = () => {
      if (done) return;
      done = true;
      destroy();
      trackEngines(-1);
    };
    return engine;
  };

  const coarse = window.matchMedia('(pointer: coarse)');
  let interact = !coarse.matches;
  const interactBtn = h('button', { type: 'button', class: 'btn', 'aria-pressed': 'false', hidden: true, onclick: () => setInteract(!interact) }, t('viewer.interact'));
  function setInteract(on: boolean) {
    interact = on;
    interactBtn.setAttribute('aria-pressed', String(on));
    session.controls?.setEngaged(on);
  }

  // ---- toolbar -------------------------------------------------------------------------------
  const ctl = () => session.controls;
  const btn = (label: MessageKey, glyph: string, run: () => void) =>
    h('button', { type: 'button', class: 'btn viewer-tool', 'aria-label': t(label), title: t(label), onclick: run }, glyph);
  const group = (id: string, title: MessageKey, ...items: HTMLElement[]) =>
    h('div', { class: 'viewer-group', role: 'group', 'aria-labelledby': id }, h('span', { id, class: 'meta' }, t(title)), h('div', { class: 'viewer-row' }, ...items));
  const toolbar = h(
    'div',
    { class: 'viewer-toolbar', role: 'toolbar', 'aria-label': t('viewer.toolbar'), hidden: true },
    group('vt-rot', 'viewer.rotate',
      btn('viewer.rotateLeft', '←', () => ctl()?.rotate(ROTATE_STEP, 0)),
      btn('viewer.rotateRight', '→', () => ctl()?.rotate(-ROTATE_STEP, 0)),
      btn('viewer.rotateUp', '↑', () => ctl()?.rotate(0, -ROTATE_STEP)),
      btn('viewer.rotateDown', '↓', () => ctl()?.rotate(0, ROTATE_STEP))),
    group('vt-pan', 'viewer.pan',
      btn('viewer.panLeft', '⇠', () => ctl()?.pan(-PAN_STEP, 0)),
      btn('viewer.panRight', '⇢', () => ctl()?.pan(PAN_STEP, 0)),
      btn('viewer.panUp', '⇡', () => ctl()?.pan(0, PAN_STEP)),
      btn('viewer.panDown', '⇣', () => ctl()?.pan(0, -PAN_STEP))),
    group('vt-zoom', 'viewer.zoom',
      btn('viewer.zoomIn', '+', () => ctl()?.zoom(ZOOM_STEP)),
      btn('viewer.zoomOut', '−', () => ctl()?.zoom(1 / ZOOM_STEP))),
    group('vt-view', 'viewer.view', btn('viewer.reset', '⟲', () => ctl()?.reset()), interactBtn),
  );
  root.append(h('div', { class: 'actions viewer-actions' }, primary), toolbar);

  // ---- keyboard (only while the canvas itself has focus; nothing is captured globally) ---------
  const onKey = (e: KeyboardEvent) => {
    const c = ctl();
    if (!c || !(e.target instanceof HTMLCanvasElement) || e.altKey || e.ctrlKey || e.metaKey) return;
    const pan = e.shiftKey;
    let handled = true;
    switch (e.key) {
      case 'ArrowLeft': pan ? c.pan(-PAN_STEP, 0) : c.rotate(ROTATE_STEP, 0); break;
      case 'ArrowRight': pan ? c.pan(PAN_STEP, 0) : c.rotate(-ROTATE_STEP, 0); break;
      case 'ArrowUp': pan ? c.pan(0, PAN_STEP) : c.rotate(0, -ROTATE_STEP); break;
      case 'ArrowDown': pan ? c.pan(0, -PAN_STEP) : c.rotate(0, ROTATE_STEP); break;
      case '+': case '=': c.zoom(ZOOM_STEP); break;
      case '-': case '_': c.zoom(1 / ZOOM_STEP); break;
      case '0': c.reset(); break;
      case 'Escape':
        if (coarse.matches) setInteract(false);
        (e.target as HTMLElement).blur();
        break;
      default: handled = false;
    }
    if (handled) e.preventDefault();
  };
  host.addEventListener('keydown', onKey);

  // ---- render of snapshots -------------------------------------------------------------------
  const primaryFor = (s: ViewerState): { label: MessageKey; act: () => void } | null => {
    if (s === 'poster') return { label: 'detail.view3d', act: () => session.start() };
    if (s === 'cancelled' || s === 'error') return { label: 'viewer.retry', act: () => session.start() };
    if (BUSY.has(s)) return { label: 'viewer.cancel', act: () => session.cancel() };
    return null;
  };
  let primaryAct: () => void = () => undefined;
  primary.addEventListener('click', () => primaryAct());

  function render(snap: ViewerSnapshot) {
    const s = snap.state;
    root.dataset.viewerState = s;
    stage.setAttribute('aria-busy', String(BUSY.has(s)));
    const key = s === 'error' && snap.error ? ERROR_TEXT[snap.error] : STATE_TEXT[s];
    status.textContent = key ? t(key) : '';
    const p = snap.progress;
    progress.hidden = !(s === 'fetching' && p && p.total > 0);
    if (p && p.total > 0) {
      progress.max = p.total;
      progress.value = p.received;
    }
    poster.hidden = s === 'ready' || s === 'suspended' || s === 'context-lost';
    toolbar.hidden = !LIVE.has(s);
    interactBtn.hidden = !coarse.matches || !LIVE.has(s);

    const hadFocus = root.contains(document.activeElement) || document.activeElement === document.body;
    const next = primaryFor(s);
    primary.hidden = !next;
    if (next) {
      primary.textContent = t(next.label);
      primaryAct = next.act;
      if (hadFocus && !root.contains(document.activeElement)) primary.focus({ preventScroll: true });
    }
    if (s === 'ready') {
      session.controls?.setEngaged(interact);
      const canvas = host.querySelector('canvas');
      canvas?.setAttribute('aria-label', t('viewer.canvasLabel', { title: m.title }));
      applyVisibility();
    }
  }

  session = new ViewerSession<unknown>({
    supported: webglSupported,
    fetchAsset: (hooks) => fetchVerifiedAsset(base + asset.path, asset, hooks),
    loadEngine,
    onChange: render,
  });

  // ---- suspend while hidden or off-screen ------------------------------------------------------
  let inView = true;
  function applyVisibility() {
    if (inView && !document.hidden) session.resume();
    else session.suspend();
  }
  const io = new IntersectionObserver((entries) => {
    inView = entries.some((e) => e.isIntersecting);
    applyVisibility();
  });
  io.observe(root);
  document.addEventListener('visibilitychange', applyVisibility);

  render({ state: 'poster' });

  return {
    el: root,
    destroy() {
      io.disconnect();
      document.removeEventListener('visibilitychange', applyVisibility);
      host.removeEventListener('keydown', onKey);
      session.dispose();
    },
  };
}
