export const CATEGORY_IDS = ['props', 'furniture', 'vehicles', 'architecture', 'characters', 'scenes'] as const;
export type CategoryId = (typeof CATEGORY_IDS)[number];

export const SORT_KEYS = ['newest', 'name'] as const;
export type SortKey = (typeof SORT_KEYS)[number];

/** A viewable/downloadable artifact. The digest is what the viewer verifies before decoding. */
export interface ModelAsset {
  /** Same-origin path relative to the app base, e.g. models/x.glb */
  path: string;
  /** Exact byte length of the file. */
  bytes: number;
  /** Lowercase hex SHA-256 of the exact file bytes. */
  sha256: string;
}

/** Hard ceiling for a previewable GLB (MDS: 25 MiB pending device qualification). */
export const MAX_GLB_BYTES = 25 * 1024 * 1024;

/** One published catalog record. Unknown optional values are null, never zero. */
export interface ModelRecord {
  id: string;
  title: string;
  description: string | null;
  category: CategoryId;
  format: string;
  tags: string[];
  /** ISO date (YYYY-MM-DD) */
  publishedAt: string;
  bytes: number | null;
  /** SPDX-like short license label; null = unknown / not reviewed. */
  license: string | null;
  author: string | null;
  source: string | null;
  version: string | null;
  triangles: number | null;
  /** Relative to the app base; null shows a text placeholder, never a fake preview. */
  thumbnail: string | null;
  /** The previewable GLB, or null when the model has no verified artifact. */
  asset: ModelAsset | null;
  /** Entries that are demo data only. They must never look like real assets. */
  sample: boolean;
}

export interface Registry {
  schemaVersion: 1;
  models: ModelRecord[];
}

export interface GalleryQuery {
  q: string;
  category: CategoryId | null;
  format: string | null;
  license: string | null;
  sort: SortKey;
  page: number;
}

export const UNKNOWN_LICENSE = '__unknown__';
