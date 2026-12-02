"""v4.9.13 : 🔮 rue mystère du jour (une rue jamais faite qui brille, chacun la sienne, +10 en la parcourant) et 🧭 « Propose-moi » sur le vrai graphe des rues."""
import sys, os, json, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
lat0, lon0, dla, dlo = 48.8566, 2.3522, 0.0009, 0.00137
els = []
for i in range(-12, 13):
    els.append({"type": "way", "tags": {"highway": "residential"}, "geometry": [{"lat": lat0 + i * dla, "lon": lon0 + j * dlo} for j in range(-12, 13)]})
    els.append({"type": "way", "tags": {"highway": "residential"}, "geometry": [{"lat": lat0 + j * dla, "lon": lon0 + i * dlo} for j in range(-12, 13)]})
# des rues courtes (un pâté de maisons) pour que la rue mystère ne soit pas toute une avenue
for i in range(-6, 7):
    for j in range(-6, 6):
        els.append({"type": "way", "tags": {"highway": "footway"}, "geometry": [{"lat": lat0 + (i + .5) * dla, "lon": lon0 + j * dlo}, {"lat": lat0 + (i + .5) * dla, "lon": lon0 + (j + 1) * dlo}]})
OVER = json.dumps({"elements": els})
net = {"plan": 0, "other": 0}
def over(r):
    if "building" in urllib.parse.unquote(r.request.url): net["plan"] += 1
    else: net["other"] += 1
    r.fulfill(body=OVER if "building" in urllib.parse.unquote(r.request.url) else '{"elements":[]}', content_type="application/json")
def router(r):
    net["other"] += 1; r.abort()
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));localStorage.setItem('wouaf-acc-skip','1');"
INIT = ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'Léa'}));" + JEU + "}")
GEO = """(() => { const g = navigator.geolocation, pos = () => ({ coords: { latitude: 48.8566, longitude: 2.3522, accuracy: 8 }, timestamp: Date.now() });
  Object.defineProperty(g, 'watchPosition', { value: (s) => { setTimeout(() => s(pos()), 50); return 1; } });
  Object.defineProperty(g, 'clearWatch', { value: () => {} });
  Object.defineProperty(g, 'getCurrentPosition', { value: (s) => setTimeout(() => s(pos()), 50) }); })();"""
