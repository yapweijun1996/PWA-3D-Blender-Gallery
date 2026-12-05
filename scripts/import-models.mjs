// Imports MODEL FILES ONLY (no demos, games or scenes) from the sibling Blender-3D-Gallery repo.
//   node scripts/import-models.mjs [sourceRepo]
// Copies each GLB to public/models/<slug>.glb and appends a `draft` record (license null, so it can
// never be downloaded) to public/catalog/registry.json. Idempotent: existing slugs are skipped.
// Afterwards run: node scripts/annotate-registry.mjs && npm run thumbnails
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const SRC = process.argv[2] ?? '../Blender-3D-Gallery';
const REGISTRY = 'public/catalog/registry.json';
const MAX_GLB_BYTES = 25 * 1024 * 1024;

// collection id in the source catalog -> PWA category (string) or { byCategory, collections } to map the
// source asset category and join PWA collections. Anything not listed is not imported.
const COLLECTIONS = {
  billiards: 'props',
  'sports-balls': 'props',
  'singapore-open-world': {
    byCategory: { 'Buildings & Architecture': 'architecture', Vehicles: 'vehicles', Transport: 'props', 'Streets & Infrastructure': 'props', Nature: 'props' },
    collections: ['singapore'],
  },
};
// Local-life and transport batch: many one-asset source collections matched by id prefix.
const LOCAL_BY_CATEGORY = { 'Homes & Housing': 'architecture', Vehicles: 'vehicles', Characters: 'characters' }; // anything else -> props
const LOCAL_RULES = [
  [/^(hawker|kopitiam|satay|cendol|mall-bakery)/, ['kopitiam', 'singapore']],
  [/^mamak/, ['kopitiam', 'malaysia']],
  [/^malaysia-ktm/, ['malaysia']],
  [/^(hdb|mrt|lrt|bus)/, ['singapore']],
];
const localRule = (id) => LOCAL_RULES.find(([re]) => re.test(id));
// Festivals and nature batch: matched by source asset category (plus a few festival items filed elsewhere).
const FESTIVAL_EXTRA = new Set(['seasonal-christmas-decor', 'seasonal-cny-decor', 'deepavali-rangoli-pattern-sieve', 'traditional-congkak-board-display', 'chinese-lantern', 'pasar-malam-apam-balik-pan-station']);
const festivalRule = (col) => {
  const cat = col.assets[0]?.category;
  if (cat === 'Nature') return { byCategory: {}, collections: [] };
  if (cat === 'Festivals & Local Life' || FESTIVAL_EXTRA.has(col.id)) return { byCategory: {}, collections: ['festival'] };
  return undefined;
};
// Mall batch (owner: malls are fine, GJH is not). Matched by id prefix; GJH collections and any asset that mentions GJH are never imported.
const MALL_RE = /^(mall|tv-|atrium|escalator|elevator|led-strip|restaurant|shelf|fashion|lounge|pharmacy|watch|speaker|electronic|battery|cordless|skylight|new-moon|arched|round-event|condiment|instant|medicine|mosquito|vehicle|cashier|glass-storefront)/;
// Items that are the same as the removed GJH interior models.
const GJH_DUPES = new Set(['ice-cream-cart-potong', 'stacked-can-pyramid', 'peanut-butter-jar-stand', 'conveyor-belt', 'packing-station', 'headphone-display-stand', 'tv-wall-mounted', 'grand-piano', 'hawker-stall-exhaust-hood']);
const isGjh = (col) => /gjh/i.test(col.id) || GJH_DUPES.has(col.id) || col.assets.some((a) => /gjh/i.test(JSON.stringify(a)));
const mallRule = (col) => (MALL_RE.test(col.id) ? { byCategory: { Characters: 'characters' }, collections: [] } : undefined);
// Public / workplace batch, keyed on the source asset category.
const WORKPLACE_CATS = new Set(['Healthcare', 'Public Facilities', 'Office & Workplace', 'Industrial & Warehouse', 'Education', 'Hospitality']);
const workplaceRule = (col) => (WORKPLACE_CATS.has(col.assets[0]?.category) ? { byCategory: {}, collections: [] } : undefined);
// Streets / housing / heritage / transport batch, keyed on the source asset category; country collections by id prefix.
const STREET_CATS = new Set(['Streets & Infrastructure', 'Homes & Housing', 'Heritage & Culture', 'Transport']);
const streetRule = (col) => {
  if (!STREET_CATS.has(col.assets[0]?.category)) return undefined;
  const collections = /^(malaysia|kampung|village|traditional-malay|malay-)/.test(col.id) ? ['malaysia'] : /^(singapore|straits|shophouse|peranakan|colonial)/.test(col.id) ? ['singapore'] : [];
  return { byCategory: LOCAL_BY_CATEGORY, collections };
};
// Remaining everyday items (retail, food, buildings, characters, parks, vehicles...). Space, fish, chibi/Tripo, studies and product-packaging collections stay out.
const REST_CATS = new Set(['Retail', 'Food & Beverage', 'Characters', 'Buildings & Architecture', 'Shopping Mall', 'Parks & Recreation', 'Mall Fixtures', 'Vehicles', 'Equipment', 'Sports', 'Balls']);
const REST_SKIP = /solar|nasa|fish|koi|chibi|tripo|crucible|commerce|original-product|proton/;
const restRule = (col) => (REST_CATS.has(col.assets[0]?.category) && !REST_SKIP.test(col.id)
  ? { byCategory: { 'Buildings & Architecture': 'architecture', Vehicles: 'vehicles', Characters: 'characters' }, collections: [] } : undefined);
