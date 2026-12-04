import { CATEGORY_IDS, UNKNOWN_LICENSE, type CategoryId, type ModelRecord } from '../../domain/catalog/types';
import { categoryCounts, distinct, licenseKey } from '../../features/gallery/engine';
import { t, type MessageKey } from '../../i18n';
import { h } from '../dom';
import { icon } from '../icons';

export interface FilterValues {
  category: CategoryId | null;
  format: string | null;
  license: string | null;
}

export interface FilterPanel {
  el: HTMLElement;
  setValues(v: FilterValues): void;
}

const licenseLabel = (k: string) => (k === UNKNOWN_LICENSE ? t('license.unknown') : k);

/** Category radios (global counts), format select, license select. Used live on desktop and staged on mobile. */
export function createFilterPanel(
  models: ModelRecord[],
  initial: FilterValues,
  idPrefix: string,
  onChange: (v: FilterValues) => void,
): FilterPanel {
  let values: FilterValues = { ...initial };
  const counts = categoryCounts(models);
  const emit = () => onChange({ ...values });

  const radios: HTMLInputElement[] = [];
  const catRadio = (id: CategoryId | null, label: string, count: number) => {
    const input = h('input', { type: 'radio', name: `${idPrefix}-cat`, value: id ?? '' }) as HTMLInputElement;
    input.checked = values.category === id;
    input.addEventListener('change', () => {
      values = { ...values, category: id };
      emit();
    });
    radios.push(input);
    return h('label', { class: 'radio cat-item' }, input, icon(id ?? 'all'), h('span', { class: 'cat-label' }, label), h('span', { class: 'count' }, String(count)));
  };
  const catSet = h(
    'fieldset',
    {},
    h('legend', {}, t('gallery.category')),
    catRadio(null, t('gallery.categoryAll'), models.length),
    ...CATEGORY_IDS.map((c) => catRadio(c, t(`category.${c}` as MessageKey), counts[c])),
  );

  const select = (id: string, label: string, allLabel: string, options: [string, string][], key: 'format' | 'license') => {
    const sel = h('select', { id: `${idPrefix}-${id}` }, h('option', { value: '' }, allLabel), ...options.map(([v, l]) => h('option', { value: v }, l)));
    sel.value = values[key] ?? '';
    sel.addEventListener('change', () => {
      values = { ...values, [key]: sel.value || null };
      emit();
    });
    return { sel, field: h('div', { class: 'field' }, h('label', { for: `${idPrefix}-${id}` }, label), sel) };
  };
  const fmt = select('format', t('gallery.format'), t('gallery.formatAll'), distinct(models, (m) => m.format).map((f) => [f, f]), 'format');
  const lic = select(
    'license',
    t('gallery.license'),
    t('gallery.licenseAll'),
    distinct(models, licenseKey).map((k) => [k, licenseLabel(k)]),
    'license',
  );

  const el = h('div', {}, catSet, h('div', { class: 'field', style: 'margin-bottom:16px' }, fmt.field), h('div', { class: 'field' }, lic.field));
  return {
    el,
    setValues(v) {
      values = { ...v };
      radios.forEach((r) => (r.checked = (r.value || null) === v.category));
      fmt.sel.value = v.format ?? '';
      lic.sel.value = v.license ?? '';
    },
  };
}
