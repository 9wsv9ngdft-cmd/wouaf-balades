// Essai « l'iPhone parle au Mac » : garde seulement cette page, pour qu'elle s'ouvre sans Internet. Ne concerne pas la vraie appli.
const C = "essai-mac-1";
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.add(new Request("./", { cache: "reload" })))); });
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => {
  if (e.request.mode !== "navigate") return;
  e.respondWith((async () => {
    const c = await caches.open(C), a = new AbortController(), t = setTimeout(() => a.abort(), 4000);
    try{ const r = await fetch(e.request.url, { signal: a.signal, cache: "no-store" }); if (r.ok){ await c.put("./", r.clone()); return r; } throw 0; }
    catch(_){ return (await c.match("./")) || Response.error(); }
    finally{ clearTimeout(t); }
  })());
});
