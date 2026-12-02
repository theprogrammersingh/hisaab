// Service worker: caches the app shell so Hisaab opens with no network, and installs updates when asked.
// Concept: a PWA. Each version's files live in their own cache; a new version waits until the user says "Update".

const CACHE = 'hisaab-__BUILD_ID__';
// The build fills this list with the app-shell files (see the plugin in vite.config.ts).
self.__PRECACHE = [];

// Download the new version's files. We don't take over yet: the open page still needs the old files,
// so the new version waits until the user taps Update (or every Hisaab tab is closed).
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(self.__PRECACHE)));
});

// The page sends this when the user taps Update.
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') self.skipWaiting();
});

// This version is now in charge: drop the old versions' caches (not the offline model's).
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
  // The version file is how pages without a service worker spot updates: always ask the network.
  if (url.pathname.endsWith('/version.json')) return;

  // Pages: this version's own copy, so the HTML always matches the cached scripts. New pages arrive
  // with the next version of this worker, never piecemeal.
  if (request.mode === 'navigate') {
    event.respondWith(
      caches.open(CACHE).then(async (cache) => (await cache.match(request, { ignoreSearch: true })) || fetch(request)),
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
