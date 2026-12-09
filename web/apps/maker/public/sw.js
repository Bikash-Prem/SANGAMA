/* SANGAMA maker service worker.
   - App shell: cache-first, so the app opens with no signal.
   - GET /v1/*: network-first with a 4 s timeout, falling back to the last good copy.
   - Check-ins made offline are queued by the page (IndexedDB) and replayed on 'sync'
     (Background Sync) or when the page sees 'online'. Each carries its Idempotency-Key,
     so a replay can never count the same work twice. */
const SHELL = "sangama-shell-v2";
const DATA = "sangama-data-v2";

// Precache the shell AND the hashed bundles it references, read from the built index.html,
// so the very first offline open works even if the browser served assets from memory cache.
self.addEventListener("install", (e) => {
  e.waitUntil(
    (async () => {
      const c = await caches.open(SHELL);
      const html = await (await fetch("/index.html", { cache: "no-store" })).text();
      const assets = [...html.matchAll(new RegExp('(?:src|href)="(/assets/[^"]+)"', "g"))].map((m) => m[1]);
      await c.addAll(["/", "/index.html", "/manifest.webmanifest", "/icon.svg", ...assets]);
    })(),
  );
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => ![SHELL, DATA].includes(k)).map((k) => caches.delete(k)))));
  self.clients.claim();
});

function timeout(ms, p) {
  return Promise.race([p, new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), ms))]);
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/v1/stream")) return;
  if (url.pathname.startsWith("/v1/")) {
    e.respondWith(
      timeout(4000, fetch(req))
        .then((res) => {
          if (res.ok) caches.open(DATA).then((c) => c.put(req, res.clone()));
          return res;
        })
        .catch(() =>
          caches.match(req, { ignoreVary: true }).then(
            (hit) =>
              hit ||
              new Response(JSON.stringify({ offline: true }), {
                status: 503,
                headers: { "Content-Type": "application/json" },
              }),
          ),
        ),
    );
    return;
  }
  e.respondWith(
    caches.match(req, { ignoreVary: true }).then(
      (hit) =>
        hit ||
        fetch(req)
          .then((res) => {
            if (res.ok && (url.pathname.startsWith("/assets/") || url.pathname === "/"))
              caches.open(SHELL).then((c) => c.put(req, res.clone()));
            return res;
          })
          .catch(() => (req.mode === "navigate" ? caches.match("/index.html") : Response.error())),
    ),
  );
});

self.addEventListener("sync", (e) => {
  if (e.tag === "sangama-outbox") {
    e.waitUntil(self.clients.matchAll().then((cs) => cs.forEach((c) => c.postMessage({ type: "flush-outbox" }))));
  }
});
