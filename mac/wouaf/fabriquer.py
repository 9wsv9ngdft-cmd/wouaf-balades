#!/usr/bin/env python3
"""Fabrique la copie de Wouaf Balades servie par le Mac : python3 fabriquer.py <dossier du dépôt> <dossier de sortie>

C'est la même appli (index.html), avec quelques remplacements : bibliothèques et polices gardées sur place, partie serveur sur le Mac (/api, maison.mjs) au lieu de Cloudflare,
balades envoyées au Mac d'où vient la page, appli gardée dans le téléphone (appli-sw.js). Un texte introuvable arrête tout, et le dit.
Internet sert ici une seule fois, pour télécharger les bibliothèques (gardées ensuite dans <sortie>.biblio).
"""
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.request

CDN = "https://cdnjs.cloudflare.com/ajax/libs/"
BIBLIO = {
    "leaflet.min.js": CDN + "leaflet/1.9.4/leaflet.min.js",
    "leaflet.min.css": CDN + "leaflet/1.9.4/leaflet.min.css",
    "three.min.js": CDN + "three.js/r128/three.min.js",
}
IMAGES = ["icon-180.png", "icon-192.png", "icon-512.png", "roxy.jpg", "enquetes-lieux.json"]
AVANT = """<script>
  // copie servie par le Mac : les balades vont au Mac d'où vient la page
  try{
    const m = JSON.parse(localStorage.getItem("wouaf-mac") || "null");
    if (!m || m.host !== location.host) localStorage.setItem("wouaf-mac", JSON.stringify({ host: location.host, tel: m && m.tel || Array.from(crypto.getRandomValues(new Uint8Array(16)), x => x.toString(16).padStart(2, "0")).join("") }));
  }catch(e){}
  try{ localStorage.setItem("wouaf-acc-skip", "1"); }catch(e){}   // essai : pas encore de comptes, seulement le superviseur (prénom Éric)
  window.__OPT = Object.assign({ fine: false }, window.__OPT);   // essai : pas d'amendes
</script>
"""
APRES = """<script>
(() => {
  const dire = t => { const e = document.createElement("div"); e.setAttribute("role", "status"); e.textContent = t;
    e.style.cssText = "position:fixed;left:16px;right:16px;top:calc(env(safe-area-inset-top) + 12px);z-index:99999;padding:14px 16px;border-radius:14px;background:#2f5d3a;color:#fff;font:600 16px/1.35 -apple-system,system-ui,sans-serif;text-align:center;box-shadow:0 8px 24px #0006";
    e.onclick = () => e.remove(); document.body.append(e); setTimeout(() => e.remove(), 7000); };
  let vu = null;
  window.__macOk = m => { const n = (m && m.n || 0); if (vu !== null || n){ if (n !== +(localStorage.getItem("wouaf-mac-dit") || 0)){ localStorage.setItem("wouaf-mac-dit", n); dire("🏠 " + n + (n > 1 ? " balades" : " balade") + " sur le Mac ✓"); } } vu = n; };
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  if (!("serviceWorker" in navigator)){ dire("Ce téléphone ne peut pas garder l'appli : elle ne marchera pas dehors."); return; }
  navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).then(() => navigator.serviceWorker.ready).then(() => {
    if (localStorage.getItem("wouaf-gardee")) return;
    localStorage.setItem("wouaf-gardee", "1"); dire("📱 L'appli est gardée dans ce téléphone : elle marche sans le Mac.");
  }).catch(() => { if (!navigator.serviceWorker.controller) dire("L'appli n'a pas pu être gardée dans ce téléphone."); });
})();
</script>
"""


def telecharger(url, nav="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": nav}), timeout=60) as r:
        return r.read()


