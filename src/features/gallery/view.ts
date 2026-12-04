import { UNKNOWN_LICENSE, type CategoryId, type GalleryQuery, type ModelRecord } from '../../domain/catalog/types';
import { galleryHash } from '../../app/router';
import { t, type MessageKey } from '../../i18n';
import { clear, h } from '../../ui/dom';
import { createFilterPanel, type FilterValues } from '../../ui/components/filter-panel';
import { icon } from '../../ui/icons';
import { KEYS, readPref, writePref } from '../../infra/storage/prefs';
import { createModelCard } from '../../ui/components/model-card';
import { DEFAULT_QUERY, VIRTUAL_THRESHOLD, runQuery, serializeQuery, windowRows } from './engine';

let lastCardId: string | null = null;
/** Id of the card the user left from, consumed once so Back can restore focus to it. */
export function takeLastCard(): string | null {
  const v = lastCardId;
  lastCardId = null;
  return v;
}

const catLabel = (id: CategoryId) => t(`category.${id}` as MessageKey);
const licLabel = (k: string) => (k === UNKNOWN_LICENSE ? t('license.unknown') : k);

function writeUrl(q: GalleryQuery, replace: boolean) {
  const hash = galleryHash(serializeQuery(q));
  if (replace) history.replaceState(null, '', hash);
  else if (location.hash !== hash) history.pushState(null, '', hash);
}

const filtersOf = (q: GalleryQuery): FilterValues => ({ category: q.category, format: q.format, license: q.license, status: q.status, collection: q.collection, tris: q.tris, size: q.size, animated: q.animated, rigged: q.rigged });

