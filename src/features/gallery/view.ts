import { UNKNOWN_LICENSE, type CategoryId, type GalleryQuery, type ModelRecord } from '../../domain/catalog/types';
import { galleryHash } from '../../app/router';
import { t, type MessageKey } from '../../i18n';
import { clear, h } from '../../ui/dom';
import { createFilterPanel, type FilterValues } from '../../ui/components/filter-panel';
import { icon } from '../../ui/icons';
import { KEYS, readPref, writePref } from '../../infra/storage/prefs';
import { createModelCard } from '../../ui/components/model-card';
import { DEFAULT_QUERY, runQuery, serializeQuery, type PageResult } from './engine';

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

export function renderGallery(main: HTMLElement, models: ModelRecord[], initial: GalleryQuery, restoreCardId: string | null): void {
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
    renderResults();
    syncControls();
    if (opts.focus) focusResults();
  }

  function chips(): HTMLElement | null {
    const items: [string, () => void][] = [];
    if (query.category) items.push([catLabel(query.category), () => commit({ ...query, category: null, page: 1 }, { focus: true })]);
    if (query.status) items.push([t(`status.${query.status}` as MessageKey), () => commit({ ...query, status: null, page: 1 }, { focus: true })]);
    if (query.collection) items.push([t(`collection.${query.collection}` as MessageKey), () => commit({ ...query, collection: null, page: 1 }, { focus: true })]);
    if (query.tris) items.push([t(`tris.${query.tris}` as MessageKey), () => commit({ ...query, tris: null, page: 1 }, { focus: true })]);
    if (query.size) items.push([t(`size.${query.size}` as MessageKey), () => commit({ ...query, size: null, page: 1 }, { focus: true })]);
    if (query.animated) items.push([`${t('gallery.animated')}: ${t(`yesno.${query.animated}` as MessageKey)}`, () => commit({ ...query, animated: null, page: 1 }, { focus: true })]);
    if (query.rigged) items.push([`${t('gallery.rigged')}: ${t(`yesno.${query.rigged}` as MessageKey)}`, () => commit({ ...query, rigged: null, page: 1 }, { focus: true })]);
    if (query.format) items.push([query.format, () => commit({ ...query, format: null, page: 1 }, { focus: true })]);
    if (query.license) items.push([licLabel(query.license), () => commit({ ...query, license: null, page: 1 }, { focus: true })]);
    if (!items.length) return null;
    return h(
      'ul',
      { class: 'chips' },
      ...items.map(([label, remove]) => h('li', {}, h('button', { type: 'button', class: 'chip', 'aria-label': t('gallery.removeFilter', { label }), onclick: remove }, label, ' ×'))),
      h('li', {}, h('button', { type: 'button', class: 'btn btn-quiet chip-clear', onclick: () => commit({ ...DEFAULT_QUERY, sort: query.sort }, { focus: true }) }, t('gallery.clearAll'))),
    );
  }

  function pager(r: PageResult): HTMLElement | null {
    if (r.pageCount <= 1) return null;
    const go = (p: number) => commit({ ...query, page: p }, { focus: true });
    const btn = (label: string, p: number, opts: { current?: boolean; disabled?: boolean; aria?: string } = {}) =>
      h('button', { type: 'button', class: 'btn', 'aria-current': opts.current ? 'page' : null, 'aria-label': opts.aria ?? null, disabled: opts.disabled, onclick: () => go(p) }, label);
    const nums = new Set<number>([1, r.pageCount, r.page - 1, r.page, r.page + 1]);
    const sorted = [...nums].filter((n) => n >= 1 && n <= r.pageCount).sort((a, b) => a - b);
    const parts: (HTMLElement | string)[] = [];
    let prev = 0;
    for (const n of sorted) {
      if (n - prev > 1) parts.push(h('span', { 'aria-hidden': 'true' }, '…'));
      parts.push(btn(String(n), n, { current: n === r.page, aria: t('page.n', { n }) }));
      prev = n;
    }
    return h(
      'nav',
      { class: 'pager', 'aria-label': t('page.nav') },
      btn(t('page.prev'), r.page - 1, { disabled: r.page <= 1 }),
      ...parts,
      btn(t('page.next'), r.page + 1, { disabled: r.page >= r.pageCount }),
      h('span', { class: 'sr-only' }, t('page.of', { page: r.page, count: r.pageCount })),
    );
  }

  function renderResults() {
    const r = runQuery(models, query, catLabel);
    // Out-of-range page numbers in the URL are normalized once.
    if (r.page !== query.page) {
      query = { ...query, page: r.page };
      writeUrl(query, true);
    }
    clear(resultsEl);
    const summary = h('p', { class: 'summary', role: 'status', 'aria-live': 'polite' }, r.total ? t('gallery.summary', { from: r.from, to: r.to, total: r.total }) : t('gallery.summaryZero'), ` · ${t('gallery.catalogTotal', { n: models.length })}`);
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
    resultsEl.append(h('ul', { class: `grid grid-${viewMode}`, 'aria-label': t('gallery.list') }, ...r.items.map((m) => createModelCard(m, (id) => (lastCardId = id)))));
    const p = pager(r);
    if (p) resultsEl.append(p);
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
    commit({ ...query, q, page: 1 }, { replace });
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
    commit({ ...query, q: '', page: 1 });
    searchInput.focus();
  } }, '×');

  const sortSel = h('select', { id: 'sort' }, h('option', { value: 'newest' }, t('sort.newest')), h('option', { value: 'name' }, t('sort.name'))) as HTMLSelectElement;
  sortSel.value = query.sort;
  sortSel.addEventListener('change', () => commit({ ...query, sort: sortSel.value as GalleryQuery['sort'], page: 1 }));

  // Desktop: live filters in the sidebar.
  const sidebarPanel = createFilterPanel(models, filtersOf(query), 'side', (v) => commit({ ...query, ...v, page: 1 }, { focus: false }));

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
        h('button', { type: 'button', class: 'btn btn-primary', onclick: () => { const d = draft; close(); commit({ ...query, ...d, page: 1 }, { focus: true }); } }, t('gallery.apply')),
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
    const card = main.querySelector<HTMLElement>(`a[data-model-id="${CSS.escape(restoreCardId)}"]`);
    if (card) {
      card.focus({ preventScroll: true });
      card.scrollIntoView({ block: 'center' });
    }
  }
}
