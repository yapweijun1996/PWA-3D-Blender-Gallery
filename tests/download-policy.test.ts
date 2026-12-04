import { describe, expect, it } from 'vitest';
import { canDownload, downloadFileName } from '../src/features/download/policy';

const asset = { path: 'models/a-b.glb', bytes: 10, sha256: 'a'.repeat(64) };

describe('download policy', () => {
  it('allows only verified + reviewed license + asset', () => {
    expect(canDownload({ status: 'verified', license: 'CC0-1.0', asset })).toBe(true);
    expect(canDownload({ status: 'verified', license: null, asset })).toBe(false);
    expect(canDownload({ status: 'verified', license: 'CC0-1.0', asset: null })).toBe(false);
    for (const status of ['sample', 'draft', 'qa-pending'] as const) expect(canDownload({ status, license: 'CC0-1.0', asset })).toBe(false);
  });
  it('uses the asset basename as the file name', () => expect(downloadFileName(asset)).toBe('a-b.glb'));
});