errs = []
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT + GEO, legacy=False)
    c.route("**/overpass-api.de/**", over)
    REAL = open("/tmp/leaflet-real.js").read()   # la vraie carte (tests/build-leaflet.sh), pour voir la rue sur la carte de balade
    c.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=REAL, content_type="application/javascript") if "leaflet.min.js" in r.request.url else (r.fulfill(body="", content_type="text/css") if "leaflet.min.css" in r.request.url else r.abort()))
    for h in ("**/router.project-osrm.org/**", "**/valhalla1.openstreetmap.de/**", "**/brouter.de/**", "**/photon.komoot.io/**"): c.route(h, router)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 1500)
    # une balade faite il y a 3 jours sur l'avenue centrale (est-ouest)
    P.evaluate("""() => { const W = window.__wouaf, a = []; for (let k = -6; k <= 6; k++) a.push({ lat: 48.8566, lon: 2.3522 + k * 0.00137 });
      localStorage.setItem('wouaf-traces', JSON.stringify([{ d: W.dayNum() - 3, s: W.encPoly(a, 5), w: 'Léa', t: Date.now() - 3 * 864e5 }])); }""")
    P.wait_for_timeout(6800)
    check("plan téléchargé", P.evaluate("window.__wouaf.planUse()"))
    # ---------- 🔮 rue mystère ----------
    m = P.evaluate("window.__wouaf.mystToday()")
    check("une rue mystère pour aujourd'hui", m and m.get("s") and len(m["s"]) >= 3 and not m.get("done"), m)
    if m:
        d = P.evaluate("(m) => { const W = window.__wouaf, h = W.getGame().home; return m.s.map(p => Math.round(Math.hypot((p[1] - h.lon) * 111320 * Math.cos(h.lat * Math.PI / 180), (p[0] - h.lat) * 110540))); }", m)
        check("à 250 m – 1 km de la maison", 200 <= sorted(d)[len(d) // 2] <= 1050, d)
        check("jamais faite (loin de l'avenue déjà marchée)", all(abs(p[0] - lat0) > 0.00015 for p in m["s"]), m["s"][:3])
    m2 = P.evaluate("window.__wouaf.mystToday()")
    check("la même toute la journée", json.dumps(m2) == json.dumps(m))
    leg = P.evaluate("(() => { const e = document.querySelector('#miniLeg .myst'); return e && !e.hidden ? e.textContent : ''; })()")
    check("légende « 🔮 rue mystère » sur l'accueil", "rue mystère" in leg, leg)
    check("la carte vit : la rue mystère scintille (calque animé)", P.evaluate("document.querySelector('#miniFx').width > 0"))
    for _ in range(4):
        if P.evaluate("document.querySelector('#modal') && document.querySelector('#modal').classList.contains('open')"): P.evaluate("document.querySelector('#sheetX') && document.querySelector('#sheetX').click()"); P.wait_for_timeout(500)
    P.wait_for_timeout(1500); P.screenshot(path="/tmp/myst_home.png")
    # pop-up du jour : la ligne de la rue mystère
    P.evaluate("window.__wouaf.dailyPop()"); P.wait_for_timeout(300)
    seen = []
    for _ in range(3):
        seen.append(P.inner_text("#sheet"))
        try: P.locator("#sheet button", has_text="Suivant").first.click(timeout=800)
        except Exception: pass
        P.wait_for_timeout(250)
    check("pop-up du jour : « Rue mystère du jour »", any("Rue mystère" in x for x in seen), [x[:80] for x in seen])
    P.evaluate("document.querySelector('#sheetX') && document.querySelector('#sheetX').click()"); P.wait_for_timeout(400)
    # balade : parcourir la rue mystère
    P.click("#miniMap"); P.wait_for_timeout(300); P.click("#chFree"); P.wait_for_timeout(1200)
    check("balade démarrée", P.evaluate("!!window.__wouaf.state.walk"))
    nl = P.evaluate("(() => { let n = 0; window.__wouaf.map.eachLayer(l => { if (l.options && l.options.className === 'mystline') n++; }); return n; })()")
    check("la rue mystère brille sur la carte de balade", nl == 1, nl)
    before = P.evaluate("(() => { const g = window.__wouaf.getGame(), k = Object.keys(g.bonus || {}); return k.reduce((a, x) => a + g.bonus[x], 0); })()")
    got = P.evaluate("""(() => { const W = window.__wouaf, m = W.mystLive(), h = W.getGame().home; let t = Date.now();
      W.gameFix({ lat: h.lat, lon: h.lon, a: 8, t }, h);
      for (const p of m.s){ t += 25000; W.gameFix({ lat: p[0], lon: p[1], a: 8, t }, h); }
      return { gw: W.getGw() && W.getGw().myst, done: W.getGame().myst.done }; })()""")
    check("parcourue : trouvée, +10 pendant la balade", got and got["gw"] == 10 and got["done"] == 1, got)
    check("toast « Rue mystère trouvée »", "Rue mystère trouvée" in P.evaluate("document.body.innerText"))
    nl2 = P.evaluate("(() => { let n = 0; window.__wouaf.map.eachLayer(l => { if (l.options && l.options.className === 'mystline') n++; }); return n; })()")
    check("trouvée : elle ne brille plus", nl2 == 0, nl2)
    res = P.evaluate("(() => { const W = window.__wouaf, r = W.finishGame(25, true, 2000, Date.now() - 25 * 60000, W.getGame().home, 0); return { my: r.myst, gx: r.gx.my, box: W.partyBox({}, r) }; })()")
    after = P.evaluate("(() => { const g = window.__wouaf.getGame(), k = Object.keys(g.bonus || {}); return k.reduce((a, x) => a + g.bonus[x], 0); })()")
    check("payée hors plafond (+0,10 € dans les bonus) et notée pour l'annulation", res["my"] == 10 and res["gx"] == 10 and abs(after - before - 0.10) < 0.001, [res, before, after])
    check("récap : « Rue mystère du jour trouvée : +10 »", "Rue mystère du jour trouvée : +10" in res["box"], res["box"][:200])
    P.evaluate("window.__wouaf.cancelWalk()"); P.wait_for_timeout(500)
    check("une seule fois par jour", P.evaluate("window.__wouaf.mystLive()") is None)
    # ---------- 🧭 Propose-moi sur le graphe ----------
    P.evaluate("(() => { const g = window.__wouaf.getGame(); g.myst = null; })()")
    loops = P.evaluate("""(() => { const W = window.__wouaf, h = W.getGame().home, r = W.planLoops(h, 30 * 58.3);
      return r.map(p => ({ t: p._title, m: Math.round(p.m), nv: p.never, n: p.line.length, a: p.line[0], z: p.line[p.line.length - 1],
        on: p.line.every(q => Math.abs((q.lat - 48.8566) / 0.0009 - Math.round((q.lat - 48.8566) / 0.0009)) < .02 || Math.abs((q.lon - 2.3522) / 0.00137 - Math.round((q.lon - 2.3522) / 0.00137)) < .02 || Math.abs((q.lat - 48.8566) / 0.0009 - .5 - Math.round((q.lat - 48.8566) / 0.0009 - .5)) < .02) })); })()""")
    check("plusieurs boucles (2 à 5)", 2 <= len(loops) <= 5, loops)
    check("des boucles : retour au départ", all(abs(l["a"]["lat"] - l["z"]["lat"]) < 1e-7 and abs(l["a"]["lon"] - l["z"]["lon"]) < 1e-7 for l in loops), [(l["a"], l["z"]) for l in loops][:2])
    check("longueur proche de 30 min (1,3 – 2,3 km)", all(1300 <= l["m"] <= 2300 for l in loops), [l["m"] for l in loops])
    check("sur les vraies rues du plan", all(l["on"] for l in loops), loops)
    check("elles passent surtout par des rues jamais faites", all(l["nv"] >= 50 for l in loops), [l["nv"] for l in loops])
    check("une boucle passe par la rue mystère", any("rue mystère" in l["t"] for l in loops), [l["t"] for l in loops])
    net["other"] = 0
    P.click("#miniMap"); P.wait_for_timeout(300); P.click("#chRoute"); P.wait_for_timeout(2500)
    t = P.inner_text("#propCard")
    check("Propose-moi : parcours proposé tout de suite", "J'y vais" in t or not P.locator("#propGo").is_hidden(), t[:200])
    check("affiche « rues jamais faites »", "jamais faites" in t, t[:200])
    check("aucun service d'itinéraire appelé", net["other"] == 0, net)
    P.screenshot(path="/tmp/myst_prop.png")
    P.click("#propX"); P.wait_for_timeout(400)
    # ---------- options ----------
    P.evaluate("window.__OPT = { planRoutes: false }")
    check("option éteinte : plus de boucles du plan", P.evaluate("window.__wouaf.planLoops(window.__wouaf.getGame().home, 1750).length") == 0)
    P.evaluate("window.__OPT = { myst: false }; window.__wouaf.getGame().myst = null")
    check("option rue mystère éteinte : rien", P.evaluate("window.__wouaf.mystToday()") is None)
    P.evaluate("window.__OPT = { mystCs: 25 }; window.__wouaf.getGame().myst = null"); P.wait_for_timeout(100)
    P.evaluate("window.__wouaf.sheetOptions()"); P.wait_for_timeout(400)
    so = P.inner_text("#sheet")
    check("Options : rue mystère, montant, Propose-moi plus malin", "Rue mystère du jour" in so and "plus malin" in so, so[:100])
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
