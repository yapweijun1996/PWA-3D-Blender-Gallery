import { describe, expect, it } from 'vitest';
import { compareSemver, parseSemver } from '../src/app/pwa/semver';

describe('semver', () => {
  it('parses strict MAJOR.MINOR.PATCH only', () => {
    expect(parseSemver('1.2.3')).toEqual([1, 2, 3]);
    for (const bad of ['1.2', 'v1.2.3', '1.2.3-beta', '1.2.3.4', '', null, 3]) expect(parseSemver(bad)).toBeNull();
  });
  it('compares numerically, not as strings', () => {
    expect(compareSemver('7.10.0', '7.9.0')).toBe(1);
    expect(compareSemver('0.1.0', '0.1.0')).toBe(0);
    expect(compareSemver('0.1.0', '0.2.0')).toBe(-1);
  });
  it('returns null for invalid input so it is never "available"', () => {
    expect(compareSemver('x', '1.0.0')).toBeNull();
  });
});
