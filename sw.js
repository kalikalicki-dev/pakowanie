// Powłoka PWA offline (tylko pliki z tego samego hosta); baza z GitHuba idzie zawsze przez sieć, kopia w localStorage.
const C = "pakowanie-v4";
const F = ["./", "./index.html", "./manifest.webmanifest", "./icon-180.png", "./icon-512.png"];
self.addEventListener("install", e => e.waitUntil(caches.open(C).then(c => c.addAll(F)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== C).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request).then(res => { caches.open(C).then(c => c.put(e.request, res.clone())); return res; })
    .catch(() => caches.match(e.request).then(r => r || caches.match("./index.html"))));
});
