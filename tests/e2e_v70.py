"""v4.9.11 : vrai plan du quartier (OSM simulé) sur l'accueil : téléchargé en arrière-plan, gardé, dessiné à la place des cases, % des rues, carte qui vit, options."""
import sys, os, json, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
lat0, lon0, dla, dlo = 48.8566, 2.3522, 0.0009, 0.00137
els, hits = [], {"n": 0}
for i in range(-12, 13):
    els.append({"type": "way", "tags": {"highway": "residential" if i % 4 else "secondary"}, "geometry": [{"lat": lat0 + i * dla, "lon": lon0 + j * dlo} for j in range(-12, 13)]})
    els.append({"type": "way", "tags": {"highway": "residential"}, "geometry": [{"lat": lat0 + j * dla, "lon": lon0 + i * dlo} for j in range(-12, 13)]})
for i in range(-8, 8):
    for j in range(-8, 8):
        if (i, j) in ((1, 1), (1, 2), (2, 1), (2, 2)): continue
        a, o = lat0 + (i + .2) * dla, lon0 + (j + .2) * dlo
        els.append({"type": "way", "tags": {"building": "yes", "building:levels": str(2 + (i * j) % 5)}, "geometry": [{"lat": a, "lon": o}, {"lat": a, "lon": o + .6 * dlo}, {"lat": a + .6 * dla, "lon": o + .6 * dlo}, {"lat": a + .6 * dla, "lon": o}, {"lat": a, "lon": o}]})
pk = [(1, 1), (1, 3), (3, 3), (3, 1), (1, 1)]
els.append({"type": "way", "tags": {"leisure": "park"}, "geometry": [{"lat": lat0 + a * dla, "lon": lon0 + b * dlo} for a, b in pk]})
els.append({"type": "way", "tags": {"waterway": "river"}, "geometry": [{"lat": lat0 + k * dla, "lon": lon0 - 9.5 * dlo} for k in range(-12, 13)]})
OVER = json.dumps({"elements": els})
def over(r):
    if "building" in urllib.parse.unquote(r.request.url): hits["n"] += 1
    r.fulfill(body=OVER, content_type="application/json")
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));localStorage.setItem('wouaf-acc-skip','1');"
INIT = ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'Léa'}));" + JEU + "}")
errs = []
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT, legacy=False)
    c.route("**/overpass-api.de/**", over)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 1500)
    check("rien de téléchargé au lancement", hits["n"] == 0, hits)
    # une balade le long d'une rue il y a 10 jours (doré), une autre hier (cette semaine)
    P.evaluate("""() => { const W = window.__wouaf, mk = (pts, d) => ({ d: W.dayNum() - d, s: W.encPoly(pts, 5), w: 'Léa', t: Date.now() - d * 864e5 });
      const a = [], b = []; for (let k = 0; k <= 6; k++){ a.push({ lat: 48.8566, lon: 2.3522 + k * 0.00137 }); b.push({ lat: 48.8566 + k * 0.0009, lon: 2.3522 }); }
      localStorage.setItem('wouaf-traces', JSON.stringify([mk(a, 10), mk(b, 1)]));
      const g = W.getGame(); g.seen = {}; for (const q of b) g.seen[Math.floor(q.lat / 0.0009) + ':' + Math.floor(q.lon / 0.0013)] = W.dayNum() - 1; }""")
    P.wait_for_timeout(6500)
    check("téléchargé en arrière-plan après quelques secondes", hits["n"] == 1, hits)
    st = P.evaluate("() => { const p = window.__wouaf.getPlan(); return p ? { r: p.roads.length, b: p.bld.length, g: p.green.length, w: p.wline.length, ok: localStorage.getItem('wouaf-plan-ok'), use: window.__wouaf.planUse() } : null; }")
    check("plan gardé (rues, immeubles, parc, rivière)", st and st["r"] == 50 and st["b"] >= 200 and st["g"] == 1 and st["w"] == 1 and st["ok"] == "1" and st["use"], st)
    P.wait_for_timeout(800)
    P.screenshot(path="/tmp/plan.png")
    pct = P.inner_text("#miniPct")
    check("% des rues à la place des cases", "des rues" in pct, pct)
    pp = P.evaluate("window.__wouaf.planPct()")
    check("% juste (environ 1,2 km faits)", pp and 0 < pp["pct"] <= 5 and 0.8 < pp["km"] < 1.6, pp)
    leg = P.evaluate("[...document.querySelectorAll('#miniLeg .lg')].filter(e => !e.hidden).map(e => e.textContent)")
    check("légende : cette semaine / pas faites depuis 7 jours / jamais faites", "cette semaine" in leg and "jamais faites" in leg and "pas faites depuis 7 jours" in leg, leg)
    check("la carte vit (calque animé)", P.evaluate("document.querySelector('#miniFx').width > 0"))
    P.reload(); P.wait_for_timeout(3000)
    check("2e ouverture : lu sur le téléphone, rien de re-téléchargé", hits["n"] == 1 and P.evaluate("window.__wouaf.planUse()"), hits)
    ph = P.evaluate("window.__wouaf.planPhase({lat:48.85,lon:2.35})")
    check("lumière selon l'heure", ph in ("day", "gold", "night"), ph)
    P.evaluate("window.__OPT = { planFx: false }; window.__wouaf.drawMiniMap();"); P.wait_for_timeout(300)
    check("option « carte qui vit » éteinte : plus d'animation", P.evaluate("document.querySelector('#miniFx').width === 0"))
    P.evaluate("window.__OPT = { plan: false }; window.__wouaf.drawMiniMap();"); P.wait_for_timeout(300)
    check("option « vrai plan » éteinte : la carte d'avant", "des rues" not in P.inner_text("#miniPct") and P.evaluate("document.querySelector('#miniLeg .never').hidden"))
    P.evaluate("window.__OPT = {}; window.__wouaf.sheetPlan();"); P.wait_for_timeout(300)
    check("Superviseur › Plan du quartier : état", "immeubles" in P.inner_text("#sheet"), P.inner_text("#sheet")[:120])
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
