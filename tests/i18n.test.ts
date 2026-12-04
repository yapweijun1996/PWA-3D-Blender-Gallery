import { describe, expect, it } from 'vitest';
import en from '../src/i18n/en.json';
import ms from '../src/i18n/ms.json';
import zh from '../src/i18n/zh-Hans.json';

describe('locale tables', () => {
  const keys = (o: object) => Object.keys(o).sort();
  it('zh-Hans has exactly the English key set', () => expect(keys(zh)).toEqual(keys(en)));
  it('ms has exactly the English key set', () => expect(keys(ms)).toEqual(keys(en)));
  it('keeps {placeholders} identical across locales', () => {
    const ph = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort().join();
    for (const k of Object.keys(en) as (keyof typeof en)[]) {
      expect(ph(zh[k]), k).toBe(ph(en[k]));
      expect(ph(ms[k]), k).toBe(ph(en[k]));
    }
  });
});
