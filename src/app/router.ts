import { parseQuery } from '../features/gallery/engine';
import type { GalleryQuery } from '../domain/catalog/types';

export type Route =
  | { name: 'gallery'; query: GalleryQuery }
  | { name: 'categories' }
  | { name: 'model'; id: string }
  | { name: 'about' }
  | { name: 'license' }
  | { name: 'notfound'; hash: string };

/** Parse a location hash such as "#/model/MDL-1" or "#/gallery?q=cube". Unknown input never throws. */
export function parseHash(hash: string): Route {
  const raw = hash.replace(/^#/, '');
  if (raw === '' || raw === '/') return { name: 'gallery', query: parseQuery(new URLSearchParams()) };
  const [path, search = ''] = raw.split('?', 2) as [string, string?];
  const parts = path.split('/').filter(Boolean);
  const head = parts[0];
  if (head === 'gallery' && parts.length === 1) return { name: 'gallery', query: parseQuery(new URLSearchParams(search)) };
  if (head === 'categories' && parts.length === 1) return { name: 'categories' };
  if (head === 'about' && parts.length === 1) return { name: 'about' };
  if (head === 'license' && parts.length === 1) return { name: 'license' };
  if (head === 'model' && parts.length === 2) {
    try {
      return { name: 'model', id: decodeURIComponent(parts[1]!) };
    } catch {
      return { name: 'notfound', hash };
    }
  }
  return { name: 'notfound', hash };
}

export const galleryHash = (qs: string) => '#/gallery' + (qs ? '?' + qs : '');
export const modelHash = (id: string) => '#/model/' + encodeURIComponent(id);
