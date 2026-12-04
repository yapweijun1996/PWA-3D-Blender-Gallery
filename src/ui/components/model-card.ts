import type { ModelRecord } from '../../domain/catalog/types';
import { t, type MessageKey } from '../../i18n';
import { modelHash } from '../../app/router';
import { h } from '../dom';
import { icon } from '../icons';
import { formatBytes } from '../format';

/** One main link, no nested interactive content. No fake previews, stars or popularity. */
export function createModelCard(m: ModelRecord, onOpen: (id: string) => void): HTMLElement {
  const thumb = m.thumbnail
    ? h('div', { class: 'thumb' }, h('img', { src: `${import.meta.env.BASE_URL}${m.thumbnail}`, alt: '', loading: 'lazy', width: 400, height: 300 }))
    : h('div', { class: 'thumb' }, h('span', { class: 'thumb-empty' }, icon('cube', 28), t('card.noThumb')));
  if (m.thumbnail) {
    const img = thumb.querySelector('img')!;
    img.addEventListener('error', () => {
      img.replaceWith(h('span', { class: 'thumb-empty' }, t('card.noThumb')));
    });
  }
  const unknown = t('license.unknown');
  if (m.sample) thumb.append(h('span', { class: 'badge badge-sample' }, t('card.sample')));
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
  return h('li', {}, link);
}
