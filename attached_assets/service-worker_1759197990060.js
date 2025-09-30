const CACHE_NAME = 'smartsheet-cache-v1';
const ASSETS = [
  './','./index.html','./style.css','./app.js',
  './enhancements.js','./manifest.webmanifest',
  './icon-192.png','./icon-512.png',
  './libs/chart.min.js',              // + диаграммы оффлайн
  './libs/jspdf.umd.min.js',          // + PDF оффлайн
  './libs/jspdf.plugin.autotable.min.js',
  './production_data.csv',            // + исходные данные оффлайн (если лежит рядом)
  './app_config.json'
];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(ASSETS)));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.map(k => k!==CACHE_NAME && caches.delete(k)))));
});
self.addEventListener('fetch', (e) => {
  e.respondWith(
    caches.match(e.request).then(res => res || fetch(e.request).catch(()=>caches.match('./index.html')))
  );
});
