const V = "kramponomi-785e34083125-6ee46a00", BASE = "/spor-sitesi";
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(V).then(c => c.addAll([BASE + "/tr/", BASE + "/assets/style.css?v=6ee46a00", BASE + "/assets/search.js?v=6ee46a00", BASE + "/api/v1/meta.json"]))); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  const fresh = e.request.mode === "navigate" || u.pathname.includes("/api/") || u.pathname.endsWith("index.json");
  if (fresh) {
    // ağ öncelikli, ama ağ yavaşsa 2,5 sn sonra önbellekteki kopyayı göster (sekme takılmasın)
    const net = fetch(e.request).then(r => { const c = r.clone(); caches.open(V).then(x => x.put(e.request, c)); return r; });
    const slow = new Promise(res => setTimeout(res, 2500)).then(() => caches.match(e.request)).then(r => r || net);
    e.respondWith(Promise.race([net, slow]).catch(() => caches.match(e.request).then(r => r || caches.match(BASE + "/tr/"))));
  } else {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(n => { const c = n.clone(); caches.open(V).then(x => x.put(e.request, c)); return n; })));
  }
});