/** Returns a cleanup that detaches the window scroll/resize listeners. */
export function renderGallery(main: HTMLElement, models: ModelRecord[], initial: GalleryQuery, restoreCardId: string | null): () => void {
  clear(main);
  let query = initial;
  let viewMode: 'grid' | 'list' = readPref(KEYS.view) === 'list' ? 'list' : 'grid';

  /* ---- results area ---- */
  const resultsHeading = h('h2', { class: 'sr-only', tabindex: '-1' }, t('gallery.list'));
  const resultsEl = h('div', {});

  const focusResults = () => resultsHeading.focus({ preventScroll: false });

  function commit(next: GalleryQuery, opts: { replace?: boolean; focus?: boolean } = {}) {
    query = next;
    writeUrl(query, !!opts.replace);
    // A new result set starts at the top; otherwise a deep scroll position would land mid-list.
    if (window.scrollY > resultsEl.getBoundingClientRect().top + window.scrollY) window.scrollTo(0, 0);
    renderResults();
    syncControls();
    if (opts.focus) focusResults();
  }

  function chips(): HTMLElement | null {
    const items: [string, () => void][] = [];
    if (query.category) items.push([catLabel(query.category), () => commit({ ...query, category: null }, { focus: true })]);
    if (query.status) items.push([t(`status.${query.status}` as MessageKey), () => commit({ ...query, status: null }, { focus: true })]);
    if (query.collection) items.push([t(`collection.${query.collection}` as MessageKey), () => commit({ ...query, collection: null }, { focus: true })]);
    if (query.tris) items.push([t(`tris.${query.tris}` as MessageKey), () => commit({ ...query, tris: null }, { focus: true })]);
    if (query.size) items.push([t(`size.${query.size}` as MessageKey), () => commit({ ...query, size: null }, { focus: true })]);
    if (query.animated) items.push([`${t('gallery.animated')}: ${t(`yesno.${query.animated}` as MessageKey)}`, () => commit({ ...query, animated: null }, { focus: true })]);
    if (query.rigged) items.push([`${t('gallery.rigged')}: ${t(`yesno.${query.rigged}` as MessageKey)}`, () => commit({ ...query, rigged: null }, { focus: true })]);
    if (query.format) items.push([query.format, () => commit({ ...query, format: null }, { focus: true })]);
    if (query.license) items.push([licLabel(query.license), () => commit({ ...query, license: null }, { focus: true })]);
    if (!items.length) return null;
    return h(
      'ul',
      { class: 'chips' },
      ...items.map(([label, remove]) => h('li', {}, h('button', { type: 'button', class: 'chip', 'aria-label': t('gallery.removeFilter', { label }), onclick: remove }, label, ' ×'))),
      h('li', {}, h('button', { type: 'button', class: 'btn btn-quiet chip-clear', onclick: () => commit({ ...DEFAULT_QUERY, sort: query.sort }, { focus: true }) }, t('gallery.clearAll'))),
    );
  }

  /* ---- results: full render for small lists, windowed ("virtual") above VIRTUAL_THRESHOLD ---- */
  let items: ModelRecord[] = [];
  let virtual = false;
  let gridEl = null as HTMLElement | null;
  let rowH = viewMode === 'list' ? 130 : 340; // estimate until the first rendered row is measured
  let lastKey = '';
  let raf = 0;

  const cardAt = (m: ModelRecord, i: number) => {
    const li = createModelCard(m, (id) => (lastCardId = id));
    if (virtual) {
      li.setAttribute('aria-posinset', String(i + 1));
      li.setAttribute('aria-setsize', String(items.length));
    }
    return li;
  };

  function measure(grid: HTMLElement): { cols: number; rowH: number } {
    const cs = getComputedStyle(grid);
    const cols = Math.max(1, cs.gridTemplateColumns.split(' ').filter(Boolean).length);
    const first = grid.firstElementChild as HTMLElement | null;
    if (first) rowH = first.offsetHeight + (Number.parseFloat(cs.rowGap) || 0);
    return { cols, rowH };
  }

  function renderWindow(force = false) {
    if (!virtual || !gridEl) return;
    const grid = gridEl;
    const m = measure(grid);
    const gridTop = grid.getBoundingClientRect().top + window.scrollY;
    const w = windowRows({ scrollTop: window.scrollY, viewportH: window.innerHeight, gridTop, rowH: m.rowH, cols: m.cols, total: items.length });
    const key = `${w.start}:${w.end}:${w.padTop}:${w.padBottom}:${m.cols}`;
    if (!force && key === lastKey) return;
    lastKey = key;
    grid.style.paddingTop = `${w.padTop}px`;
    grid.style.paddingBottom = `${w.padBottom}px`;
    grid.replaceChildren(...items.slice(w.start, w.end).map((it, k) => cardAt(it, w.start + k)));
  }

  function scheduleWindow() {
    if (!virtual || raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      renderWindow();
    });
  }
  window.addEventListener('scroll', scheduleWindow, { passive: true });
  window.addEventListener('resize', scheduleWindow);

  function renderResults() {
    const r = runQuery(models, query, catLabel);
    items = r.items;
    virtual = r.total > VIRTUAL_THRESHOLD;
    lastKey = '';
    clear(resultsEl);
    gridEl = null;
    const summary = h('p', { class: 'summary', role: 'status', 'aria-live': 'polite' }, r.total ? t('gallery.modelsCount', { n: r.total }) : t('gallery.summaryZero'), ` · ${t('gallery.catalogTotal', { n: models.length })}`);
    resultsEl.append(summary);
    const c = chips();
    if (c) resultsEl.append(c);
    if (r.total === 0) {
      resultsEl.append(
        h(
          'div',
          { class: 'empty' },
          h('p', {}, models.length === 0 ? t('empty.catalog') : t('empty.filtered')),
          models.length ? h('button', { type: 'button', class: 'btn', onclick: () => commit({ ...DEFAULT_QUERY, sort: query.sort }, { focus: true }) }, t('gallery.clearAll')) : null,
        ),
      );
      return;
    }
    gridEl = h('ul', { class: `grid grid-${viewMode}`, 'aria-label': t('gallery.list') });
    resultsEl.append(gridEl);
    if (virtual) renderWindow(true);
    else gridEl.append(...items.map(cardAt));
  }

  /* ---- controls ---- */
  const searchInput = h('input', { type: 'search', id: 'q', autocomplete: 'off', enterkeyhint: 'search', placeholder: t('gallery.searchHint') }) as HTMLInputElement;
  searchInput.value = query.q;
  let composing = false;
  let timer: number | undefined;
  const commitSearch = (replace: boolean) => {
    window.clearTimeout(timer);
    const q = searchInput.value;
    if (q.trim() === query.q.trim()) return;
    commit({ ...query, q }, { replace });
  };
  searchInput.addEventListener('compositionstart', () => (composing = true));
  searchInput.addEventListener('compositionend', () => {
    composing = false;
    timer = window.setTimeout(() => commitSearch(true), 200);
  });
  searchInput.addEventListener('input', () => {
    if (composing) return;
    window.clearTimeout(timer);
    timer = window.setTimeout(() => commitSearch(true), 200);
  });
  searchInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !composing && !e.isComposing) {
      e.preventDefault();
      commitSearch(false);
    }
  });
  const clearBtn = h('button', { type: 'button', class: 'btn btn-quiet search-clear', 'aria-label': t('gallery.searchClear'), onclick: () => {
    searchInput.value = '';
    commit({ ...query, q: '' });
    searchInput.focus();
  } }, '×');

  const sortSel = h('select', { id: 'sort' }, h('option', { value: 'newest' }, t('sort.newest')), h('option', { value: 'name' }, t('sort.name'))) as HTMLSelectElement;
  sortSel.value = query.sort;
  sortSel.addEventListener('change', () => commit({ ...query, sort: sortSel.value as GalleryQuery['sort'] }));

  // Desktop: live filters in the sidebar.
  const sidebarPanel = createFilterPanel(models, filtersOf(query), 'side', (v) => commit({ ...query, ...v }, { focus: false }));

  function syncControls() {
    if (document.activeElement !== searchInput && !composing) searchInput.value = query.q;
    sortSel.value = query.sort;
    sidebarPanel.setValues(filtersOf(query));
  }

  // Mobile/tablet: staged filters in a native dialog. Apply commits atomically, Cancel discards.
  const filterBtn = h('button', { type: 'button', class: 'btn filter-btn' }, t('gallery.filtersOpen'));
  filterBtn.addEventListener('click', () => {
    let draft = filtersOf(query);
    const dlg = h('dialog', { class: 'transient', 'aria-labelledby': 'flt-title' }) as HTMLDialogElement;
    const panel = createFilterPanel(models, draft, 'drawer', (v) => (draft = v));
    const close = () => {
      dlg.close();
      dlg.remove();
      filterBtn.focus();
    };
    dlg.append(
      h('div', { class: 'dlg-head' }, h('h2', { id: 'flt-title' }, t('gallery.filters'))),
      h('div', { class: 'dlg-body' }, panel.el),
      h(
        'div',
        { class: 'dlg-foot' },
        h('button', { type: 'button', class: 'btn btn-quiet', onclick: () => { draft = { category: null, format: null, license: null, status: null, collection: null, tris: null, size: null, animated: null, rigged: null }; panel.setValues(draft); } }, t('gallery.reset')),
        h('button', { type: 'button', class: 'btn', onclick: close }, t('gallery.cancel')),
        h('button', { type: 'button', class: 'btn btn-primary', onclick: () => { const d = draft; close(); commit({ ...query, ...d }, { focus: true }); } }, t('gallery.apply')),
      ),
    );
    dlg.addEventListener('cancel', (e) => { e.preventDefault(); close(); });
    document.body.append(dlg);
    dlg.showModal();
  });


  const viewBtn = (mode: 'grid' | 'list', label: string) =>
    h('button', { type: 'button', class: 'btn btn-icon', 'aria-label': label, title: label, 'aria-pressed': String(viewMode === mode), 'data-view': mode, onclick: () => {
      viewMode = mode;
      writePref(KEYS.view, mode);
      viewToggle.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.view === mode)));
      renderResults();
    } }, icon(mode));
  const viewToggle = h('div', { class: 'view-toggle', role: 'group', 'aria-label': t('gallery.view') }, viewBtn('grid', t('gallery.viewGrid')), viewBtn('list', t('gallery.viewList')));
  filterBtn.prepend(icon('filter'));

  // One row: search grows, sort + view toggle + filters sit beside it. Wraps on narrow screens.
  const toolbar = h(
    'div',
    { class: 'toolbar' },
    h('div', { class: 'field tb-search' }, h('label', { class: 'sr-only', for: 'q' }, t('gallery.search')), h('div', { class: 'search-wrap' }, searchInput, clearBtn)),
    h('div', { class: 'field tb-sort' }, h('label', { class: 'sr-only', for: 'sort' }, t('gallery.sort')), sortSel),
    viewToggle,
    filterBtn,
  );

  main.append(
    h('h1', { tabindex: '-1' }, t('gallery.title')),
    h(
      'div',
      { class: 'gallery' },
      h('aside', { class: 'sidebar', 'aria-label': t('gallery.filters') }, h('div', { class: 'sidebar-head' }, h('span', { class: 'sidebar-title' }, icon('filter', 16), t('gallery.filters')), h('button', { type: 'button', class: 'btn btn-quiet btn-sm', onclick: () => commit({ ...DEFAULT_QUERY, sort: query.sort }, { focus: true }) }, t('gallery.resetAll'))), sidebarPanel.el),
      h('div', {}, toolbar, resultsHeading, resultsEl),
    ),
  );
  renderResults();

  if (restoreCardId) {
    const idx = items.findIndex((m) => m.id === restoreCardId);
    if (idx >= 0 && virtual && gridEl) {
      // Bring the row into the window first, then focus the card.
      const m = measure(gridEl);
      const gridTop = gridEl.getBoundingClientRect().top + window.scrollY;
      window.scrollTo(0, Math.max(0, gridTop + Math.floor(idx / m.cols) * m.rowH - window.innerHeight / 3));
      renderWindow(true);
    }
    const card = main.querySelector<HTMLElement>(`a[data-model-id="${CSS.escape(restoreCardId)}"]`);
    if (card) {
      card.focus({ preventScroll: true });
      if (!virtual) card.scrollIntoView({ block: 'center' });
    }
  }

  return () => {
    window.removeEventListener('scroll', scheduleWindow);
    window.removeEventListener('resize', scheduleWindow);
    cancelAnimationFrame(raf);
  };
}
