// Terroir Atlas service worker: precache the app shell (fetched with cache: 'reload' so an update never stores stale files); cache viewed regions (tiles, region JSON) on first use.
const VERSION = 'ta-v8-3';
const SHELL = ['./', 'index.html', 'app/app.css', 'app/main.js', 'app/globe.js', 'app/terrain.js', 'app/panel.js', 'app/search.js',
  'app/util.js', 'app/entry.js', 'app/explore.js', 'app/favs.js', 'app/theme.js', 'app/guide.js', 'vendor/three/three.module.min.js', 'vendor/three/OrbitControls.js', 'manifest.webmanifest',
  'icons/icon-192.png', 'data/web/countries.json', 'data/web/countries.geojson', 'data/web/regions.json',
  'data/web/globe/bmng-july-2048.jpg'];
self.addEventListener('install', e => e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k))))
  .then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  // pages and JSON data (region lists, facets, region files) change with each data release: network first, cache offline
  const isDoc = e.request.mode === 'navigate' || url.pathname.endsWith('.json');
  if (isDoc) { // network first for the page, fall back to cache offline
    e.respondWith(fetch(e.request).then(r => { if (r.ok) { const copy = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); } return r; })
      .catch(() => caches.match(e.request).then(hit => hit || (e.request.mode === 'navigate' ? caches.match('index.html') : Response.error()))));
    return;
  }
  // cache first for everything else; viewed tiles and region files are stored on first fetch
  e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(r => {
    if (r.ok) { const copy = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); }
    return r;
  })));
});
