"""v4.9.10 : fausses balades du superviseur (vraies rues via Overpass simulé), sur ce téléphone seulement, et retour à la vraie carte."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
# un quadrillage de « rues » de 100 m autour de la maison (48.8566, 2.3522), comme une réponse d'Overpass
ways, lat0, lon0, dla, dlo = [], 48.8566, 2.3522, 0.0009, 0.00137
for i in range(-14, 15):
    ways.append({"type": "way", "geometry": [{"lat": lat0 + i * dla, "lon": lon0 + j * dlo} for j in range(-14, 15)]})
    ways.append({"type": "way", "geometry": [{"lat": lat0 + j * dla, "lon": lon0 + i * dlo} for j in range(-14, 15)]})
OVER = json.dumps({"elements": ways})
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{'54285:1809':5},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));localStorage.setItem('wouaf-acc-skip','1');"
def INIT(who, sup): return ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'%s'}));%s%s}" % (who, JEU, "localStorage.setItem('wouaf-sup', JSON.stringify('tok-test'));" if sup else ""))
errs = []
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT("Éric", True), legacy=False)
    c.route("**/overpass-api.de/**", lambda r: r.fulfill(body=OVER, content_type="application/json"))
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 2500)
    P.evaluate("window.__wouaf.sheetSupMenu()"); P.wait_for_timeout(400)
    check("Superviseur : entrée « Fausses balades »", "Fausses balades" in P.inner_text("#sheet"))
    P.click("#muSupW"); P.wait_for_timeout(500)
    P.click("#dmGo"); P.wait_for_timeout(4000)
    st = P.evaluate("""() => { const W = window.__wouaf, t = W.getTraces(), g = W.getGame();
      return { on: W.demoOn(), n: t.length, raw: W.rawTraces().length, seen: Object.keys(g.seen).length, real: JSON.parse(localStorage.getItem('wouaf-demo-bak')).seen['54285:1809'], bak: !!localStorage.getItem('wouaf-demo-bak'),
        months: new Set(t.map(x => new Date(x.t).getMonth())).size, yest: t.some(x => x.d === W.dayNum() - 1) }; }""")
    check("90 fausses balades, gardées à part des vraies", st["on"] and st["n"] >= 80 and st["raw"] == 0, st)
    check("cases vues ajoutées, la vraie case gardée", st["seen"] > 50 and st["real"] == 5 and st["bak"], st)
    check("sur plusieurs mois, dont une hier", st["months"] >= 6 and st["yest"], st)
    # les tracés suivent les rues : chaque point est sur une ligne du quadrillage
    off = P.evaluate("""() => { const W = window.__wouaf; let bad = 0, n = 0; for (const t of W.getTraces()) for (const q of W.decPoly(t.s, 5)){ n++;
        const a = Math.abs((q.lat - 48.8566) / 0.0009 - Math.round((q.lat - 48.8566) / 0.0009)), o = Math.abs((q.lon - 2.3522) / 0.00137 - Math.round((q.lon - 2.3522) / 0.00137));
        if (Math.min(a, o) > 0.05) bad++; } return [bad, n]; }""")
    check("les fausses balades suivent les rues", off[1] > 200 and off[0] == 0, off)
    P.click("#sheetX"); P.wait_for_timeout(600)
    check("rond « Hier » affiché", not P.evaluate("document.querySelector('#hierMap').hidden"))
    P.screenshot(path="/tmp/demo-accueil.png")
    check("pas de sauvegarde serveur pendant la démo", P.evaluate("(() => { const k = localStorage.getItem('wouaf-bk'); window.__wouaf.backupNow(true); return localStorage.getItem('wouaf-bk') === k; })()"))
    # une vraie balade faite entre-temps (case du jour) : gardée en effaçant
    P.evaluate("() => { const W = window.__wouaf, g = W.getGame(); g.seen['99999:1'] = W.dayNum(); localStorage.setItem('wouaf-jeu', JSON.stringify(g)); }")
    P.evaluate("window.__wouaf.sheetDemo()"); P.wait_for_timeout(400); P.click("#dmOff"); P.wait_for_timeout(600)
    st = P.evaluate("() => { const W = window.__wouaf, g = W.getGame(); return { on: W.demoOn(), n: W.getTraces().length, keys: Object.keys(g.seen).sort(), v: g.seen['54285:1809'], demo: localStorage.getItem('wouaf-demo') }; }")
    check("Tout effacer : la vraie carte revient (+ la vraie balade du jour)", not st["on"] and st["n"] == 0 and st["keys"] == ["54285:1809", "99999:1"] and st["v"] == 5 and st["demo"] is None, st)
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
    # un promeneur : rien
    b, c, P = new_phone(pw, errors=errs, init=INIT("Léa", False), legacy=False)
    open_app(P, 2000)
    P.evaluate("window.__wouaf.sheetSupMenu && 0")
    check("promeneur : jamais de fausses balades", not P.evaluate("window.__wouaf.demoOn()"))
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
