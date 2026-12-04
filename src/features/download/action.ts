import type { ModelRecord } from '../../domain/catalog/types';
import { fetchVerifiedAsset } from '../viewer/loader';
import { canDownload, downloadFileName } from './policy';

/** Fetch the asset through the same size + SHA-256 + GLB checks as the viewer, then save those exact bytes. */
export async function downloadModel(m: ModelRecord, base: string): Promise<void> {
  if (!canDownload(m)) throw new Error('download not permitted');
  const bytes = await fetchVerifiedAsset(`${base}${m.asset.path}`, m.asset);
  const url = URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = downloadFileName(m.asset);
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
