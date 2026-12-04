import type { ModelRecord } from '../../domain/catalog/types';
import { downloadModel } from '../../features/download/action';
import { canDownload } from '../../features/download/policy';
import { t } from '../../i18n';
import { h } from '../dom';
import { icon } from '../icons';

/** Enabled only when the policy allows it; otherwise disabled with the reason as a tooltip. */
export function createDownloadButton(m: ModelRecord, opts: { compact?: boolean } = {}): HTMLButtonElement {
  const allowed = canDownload(m);
  const btn = h('button', {
    type: 'button',
    class: `btn ${opts.compact ? 'btn-sm' : ''} ${allowed ? 'btn-primary' : ''}`.trim(),
    disabled: !allowed,
    'aria-label': t(allowed ? 'card.downloadAction' : 'card.downloadLabel', { title: m.title }),
    title: allowed ? undefined : t('detail.downloadUnavailable'),
  }) as HTMLButtonElement;
  const idle = () => btn.replaceChildren(icon('download', opts.compact ? 14 : 16), t('detail.download'));
  idle();
  if (!allowed) return btn;
  btn.addEventListener('click', async () => {
    btn.disabled = true;
    btn.replaceChildren(t('download.busy'));
    try {
      await downloadModel(m, import.meta.env.BASE_URL);
      idle();
    } catch {
      btn.replaceChildren(t('download.failed'));
      setTimeout(idle, 3000);
    } finally {
      setTimeout(() => (btn.disabled = false), 400);
    }
  });
  return btn;
}