// Small leftovers (retail hub, crucible studies, product packaging); crucible furniture maps to furniture.
const LEFTOVER = /^(commerce-hub|crucible-studies|original-product-packaging)$/;
const leftoverRule = (col) => (LEFTOVER.test(col.id) ? { byCategory: { Furniture: 'furniture', Characters: 'characters' }, collections: [] } : undefined);
// Planet models. Not all are the owner's originals: the NASA collection is NASA-sourced, so its author is recorded as such
// and it must not be released under the owner's licence without review.
const SPACE = {
  // 'solar-system' is paused: Earth/Mars/Moon/Pluto textures are NASA/JPL/USGS maps (not the owner's). Re-add once the owner's own textures exist.
  // 'nasa-candidates' is NOT imported: NASA-sourced, not the owner's work (owner decision: only own models).
  // 'solar-system': { author: 'Yap Wei Jun project (source-based maps and procedural interpretations)', description: 'Solar-system body built from source-based maps and a procedural interpretation, with documented scientific limits.' },
};
const spaceRule = (col) => (SPACE[col.id] ? { byCategory: {}, collections: [], author: SPACE[col.id].author, description: SPACE[col.id].description } : undefined);
// Fish: 58 original studies, plus two third-party models whose credit must be kept (Microsoft CC0, BlueMesh CC BY 4.0).
const fishAuthor = (a) => (/Microsoft/.test(a.license ?? '') ? 'Microsoft (CC0 1.0); swim rig and presentation changes added'
  : /BlueMesh/.test(a.license ?? '') ? 'BlueMesh (CC BY 4.0); scale, orientation and web texture encoding changed' : undefined);
