"""v4.9.12 : une seule carte : le plan OSM (simulé) sur les cartes Leaflet (exploration, chaleur), vraie carte Leaflet (tests/build-leaflet.sh)."""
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
import e2e_common as E
REAL = open("/tmp/leaflet-real.js").read()
CSS = open("/tmp/lf/dist/leaflet.css").read() if os.path.exists("/tmp/lf/dist/leaflet.css") else ""
def phone(pw, init):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width":393,"height":800}, geolocation={"latitude":48.8566,"longitude":2.3522}, permissions=["geolocation"], has_touch=True, is_mobile=True)
    def cdn(route):
        u = route.request.url
        if "leaflet.min.js" in u: route.fulfill(body=REAL, content_type="application/javascript")
        elif "leaflet.min.css" in u: route.fulfill(body=CSS, content_type="text/css")
        else: route.abort()
    ctx.route("**/cdnjs.cloudflare.com/**", cdn)
    for pat in ("**/fonts.googleapis.com/**","**/fonts.gstatic.com/**","**/*tile*/**"): ctx.route(pat, lambda r: r.abort())
    ctx.route("**/photon.komoot.io/**", lambda r: r.fulfill(body='{"features":[]}', content_type="application/json"))
    ctx.route("**/overpass-api.de/**", over)
    ctx.route("**/api.open-meteo.com/**", lambda r: r.fulfill(body='{}', content_type="application/json"))
    def api(route):
        req = route.request; st, data = E.local_api(req.method, req.url[len(E.API_HOST):], req.post_data_buffer)
        route.fulfill(status=st, body=data, headers={"content-type":"application/json","access-control-allow-origin":"*"})
    ctx.route(E.API_HOST + "/**", api)
    ctx.add_init_script(init)
    p = ctx.new_page(); p.on("pageerror", lambda e: errs.append(str(e)))
    return b, p
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));localStorage.setItem('wouaf-acc-skip','1');localStorage.setItem('wouaf-sup', JSON.stringify('tok-test'));"
INIT = (E.NO_POP + "if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'Éric'}));" + JEU + "}")
PX = """(sel => { const cvs=[...document.querySelectorAll(sel + ' .planlayer canvas')].filter(c=>c.width>0); let n=0; for (const c of cvs){ const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; for(let i=3;i<d.length;i+=400) if(d[i]>200) n++; } return [cvs.length, n]; })"""
errs = []
with sync_playwright() as pw:
    b, p = phone(pw, INIT)
    p.goto(E.SITE); p.wait_for_function("window.__wouaf !== undefined", timeout=15000)
    p.wait_for_timeout(8000)
    p.evaluate("document.querySelectorAll('#sheetX').forEach(x => x.click())"); p.wait_for_timeout(400)
    check("plan téléchargé", p.evaluate("window.__wouaf.planUse()") and hits["n"] == 1, hits)
    p.evaluate("window.__wouaf.openExplore()"); p.wait_for_timeout(2500)
    r = p.evaluate(PX + "('#map')")
    check("exploration : le même plan sur la carte", r[0] > 0 and r[1] > 50, r)
    check("exploration : la carte habituelle est atténuée dessous", p.evaluate("document.querySelector('#map').classList.contains('planmap')"))
    p.screenshot(path="/tmp/explore-plan.png")
    p.evaluate("window.__wouaf.closeExplore && window.__wouaf.closeExplore()"); p.wait_for_timeout(500)
    p.evaluate("window.__wouaf.sheetHeat()"); p.wait_for_timeout(2500)
    r = p.evaluate(PX + "('#hmap')")
    check("carte de chaleur : le même plan", r[0] > 0 and r[1] > 50, r)
    p.screenshot(path="/tmp/heat-plan.png")
    p.evaluate("document.querySelectorAll('#sheetX').forEach(x => x.click())"); p.wait_for_timeout(400)
    p.evaluate("window.__OPT = { planMaps: false }; window.__wouaf.planMapsAll();"); p.wait_for_timeout(500)
    check("option éteinte : la carte habituelle revient", p.evaluate("!document.querySelector('#map .planlayer') && !document.querySelector('#map').classList.contains('planmap')"))
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
