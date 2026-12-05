import type { ModelRecord } from '../../domain/catalog/types';
import { t, type MessageKey } from '../../i18n';
import { galleryHash } from '../../app/router';
import { DEFAULT_QUERY, serializeQuery } from '../gallery/engine';
import { clear, h } from '../../ui/dom';
import { formatBytes, formatCount } from '../../ui/format';
import { createDownloadButton } from '../../ui/components/download-button';
import { canDownload } from '../download/policy';
import { createViewerStage } from '../viewer/stage';

/** Canonical public URL for a model: app base + hash route. Gallery state is not included. */
export function canonicalUrl(id: string): string {
  return `${location.origin}${import.meta.env.BASE_URL}#/model/${encodeURIComponent(id)}`;
}

function shareBlock(m: ModelRecord): HTMLElement {
  const url = canonicalUrl(m.id);
  const status = h('p', { class: 'meta', role: 'status', 'aria-live': 'polite' });
  const out = h('div', {});
  const manual = () => {
    // Clipboard denied: expose a selectable URL instead of failing silently.
    const input = h('input', { type: 'text', readonly: true, class: 'share-url', value: url, 'aria-label': t('detail.shareUrl') }) as HTMLInputElement;
    out.replaceChildren(h('p', { class: 'meta' }, t('detail.shareManual')), input);
    input.focus();
    input.select();
  };
  const copy = h('button', { type: 'button', class: 'btn', onclick: async () => {
    try {
      await navigator.clipboard.writeText(url);
      status.textContent = t('detail.shareCopied');
    } catch {
      manual();
    }
  } }, t('detail.shareCopy'));
  const actions = h('div', { class: 'actions' }, copy);
  if (typeof navigator.share === 'function') {
    actions.prepend(h('button', { type: 'button', class: 'btn btn-primary', onclick: async () => {
      try {
        await navigator.share({ title: m.title, url });
      } catch (e) {
        // Cancelling the share sheet is not an error.
        if (!(e instanceof DOMException && e.name === 'AbortError')) manual();
      }
    } }, t('detail.share')));
  }
  return h('section', { class: 'panel', 'aria-labelledby': 'share-h' }, h('h2', { id: 'share-h' }, t('detail.share')), actions, status, out);
}

function flatMapBlock(m: ModelRecord, base: string): HTMLElement | null {
  if (!m.flatMap) return null;
  const src = `${base}${m.flatMap}`;
  return h('section', { class: 'panel', 'aria-labelledby': 'map-h' },
    h('h2', { id: 'map-h' }, t('detail.flatMap')),
    h('a', { href: src, target: '_blank', rel: 'noopener', title: t('detail.flatMapOpen') },
      h('img', { src, alt: t('detail.flatMapAlt', { title: m.title }), loading: 'lazy', decoding: 'async', width: 2048, height: 1024, style: 'width:100%;height:auto;display:block;border-radius:var(--r-md,8px)' })),
    h('p', { class: 'meta' }, t('detail.flatMapHint')));
}

/** Renders the detail page and returns a cleanup that must run before the page is replaced (disposes the viewer). */
export function renderDetail(main: HTMLElement, m: ModelRecord, base: string): () => void {
  clear(main);
  const viewer = createViewerStage(m, base);
  const unknown = t('detail.unknown');
  const row = (k: MessageKey, v: string) => [h('dt', {}, t(k)), h('dd', {}, v)];
  main.append(
    h('nav', { class: 'crumbs', 'aria-label': 'Breadcrumb' }, h('a', { href: galleryHash('') }, t('detail.back'))),
    h('h1', { tabindex: '-1' }, m.title),
    ...(m.status === 'sample' ? [h('p', { class: 'note' }, t('detail.sampleNotice'))] : []),
    h(
      'div',
      { class: 'detail' },
      h(
        'div',
        {},
        viewer.el,
        m.description ? h('p', {}, m.description) : null,
      ),
      h(
        'div',
        {},
        h(
          'section',
          { class: 'panel', 'aria-labelledby': 'lic-h' },
          h('h2', { id: 'lic-h' }, t('detail.licenseTitle')),
          h('p', {}, m.license ?? t('license.unknown')),
          createDownloadButton(m),
          canDownload(m) ? null : h('p', { class: 'meta', style: 'margin-top:8px' }, t('detail.downloadUnavailable')),
        ),
        flatMapBlock(m, base),
        shareBlock(m),
        h(
          'section',
          { class: 'panel', 'aria-labelledby': 'meta-h' },
          h('h2', { id: 'meta-h' }, t('detail.metadata')),
          h(
            'dl',
            { class: 'kv' },
            ...row('detail.id', m.id),
            ...row('detail.version', m.version ?? unknown),
            ...row('detail.status', t(`status.${m.status}` as MessageKey)),
            ...(m.collections.length
              ? [h('dt', {}, t('detail.collections')), h('dd', {}, ...m.collections.flatMap((c, i) => [i ? ', ' : null, h('a', { href: galleryHash(serializeQuery({ ...DEFAULT_QUERY, collection: c })) }, t(`collection.${c}` as MessageKey))]))]
              : []),
            ...row('detail.category', t(`category.${m.category}` as MessageKey)),
            ...row('detail.format', m.format),
            ...row('detail.size', formatBytes(m.bytes, unknown)),
            ...row('detail.animated', m.animated === null ? unknown : t(m.animated ? 'yesno.yes' : 'yesno.no')),
            ...row('detail.rigged', m.rigged === null ? unknown : t(m.rigged ? 'yesno.yes' : 'yesno.no')),
            ...row('detail.triangles', formatCount(m.triangles, unknown)),
            ...row('detail.author', m.author ?? unknown),
            ...row('detail.source', m.source ?? unknown),
            ...row('detail.published', m.publishedAt),
          ),
        ),
      ),
    ),
  );
  return () => viewer.destroy();
}
