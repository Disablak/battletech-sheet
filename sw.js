// Cache-first; refresh the cache in the background so the next launch gets updates.
const C = 'mech-tracker';
self.addEventListener('install', e => e.waitUntil(
  caches.open(C).then(c => c.addAll(['./', 'index.html', 'mechs.json', 'manifest.json', 'icon.svg']))));
self.addEventListener('fetch', e => e.respondWith(caches.open(C).then(async c => {
  const hit = await c.match(e.request, { ignoreSearch: true });
  const net = fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; });
  return hit || net;
})));
