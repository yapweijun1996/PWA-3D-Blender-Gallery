import { describe, expect, it } from 'vitest';
import { galleryHash, modelHash, parseHash } from '../src/app/router';

describe('router', () => {
  it('defaults to the gallery', () => {
    expect(parseHash('').name).toBe('gallery');
    expect(parseHash('#/').name).toBe('gallery');
  });
  it('parses model ids and gallery queries', () => {
    expect(parseHash('#/model/MDL-000001')).toEqual({ name: 'model', id: 'MDL-000001' });
    const r = parseHash('#/gallery?q=cube&page=2');
    expect(r.name === 'gallery' && r.query.q === 'cube' && r.query.page === 2).toBe(true);
    expect(parseHash(modelHash('A B/C'))).toEqual({ name: 'model', id: 'A B/C' });
  });
  it('returns notfound for unknown or malformed routes without throwing', () => {
    expect(parseHash('#/nope').name).toBe('notfound');
    expect(parseHash('#/model').name).toBe('notfound');
    expect(parseHash('#/model/a/b').name).toBe('notfound');
    expect(parseHash('#/model/%E0%A4%A').name).toBe('notfound');
  });
  it('builds hashes', () => {
    expect(galleryHash('')).toBe('#/gallery');
    expect(galleryHash('q=a')).toBe('#/gallery?q=a');
  });
});
