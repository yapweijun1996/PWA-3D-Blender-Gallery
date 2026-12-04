import type { ModelRecord } from '../../domain/catalog/types';
import { t, type MessageKey } from '../../i18n';
import { modelHash } from '../../app/router';
import { isFavourite, toggleFavourite } from '../../infra/storage/favourites';
import { h } from '../dom';
import { formatBytes } from '../format';
import { icon } from '../icons';

/**
 * The card body is one main link. Quick actions are siblings of that link (never nested inside it):
 * Preview (opens the detail page), Download (offered only for a reviewed license + verified asset), Favourite (local only).
 * No fake previews, ratings or popularity.
 */
export function createModelCard(m: ModelRecord, onOpen: (id: string) => void): HTMLElement {
  const thumb = m.thumbnail
    ? h('div', { class: 'thumb' }, h('img', { src: `${import.meta.env.BASE_URL}${m.thumbnail}`, alt: '', loading: 'lazy', decoding: 'async', width: 400, height: 300 }))
    : h('div', { class: 'thumb' }, h('span', { class: 'thumb-empty' }, icon('cube', 28), t('card.noThumb')));
  if (m.thumbnail) {
    // Shimmer placeholder until the (lazy) image has decoded; then fade it in. Errors fall back to the text placeholder.
    const img = thumb.querySelector('img')!;
    const settle = () => thumb.classList.remove('is-loading');
    if (!img.complete) thumb.classList.add('is-loading');
    img.addEventListener('load', settle);
    img.addEventListener('error', () => {
      settle();
      img.replaceWith(h('span', { class: 'thumb-empty' }, t('card.noThumb')));
    });
  }
  const unknown = t('license.unknown');
  thumb.append(h('span', { class: `badge badge-${m.status}` }, m.status === 'verified' ? icon('check', 11) : null, t(`status.${m.status}` as MessageKey)));
  if (m.asset) thumb.append(h('span', { class: 'badge badge-3d', title: t('card.has3d') }, icon('cube', 12), '3D'));
  const link = h(
    'a',
    { class: 'card', href: modelHash(m.id), 'data-model-id': m.id },
    thumb,
    h(
      'div',
      { class: 'card-body' },
      h('span', { class: 'card-title', title: m.title, lang: /^[\x00-\x7f]*$/.test(m.title) ? 'en' : undefined }, m.title),
      h('span', { class: 'meta' }, `${t(`category.${m.category}` as MessageKey)} · ${m.format} · ${formatBytes(m.bytes, unknown)}`),
      m.license
        ? h('span', { class: 'meta' }, `${t('gallery.license')}: ${m.license}`)
        : h('span', { class: 'status status-warn' }, t('card.noLicense')),
    ),
  );
  link.addEventListener('click', () => onOpen(m.id));

  const fav = h('button', { type: 'button', class: 'fav' }) as HTMLButtonElement;
  const syncFav = () => {
    const on = isFavourite(m.id);
    fav.setAttribute('aria-pressed', String(on));
    fav.setAttribute('aria-label', t(on ? 'card.favRemove' : 'card.favAdd', { title: m.title }));
    fav.replaceChildren(icon('heart', 16));
  };
  fav.addEventListener('click', () => {
    toggleFavourite(m.id);
    syncFav();
  });
  syncFav();

  const canDownload = false as boolean; // No verified downloads exist yet; enable only for reviewed license + verified asset.
  const actions = h(
    'div',
    { class: 'card-actions' },
    h('a', { class: 'btn btn-sm', href: modelHash(m.id), 'aria-label': t('card.previewLabel', { title: m.title }), onclick: () => onOpen(m.id) }, icon('eye', 14), t('card.preview')),
    h('button', { type: 'button', class: 'btn btn-sm btn-primary', disabled: !canDownload, 'aria-label': t('card.downloadLabel', { title: m.title }), title: t('detail.downloadUnavailable') }, icon('download', 14), t('detail.download')),
  );
  return h('li', { class: 'card-item' }, link, fav, actions);
}
