import { CATEGORY_IDS, COLLECTION_IDS, SIZE_BUCKETS, STATUS_IDS, TRIANGLE_BUCKETS, YES_NO, UNKNOWN_LICENSE, type CategoryId, type ModelRecord, type CollectionId, type SizeBucketId, type StatusId, type TriangleBucketId, type YesNo } from '../../domain/catalog/types';
import { bucketCounts, categoryCounts, collectionCounts, distinct, licenseKey, sizeBucket, statusCounts, trisBucket, yesNo } from '../../features/gallery/engine';
import { t, type MessageKey } from '../../i18n';
import { h } from '../dom';
import { icon, type IconName } from '../icons';

export interface FilterValues {
  category: CategoryId | null;
  format: string | null;
  license: string | null;
  status: StatusId | null;
  collection: CollectionId | null;
  tris: TriangleBucketId | null;
  size: SizeBucketId | null;
  animated: YesNo | null;
  rigged: YesNo | null;
}

export interface FilterPanel {
  el: HTMLElement;
  setValues(v: FilterValues): void;
}

const licenseLabel = (k: string) => (k === UNKNOWN_LICENSE ? t('license.unknown') : k);

/**
 * Category, format and license as collapsible radio lists with global counts.
 * Used live in the desktop sidebar and staged in the mobile dialog.
 */
export function createFilterPanel(
  models: ModelRecord[],
  initial: FilterValues,
  idPrefix: string,
  onChange: (v: FilterValues) => void,
): FilterPanel {
  let values: FilterValues = { ...initial };
  const emit = () => onChange({ ...values });
  const radios: { input: HTMLInputElement; key: keyof FilterValues }[] = [];

  const countBy = (pick: (m: ModelRecord) => string) => {
    const out = new Map<string, number>();
    for (const m of models) out.set(pick(m), (out.get(pick(m)) ?? 0) + 1);
    return out;
  };

  function section(key: keyof FilterValues, title: string, rows: { value: string | null; label: string; count: number; ico?: IconName }[]) {
    const items = rows.map((r) => {
      const input = h('input', { type: 'radio', name: `${idPrefix}-${key}`, value: r.value ?? '' }) as HTMLInputElement;
      input.checked = values[key] === r.value;
      input.addEventListener('change', () => {
        values = { ...values, [key]: r.value };
        emit();
      });
      radios.push({ input, key });
      return h('label', { class: 'radio cat-item' }, input, r.ico ? icon(r.ico) : null, h('span', { class: 'cat-label' }, r.label), h('span', { class: 'count' }, String(r.count)));
    });
    const d = h('details', { class: 'fsec', open: true }, h('summary', {}, h('span', {}, title), icon('chevron', 16)), h('div', { class: 'fsec-body' }, ...items));
    return d;
  }

  const cats = categoryCounts(models);
  const fmtCounts = countBy((m) => m.format);
  const licCounts = countBy(licenseKey);
  const stCounts = statusCounts(models);
  const colCounts = collectionCounts(models);
  const trisCounts = bucketCounts(models, trisBucket);
  const sizeCounts = bucketCounts(models, sizeBucket);
  const animCounts = bucketCounts(models, (m) => yesNo(m.animated));
  const rigCounts = bucketCounts(models, (m) => yesNo(m.rigged));
  const el = h(
    'div',
    { class: 'fpanel' },
    section('category', t('gallery.category'), [
      { value: null, label: t('gallery.categoryAll'), count: models.length, ico: 'all' },
      ...CATEGORY_IDS.map((c) => ({ value: c as string | null, label: t(`category.${c}` as MessageKey), count: cats[c], ico: c as IconName })),
    ]),
    section('status', t('gallery.status'), [
      { value: null, label: t('gallery.statusAll'), count: models.length },
      ...STATUS_IDS.map((s) => ({ value: s as string | null, label: t(`status.${s}` as MessageKey), count: stCounts[s] })),
    ]),
    section('collection', t('gallery.collection'), [
      { value: null, label: t('gallery.collectionAll'), count: models.length },
      ...COLLECTION_IDS.map((c) => ({ value: c as string | null, label: t(`collection.${c}` as MessageKey), count: colCounts[c] })),
    ]),
    section('format', t('gallery.format'), [
      { value: null, label: t('gallery.formatAll'), count: models.length },
      ...distinct(models, (m) => m.format).map((f) => ({ value: f as string | null, label: f, count: fmtCounts.get(f) ?? 0 })),
    ]),
    section('license', t('gallery.license'), [
      { value: null, label: t('gallery.licenseAll'), count: models.length },
      ...distinct(models, licenseKey).map((k) => ({ value: k as string | null, label: licenseLabel(k), count: licCounts.get(k) ?? 0 })),
    ]),
    section('tris', t('gallery.tris'), [
      { value: null, label: t('gallery.anyValue'), count: models.length },
      ...TRIANGLE_BUCKETS.map((b) => ({ value: b.id as string | null, label: t(`tris.${b.id}` as MessageKey), count: trisCounts.get(b.id) ?? 0 })),
    ]),
    section('size', t('gallery.size'), [
      { value: null, label: t('gallery.anyValue'), count: models.length },
      ...SIZE_BUCKETS.map((b) => ({ value: b.id as string | null, label: t(`size.${b.id}` as MessageKey), count: sizeCounts.get(b.id) ?? 0 })),
    ]),
    section('animated', t('gallery.animated'), [
      { value: null, label: t('gallery.anyValue'), count: models.length },
      ...YES_NO.map((v) => ({ value: v as string | null, label: t(`yesno.${v}` as MessageKey), count: animCounts.get(v) ?? 0 })),
    ]),
    section('rigged', t('gallery.rigged'), [
      { value: null, label: t('gallery.anyValue'), count: models.length },
      ...YES_NO.map((v) => ({ value: v as string | null, label: t(`yesno.${v}` as MessageKey), count: rigCounts.get(v) ?? 0 })),
    ]),
  );
  return {
    el,
    setValues(v) {
      values = { ...v };
      for (const r of radios) r.input.checked = (r.input.value || null) === v[r.key];
    },
  };
}
