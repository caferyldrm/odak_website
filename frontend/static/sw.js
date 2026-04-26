/**
 * Odak - Service Worker
 * PWA offline desteği ve cache yönetimi
 */

const CACHE_NAME = 'odak-v2';
const STATIC_ASSETS = [
    '/',
    '/dashboard',
    '/static/css/style.css',
    '/static/js/api.js',
    '/static/js/app.js',
    '/static/js/auth.js',
    '/static/js/dashboard.js',
    '/static/manifest.json',
];

// ─── Kurulum ───
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            return cache.addAll(STATIC_ASSETS).catch(() => {
                console.log('Bazı dosyalar cache\'lenemedi');
            });
        })
    );
    self.skipWaiting();
});

// ─── Güncelleme ───
self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((names) =>
            Promise.all(names.filter(n => n !== CACHE_NAME).map(n => caches.delete(n)))
        )
    );
    self.clients.claim();
});

// ─── Fetch ───
self.addEventListener('fetch', (event) => {
    if (event.request.url.includes('/api/')) {
        event.respondWith(
            fetch(event.request).catch(() =>
                new Response(JSON.stringify({ error: 'Çevrimdışısınız.' }),
                    { headers: { 'Content-Type': 'application/json' } })
            )
        );
        return;
    }

    event.respondWith(
        caches.match(event.request).then((cached) =>
            cached || fetch(event.request).then((response) => {
                if (response.status === 200) {
                    const clone = response.clone();
                    caches.open(CACHE_NAME).then(c => c.put(event.request, clone));
                }
                return response;
            })
        )
    );
});
