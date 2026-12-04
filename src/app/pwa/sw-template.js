// Service worker template. The two placeholder identifiers below are substituted at build time.
// Scope is the project base path; nothing outside it is touched.
const BUILD_ID = __BUILD_ID__;
const PRECACHE = __PRECACHE__;
const CACHE = 'p3bg-' + BUILD_ID;
const CACHE_PREFIX = 'p3bg-';
const base = new URL('./', self.location).href;

self.addEventListener('install', (event) => {
  // Atomic candidate: if any critical file fails, install fails and the previous release stays.
  event.waitUntil(
    caches.open(CACHE).then((cache) =>
      Promise.all(
        PRECACHE.map(async (path) => {
          const res = await fetch(new Request(new URL(path, base), { cache: 'reload' }));
          if (!res.ok) throw new Error('precache failed: ' + path + ' ' + res.status);
          await cache.put(new URL(path, base), res);
        }),
      ),
    ),
  );
  // No skipWaiting here: a waiting worker activates only on the user's Update action.
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') self.skipWaiting();
  if (event.data && event.data.type === 'GET_VERSION') {
    event.source && event.source.postMessage({ type: 'VERSION', buildId: BUILD_ID });
  }
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX) && k !== CACHE).map((k) => caches.delete(k))),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin || !url.href.startsWith(base)) return;
  // Models are never cached automatically: network only.
  if (url.pathname.includes('/models/')) return;
  const isData = url.pathname.endsWith('/catalog/registry.json') || url.pathname.endsWith('/release.json');
  if (req.mode === 'navigate' || isData) {
    // Network first so a new release/catalog is picked up; cached copy when offline.
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(req.mode === 'navigate' ? new URL('index.html', base) : req, copy));
          }
          return res;
        })
        .catch(() =>
          caches.match(req.mode === 'navigate' ? new URL('index.html', base) : req, { ignoreVary: true }).then(
            (hit) => hit || new Response('Offline', { status: 503, statusText: 'Offline' }),
          ),
        ),
    );
    return;
  }
  // Vary is ignored: static hosts and dev servers differ in Vary headers, URLs are content-hashed anyway.
  event.respondWith(
    caches.match(req, { ignoreVary: true }).then(
      (hit) =>
        hit ||
        fetch(req).then((res) => {
          // Content-hashed build assets that were not precached (lazy chunks) are stored on first use.
          if (res.ok && url.pathname.startsWith(new URL('assets/', base).pathname)) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(req, copy));
          }
          return res;
        }),
    ),
  );
});
