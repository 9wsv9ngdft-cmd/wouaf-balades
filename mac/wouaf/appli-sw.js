// Wouaf servie par le Mac : toute l'appli est gardée dans le téléphone, elle s'ouvre sans le Mac et sans Internet.
// VERSION et FICHIERS sont remplis par fabriquer.py. Rien d'autre n'est gardé (ni météo, ni fond de carte).
const VERSION = "@VERSION@", FICHIERS = @FICHIERS@, C = "wouaf-" + VERSION;
self.addEventListener("install", e => e.waitUntil(caches.open(C).then(c => c.addAll(FICHIERS.map(f => new Request(f, { cache: "reload" })))).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(l => Promise.all(l.filter(k => k.startsWith("wouaf-") && k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.startsWith("/api/")) return;
  const page = e.request.mode === "navigate";
  if (!page && u.searchParams.has("v")){   // l'appli cherche une nouvelle version : si le Mac répond en entier, elle est gardée pour la prochaine ouverture
    e.respondWith((async () => {
      const r = await fetch(e.request);
      if (!r.ok) return r;
      const t = await r.text(), h = { "Content-Type": "text/html; charset=utf-8" };
      if (t.includes("APP_VERSION") && t.trimEnd().endsWith("</html>")) await (await caches.open(C)).put("./", new Response(t, { headers: h }));
      return new Response(t, { headers: h });
    })());
    return;
  }
  // d'abord le téléphone : l'ouverture n'attend jamais le Mac
  e.respondWith((async () => (await (await caches.open(C)).match(page ? "./" : u.origin + u.pathname)) || fetch(e.request))());
});
