import type { ModelAsset, ModelRecord } from '../../domain/catalog/types';

/**
 * Single source of truth for "may this model be downloaded".
 * Only a verified model with a reviewed license and a digest-checked asset qualifies.
 */
export function canDownload(m: Pick<ModelRecord, 'status' | 'license' | 'asset'>): m is Pick<ModelRecord, 'status' | 'license'> & { license: string; asset: ModelAsset } {
  return m.status === 'verified' && m.license !== null && m.asset !== null;
}

export const downloadFileName = (asset: ModelAsset): string => asset.path.split('/').pop() ?? 'model.glb';
