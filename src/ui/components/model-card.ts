import type { ModelRecord } from '../../domain/catalog/types';
import { t, type MessageKey } from '../../i18n';
import { modelHash } from '../../app/router';
import { h } from '../dom';
import { formatBytes } from '../format';

/** One main link, no nested interactive content. No fake previews, stars or popularity. */
export function createModelCard(m: ModelRecord, onOpen: (id: string) => void): HTMLElement {
  const thumb = m.thumbnail
    ? h('div', { class: 'thumb' }, h('img', { src: `${import.meta.env.BASE_URL}${m.thumbnail}`, alt: '', loading: 'lazy', width: 400, height: 300 }))
    : h('div', { class: 'thumb' }, h('span', {}, t('card.noThumb')));
  if (m.thumbnail) {
    const img = thumb.querySelector('img')!;
    img.addEventListener('error', () => {
      thumb.replaceChildren(h('span', {}, t('card.noThumb')));
    });
  }
  const unknown = t('license.unknown');
  const link = h(
    'a',
    { class: 'card', href: modelHash(m.id), 'data-model-id': m.id },
    thumb,
    h(
      'div',
      { class: 'card-body' },
      m.sample ? h('span', { class: 'tag' }, t('card.sample')) : null,
      h('span', { class: 'card-title', title: m.title, lang: /^[\x00-\x7f]*$/.test(m.title) ? 'en' : undefined }, m.title),
      h('span', { class: 'meta' }, t(`category.${m.category}` as MessageKey)),
      h('span', { class: 'meta' }, `${m.format} · ${formatBytes(m.bytes, unknown)}`),
      h('span', { class: 'meta' }, `${t('gallery.license')}: ${m.license ?? unknown}`),
    ),
  );
  link.addEventListener('click', () => onOpen(m.id));
  return h('li', {}, link);
}