const fishRule = (col) => (/^(singapore-fish|koi-fish)$/.test(col.id) ? { byCategory: {}, collections: [], authorOf: fishAuthor } : undefined);
const ruleOf = (col) => (isGjh(col) ? undefined : (COLLECTIONS[col.id] ?? (localRule(col.id) ? { byCategory: LOCAL_BY_CATEGORY, collections: localRule(col.id)[1] } : (festivalRule(col) ?? mallRule(col) ?? workplaceRule(col) ?? streetRule(col) ?? restRule(col) ?? leftoverRule(col) ?? spaceRule(col) ?? fishRule(col)))));
const categoryOf = (col, a) => {
  const rule = ruleOf(col);
  return typeof rule === 'string' ? rule : (rule.byCategory[a.category] ?? 'props');
};
// Some source names carry a stray leading "u" ("ubins" for sg-bins). Drop it when the id confirms it, then capitalise.
const cleanTitle = (a) => {
  const words = a.id.replace(/^sg-/, '').replace(/-/g, ' ');
  const name = a.name === `u${words}` ? words : a.name;
  return (name.charAt(0).toUpperCase() + name.slice(1)).replace(/\b(mrt|sbs)\b/gi, (w) => w.toUpperCase());
};
// The complete billiards scene is a scene, not an individual model.
const SKIP_IDS = new Set(['billiards-scene', 'complete-scene']);

function triangles(buf) {
  const jsonLen = buf.readUInt32LE(12);
  const j = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
  let n = 0;
  for (const mesh of j.meshes ?? []) {
    for (const p of mesh.primitives ?? []) {
      if ((p.mode ?? 4) !== 4) continue;
      const acc = j.accessors[p.indices ?? p.attributes.POSITION];
      n += p.indices !== undefined ? acc.count / 3 : acc.count / 3;
    }
  }
  return Math.round(n);
}

const registry = JSON.parse(readFileSync(REGISTRY, 'utf8'));
const have = new Set(registry.models.map((m) => m.asset?.path));
let next = Math.max(...registry.models.map((m) => Number(/^MDL-(\d+)$/.exec(m.id)?.[1] ?? 0))) + 1;
const catalog = JSON.parse(readFileSync(join(SRC, 'models/catalog.json'), 'utf8')).collections;
let added = 0;

for (const col of catalog.filter((c) => ruleOf(c))) {
  for (const a of col.assets) {
    if (SKIP_IDS.has(a.id) || /scene/i.test(a.id)) continue;
    if (fishAuthor(a)) continue; // third-party fish (Microsoft, BlueMesh): only the owner's own models are imported
    const slug = a.id.toLowerCase().replace(/[^a-z0-9]+/g, '-');
    const path = `models/${slug}.glb`;
    const file = join(SRC, a.file);
    if (have.has(path) || !existsSync(file)) {
      if (!existsSync(file)) console.warn(`skip ${a.id}: missing ${a.file}`);
      continue;
    }
    const buf = readFileSync(file);
    if (buf.length > MAX_GLB_BYTES) {
      console.warn(`skip ${a.id}: ${buf.length} bytes over limit`);
      continue;
    }
    copyFileSync(file, join('public', path));
    registry.models.push({
      id: `MDL-${String(next++).padStart(4, '0')}`,
      title: cleanTitle(a),
      description: a.description ?? ruleOf(col).description ?? null,
      category: categoryOf(col, a),
      format: 'GLB',
      tags: [...new Set([col.id, ...(a.tags ?? [])].map((t) => String(t).toLowerCase()))].slice(0, 8),
      publishedAt: a.created ?? '2026-12-04',
      bytes: buf.length,
      license: null,
      author: a.author ?? ruleOf(col).authorOf?.(a) ?? ruleOf(col).author ?? 'Yap Wei Jun project',
      source: `Blender-3D-Gallery/${a.file}`,
      version: null,
      triangles: triangles(buf),
      thumbnail: null,
      asset: { path, bytes: buf.length, sha256: createHash('sha256').update(buf).digest('hex') },
      status: 'draft',
      collections: typeof ruleOf(col) === 'string' ? [] : ruleOf(col).collections,
      animated: null,
      rigged: null,
    });
    added++;
  }
}
writeFileSync(REGISTRY, JSON.stringify(registry, null, 2) + '\n');
console.log(`added ${added} models (draft, license unreviewed)`);
