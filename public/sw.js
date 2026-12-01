// Service worker: caches the app shell so Hisaab opens with no network after the first visit.
// Concept: a PWA works offline because this file answers requests from a cache before the network.

const CACHE = 'hisaab-__BUILD_ID__';
// The build fills this list with the app-shell files (see the plugin in vite.config.ts).
self.__PRECACHE = [];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(self.__PRECACHE)).then(() => self.skipWaiting()),
  );
});

// A new version was installed: drop the old caches.
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('hisaab-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  const url = new URL(request.url);
  // Only our own files. Requests to the Gemini API (and to Hugging Face, which Transformers.js
  // caches by itself) are never touched, so conversations and keys are never stored here.
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;

  if (request.mode === 'navigate') {
    // Pages: answer from the cache at once, and refresh the cached copy in the background.
    event.respondWith(
      caches.open(CACHE).then(async (cache) => {
        const cached = await cache.match(request, { ignoreSearch: true });
        const fresh = fetch(request)
          .then((response) => {
            if (response.ok) cache.put(request, response.clone());
            return response;
          })
          .catch(() => cached);
        return cached || fresh;
      }),
    );
    return;
  }

  // Everything else (hashed JS and CSS, fonts, icons): cache first, then network, and keep a copy.
  event.respondWith(
    caches.match(request).then(
      (cached) =>
        cached ||
        fetch(request).then((response) => {
          if (response.ok) {
            const copy = response.clone();
            caches.open(CACHE).then((cache) => cache.put(request, copy));
          }
          return response;
        }),
    ),
  );
});
