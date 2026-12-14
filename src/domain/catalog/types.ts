export const CATEGORY_IDS = ['props', 'furniture', 'vehicles', 'architecture', 'characters', 'scenes'] as const;
export type CategoryId = (typeof CATEGORY_IDS)[number];

/**
 * Quality status, the single source of truth for how far a record has been reviewed.
 *  sample     demo data only, never a real asset
 *  draft      real asset, not yet reviewed
 *  qa-pending submitted for review (asset present)
 *  verified   asset verified AND license reviewed (the only status that may offer a download)
 */
export const STATUS_IDS = ['sample', 'draft', 'qa-pending', 'verified'] as const;
export type StatusId = (typeof STATUS_IDS)[number];

/** Curated collections a record may belong to (many-to-many). Labels live in i18n (`collection.<id>`). */
export const COLLECTION_IDS = ['singapore', 'malaysia', 'kopitiam', 'festival'] as const;
export type CollectionId = (typeof COLLECTION_IDS)[number];

/** Range buckets for the size / polygon filters. Unknown (null) values never match a bucket. */
export const TRIANGLE_BUCKETS = [
  { id: 'lt5k', max: 5_000 },
  { id: '5k-20k', max: 20_000 },
  { id: 'gt20k', max: Infinity },
] as const;
export const SIZE_BUCKETS = [
  { id: 'lt1m', max: 1024 * 1024 },
  { id: '1m-10m', max: 10 * 1024 * 1024 },
  { id: 'gt10m', max: Infinity },
] as const;
export type TriangleBucketId = (typeof TRIANGLE_BUCKETS)[number]['id'];
export type SizeBucketId = (typeof SIZE_BUCKETS)[number]['id'];

export type YesNo = 'yes' | 'no';
export const YES_NO: readonly YesNo[] = ['yes', 'no'];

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
  /** Optional flat (equirectangular) map of the surface, relative to the app base. Absent or null = none. */
  flatMap?: string | null;
  /** The previewable GLB, or null when the model has no verified artifact. */
  asset: ModelAsset | null;
  /** Optional smaller, independently verified preview for touch or narrow displays. */
  mobileAsset?: ModelAsset;
  /** Review status. `sample` entries are demo data only and must never look like real assets. */
  status: StatusId;
  /** Collections this record belongs to; empty when none. */
  collections: CollectionId[];
  /** Derived from the GLB (has animation clips); null when there is no asset to inspect. */
  animated: boolean | null;
  /** Derived from the GLB (has a skin / armature); null when there is no asset to inspect. */
  rigged: boolean | null;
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
  status: StatusId | null;
  collection: CollectionId | null;
  tris: TriangleBucketId | null;
  size: SizeBucketId | null;
  animated: YesNo | null;
  rigged: YesNo | null;
  sort: SortKey;
}

export const isSample = (m: Pick<ModelRecord, 'status'>) => m.status === 'sample';

export const UNKNOWN_LICENSE = '__unknown__';
