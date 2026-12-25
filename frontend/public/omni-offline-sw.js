/* Shared offline mode (add-on offline): one registration per field app, scoped to its pages (/caisse,
   /fleet/my, /collecte). Pages are served from the network when possible and from the device's copy
   otherwise; built assets are kept once loaded. No API data is cached here: the data the app needs is kept by
   the page itself (lib/offline.ts) and operations done offline wait in its outbox. */
const SCOPE = new URL(self.registration.scope).pathname.replace(/\/$/, "") || "/";
const CACHE = `omni-offline-v2:${SCOPE}`;

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) =>
  e.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys.filter((k) => k.startsWith("omni-offline-") && k.endsWith(`:${SCOPE}`) && k !== CACHE).map((k) => caches.delete(k)),
        ),
      )
      .then(() => self.clients.claim()),
  ),
);

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/_next/static/") || url.pathname.startsWith("/app-icons/")) {
    event.respondWith(
      caches.open(CACHE).then(async (c) => {
        const hit = await c.match(req);
        if (hit) return hit;
        const res = await fetch(req);
        if (res.ok) c.put(req, res.clone());
        return res;
      }),
    );
    return;
  }
  if (url.pathname.startsWith(SCOPE) && req.mode === "navigate") {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok && !res.redirected) {
            const copy = res.clone(); // before the page starts reading the body
            caches.open(CACHE).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(async () => {
          const c = await caches.open(CACHE);
          return (await c.match(req, { ignoreSearch: true })) ?? (await c.match(SCOPE)) ?? Response.error();
        }),
    );
  }
});
