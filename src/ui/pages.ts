import { CATEGORY_IDS, type ModelRecord } from '../domain/catalog/types';
import { categoryCounts, serializeQuery, DEFAULT_QUERY } from '../features/gallery/engine';
import { galleryHash } from '../app/router';
import { t, type MessageKey } from '../i18n';
import { clear, h } from './dom';

export function renderCategories(main: HTMLElement, models: ModelRecord[]): void {
  clear(main);
  const counts = categoryCounts(models);
  main.append(
    h('h1', { tabindex: '-1' }, t('categories.title')),
    h(
      'ul',
      { class: 'cat-grid' },
      ...CATEGORY_IDS.map((c) =>
        h('li', {}, h('a', { class: 'cat-card', href: galleryHash(serializeQuery({ ...DEFAULT_QUERY, category: c })) }, h('span', {}, t(`category.${c}` as MessageKey)), h('span', { class: 'meta' }, t('categories.count', { n: counts[c] })))),
      ),
    ),
  );
}

export function renderProse(main: HTMLElement, titleKey: MessageKey, bodyKey: MessageKey): void {
  clear(main);
  main.append(h('div', { class: 'prose' }, h('h1', { tabindex: '-1' }, t(titleKey)), h('p', {}, t(bodyKey))));
}

export function renderNotFound(main: HTMLElement, model: boolean): void {
  clear(main);
  main.append(
    h('div', { class: 'prose' }, h('h1', { tabindex: '-1' }, t(model ? 'notfound.model' : 'notfound.title')), h('p', {}, t('notfound.body')), h('a', { class: 'btn btn-primary', href: galleryHash('') }, t('notfound.home'))),
  );
}

export function renderLoading(main: HTMLElement): void {
  clear(main);
  main.append(
    h('h1', { tabindex: '-1' }, t('gallery.title')),
    h('p', { role: 'status', 'aria-live': 'polite' }, t('status.loading')),
    h('div', { class: 'skeleton', 'aria-hidden': 'true' }),
  );
}

export function renderError(main: HTMLElement, messageKey: MessageKey, retry: () => void): void {
  clear(main);
  main.append(
    h('div', { class: 'error-panel', role: 'alert' }, h('h1', { tabindex: '-1' }, t('error.title')), h('p', {}, t(messageKey)), h('button', { type: 'button', class: 'btn', onclick: retry }, t('error.retry'))),
  );
}