def biblio(d, polices):
    """Bibliothèques et polices, téléchargées une seule fois."""
    os.makedirs(d, exist_ok=True)

    def une(nom, url):
        p = os.path.join(d, nom)
        if not os.path.exists(p):
            b = telecharger(url)
            with open(p + ".tmp", "wb") as f:
                f.write(b)
            os.replace(p + ".tmp", p)
        return p
    for nom, url in BIBLIO.items():
        une(nom, url)
    with open(une("polices-google.css", polices), encoding="utf-8") as f:
        css = f.read()
    # seulement les lettres d'ici (latin, latin-ext)
    blocs = [b for n, b in re.findall(r"/\* (.+?) \*/\s*(@font-face \{.+?\})", css, re.S) if n in ("latin", "latin-ext")]
    if not blocs:
        raise SystemExit("polices : réponse inattendue")

    def locale(m):
        nom = "police-" + hashlib.sha1(m.group(1).encode()).hexdigest()[:10] + ".woff2"
        une(nom, m.group(1))
        return "url(%s)" % nom
    with open(os.path.join(d, "polices.css"), "w", encoding="utf-8") as f:
        f.write(re.sub(r"url\((https://[^)]+)\)", locale, "\n".join(blocs)))


def changer(t, avant, apres, n=1):
    if t.count(avant) != n:
        raise SystemExit("Introuvable (ou en trop) dans index.html : " + avant[:90])
    return t.replace(avant, apres)


def main(depot, sortie):
    ici = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(depot, "index.html"), encoding="utf-8") as f:
        t = f.read()
    lien = re.search(r'<link href="(https://fonts\.googleapis\.com/[^"]+)" rel="stylesheet">', t)
    if not lien:
        raise SystemExit("Introuvable dans index.html : le lien des polices")
    lib = sortie + ".biblio"
    biblio(lib, lien.group(1).replace("&amp;", "&"))
    t = changer(t, lien.group(0), '<link href="polices.css" rel="stylesheet">')
    t = changer(t, '<link rel="preconnect" href="https://fonts.googleapis.com">\n', "")
    for nom, url in BIBLIO.items():
        t = changer(t, url, nom)
    t = re.sub(r'const PUSH_API = "https://[^"]+"', "const PUSH_API = location.origin + \"/api\"", t)
    if 'const PUSH_API = location.origin' not in t:
        raise SystemExit("Introuvable dans index.html : PUSH_API")
    # dehors, le Mac ne répond pas : ne jamais attendre plus de 5 s
    t = changer(t, 'headers: body ? { "Content-Type":"text/plain" } : {} });', 'headers: body ? { "Content-Type":"text/plain" } : {}, signal: AbortSignal.timeout(5000) });')
    t = changer(t, "macBusy = macSend(m).then(() => true,", "macBusy = macSend(m).then(() => { try{ window.__macOk(macCfg()); }catch(e){} return true; },")
    t = changer(t, 'content="Wouaf Balades"', 'content="Wouaf Mac"')
    t = changer(t, "</head>", AVANT + "</head>")
    i = t.rindex("</body>")
    t = t[:i] + APRES + t[i:]
    neuf = sortie + ".neuf"
    shutil.rmtree(neuf, ignore_errors=True)
    os.makedirs(neuf)
    with open(os.path.join(neuf, "index.html"), "w", encoding="utf-8") as f:
        f.write(t)
    for x in IMAGES:
        shutil.copy(os.path.join(depot, x), neuf)
    for x in os.listdir(lib):
        if x != "polices-google.css" and not x.endswith(".tmp"):
            shutil.copy(os.path.join(lib, x), neuf)
    with open(os.path.join(depot, "manifest.webmanifest"), encoding="utf-8") as f:
        m = json.load(f)
    m["name"] = m["short_name"] = "Wouaf Mac"
    with open(os.path.join(neuf, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False)
    noms = sorted(os.listdir(neuf))
    h = hashlib.sha256()
    with open(os.path.join(ici, "appli-sw.js"), encoding="utf-8") as f:
        sw = f.read()
    h.update(sw.encode())
    for x in noms:
        with open(os.path.join(neuf, x), "rb") as f:
            h.update(x.encode() + f.read())
    sw = changer(changer(sw, "@VERSION@", h.hexdigest()[:12]), "@FICHIERS@", json.dumps(["./"] + [x for x in noms if x != "index.html"]))
    with open(os.path.join(neuf, "sw.js"), "w", encoding="utf-8") as f:
        f.write(sw)
    shutil.rmtree(sortie, ignore_errors=True)
    os.rename(neuf, sortie)
    print("Appli fabriquée :", len(noms) + 1, "fichiers dans", sortie)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
