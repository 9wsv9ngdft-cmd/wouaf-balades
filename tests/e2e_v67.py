"""v4.9.8 : haut et carte comme la maquette G1, ligne trésor / cadeau sous la carte, superviseur sans brouillard (vraie carte pour les pixels).
Lancer d'abord tests/build-leaflet.sh (vraie carte), node tests/serve-worker.mjs et python3 -m http.server 8000."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
import e2e_common as E
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
def INIT(who, extra=""): return ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'%s'}));%s}" % (who, extra))
SETUP = """() => { const W = window.__wouaf, now = Date.now(), g = W.getGame();
  g.home = { lat: 48.85, lon: 2.35 };
  const pts = []; for (let i = 0; i < 40; i++) pts.push({ lat: 48.85 + i * 0.0002, lon: 2.35 + Math.sin(i / 6) * 0.002 });
  localStorage.setItem('wouaf-traces', JSON.stringify([{ d: W.dayNum() - 1, s: W.encPoly(pts, 5), w: 'Marguerite', t: now - 86400000 }]));
  localStorage.setItem('wouaf-jeu', JSON.stringify(g));
  localStorage.setItem('wouaf-silver', JSON.stringify({ id: 'sv1', lat: 48.842, lon: 2.338, at: now }));
  W.setWx({ at: now, t: -1, p: 0, code: 73, day: 1, hr: [] }); W.renderHome(); W.drawMiniMap(); }"""
R = """s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), d: getComputedStyle(e).display }; }"""
errs = []
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT("Marguerite"), legacy=False)
    P.emulate_media(color_scheme="dark"); P.set_viewport_size({"width": 390, "height": 844}); open_app(P, 2500)
    P.evaluate(SETUP); P.wait_for_timeout(1200)
    r = lambda s: P.evaluate("(" + R + ")(" + json.dumps(s) + ")")
    g1, card, tab, hero = r("#g1Top"), r("#goCard"), r("#tabbar"), r(".heroRow")
    check("une bande fine en haut (l'ancienne bulle est cachée)", g1["d"] == "flex" and hero["d"] == "none" and g1["b"] - g1["t"] <= 64, (g1, hero))
    check("la carte prend tout l'écran : du haut jusqu'aux onglets, sans marges", card["t"] == 0 and card["l"] == 0 and card["r"] == 390 and abs(card["b"] - tab["t"]) <= 1, (card, tab))
    check("la carte du haut flotte par-dessus la carte", P.evaluate("(() => { const b = document.querySelector('#g1Top').getBoundingClientRect(); const e = document.elementFromPoint(b.left + 20, b.top + 20); return !!e.closest('#g1Top'); })()"))
    t = P.inner_text("#g1Top")
    check("plus de « Salut » ni de prénom coupé", "Salut" not in t, t)
    check("ligne 2 : la phrase de Roxy avec sa photo", "neige" in P.inner_text("#g1SayT") and P.evaluate("!!document.querySelector('#g1Av').getAttribute('src')"), P.inner_text("#g1SayT"))
    check("tirelire et place en petit, assez grandes pour le doigt", P.evaluate("['#g1Purse','#g1Rank'].every(s => { const b = document.querySelector(s).getBoundingClientRect(); return b.height >= 40 && b.width >= 44 && b.width <= 110; })"))
    check("plus de barre de niveau ni de « jusqu'à + » sur l'accueil", not P.locator("#lvlRow").is_visible() and not P.locator("#purseUp").is_visible())
    lot = P.inner_text("#lotLine") if P.locator("#lotLine").is_visible() else ""
    check("cadeau argenté = ligne fixe en bas (direction + distance)", "🥈" in lot and ("m" in lot), lot)
    check("plus d'icônes au bord ni d'emoji sur la carte", not P.locator("#edSv").is_visible() and not P.locator("#edTr").is_visible() and not P.locator("#miniTr").is_visible())
    P.screenshot(path="/tmp/v67_home.png")
    P.click("#llSv"); P.wait_for_timeout(600)
    check("toucher la ligne 🥈 = fiche du cadeau argenté", "argenté" in P.inner_text("#sheet"), P.inner_text("#sheet")[:80])
    P.click("#sheetX"); P.wait_for_timeout(500)
    P.click("#g1Rank"); P.wait_for_timeout(600)
    check("toucher la place = classement", "Semaine" in P.inner_text("#sheet"), P.inner_text("#sheet")[:80])
    P.click("#sheetX"); P.wait_for_timeout(500)
    P.click("#g1Say"); P.wait_for_timeout(600)
    check("toucher la phrase de Roxy = lui parler (tchat)", "rien n'est envoyé" in P.inner_text("#sheet") and "Tu gères ta balade" not in P.inner_text("#sheet"), P.inner_text("#sheet")[:120])
    P.click("#sheetX"); P.wait_for_timeout(500)
    P.mouse.click(300, 500); P.wait_for_timeout(600)
    check("toucher la carte (sous la carte du haut) = question du départ", "Tu gères ta balade" in P.inner_text("#sheet"), P.inner_text("#sheet")[:120])
    P.click("#sheetX"); P.wait_for_timeout(500)
    P.evaluate("window.__wouaf.sheetRoxyOpen()"); P.wait_for_timeout(500)
    st = P.inner_text("#sheet")
    check("fiche de Roxy : niveau, Parle-moi et « à gagner aujourd'hui »", "Parle-moi" in st and "à gagner aujourd'hui" in st, st[:300])
    P.click("#sheetX"); P.wait_for_timeout(400)
    check("pas de bouton Brouillard chez un promeneur", not P.evaluate("document.body.classList.contains('supfog')"))
    P.evaluate("window.__OPT = { g1: false }; window.__wouaf.renderHome(); window.__wouaf.placeHome(); window.__wouaf.drawMiniMap();"); P.wait_for_timeout(600)
    P.emulate_media(color_scheme="light"); P.wait_for_timeout(800); P.evaluate("window.__wouaf.drawMiniMap()"); P.wait_for_timeout(400)
    import io; from PIL import Image
    bg = Image.open(io.BytesIO(P.screenshot())).convert("RGB").getpixel((330, 450))
    check("mode clair : la grande carte est claire (plus noire)", bg[0] > 200 and bg[1] > 200, bg)
    P.emulate_media(color_scheme="dark"); P.evaluate("window.__wouaf.drawMiniMap()"); P.wait_for_timeout(400)
    o = P.evaluate("window.__wouaf.sheetOptions(), document.querySelector('#sheet').innerText")
    check("Options : plus de « maquette G1 », montants réglables", "G1" not in o and "Trésor de la semaine" in o and "Cadeau argenté" in o and "Défi du jour" in o, o[:400])
    P.click("#sheetX"); P.wait_for_timeout(400)
    P.evaluate("localStorage.setItem('wouaf-opts', JSON.stringify({ huntCs: 300, defiCs: 20 })); window.__wouaf.applyOpts();")
    P.evaluate("window.__wouaf.sheetBonus ? 0 : 0")
    check("montants des options appliqués", P.evaluate("window.__wouaf.missions().some(m => /\+20/.test(m.t))"), P.evaluate("window.__wouaf.missions().map(m => m.t)"))
    check("option g1 éteinte : l'ancien haut revient", r(".heroRow")["d"] != "none" and r("#g1Top")["d"] == "none" and r("#goCard")["t"] > 100, (r(".heroRow"), r("#goCard")))
    check("aucune erreur JavaScript", not errs, errs)
    b.close()

# --- superviseur : carte claire, bouton « 👁️ Brouillard » (vraie carte Leaflet) ---
REAL = open("/tmp/leaflet-real.js").read()
CSS = open("/tmp/lf/dist/leaflet.css").read() if os.path.exists("/tmp/lf/dist/leaflet.css") else ""
def phone(pw, init):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width":393,"height":760}, geolocation={"latitude":48.8566,"longitude":2.3522}, permissions=["geolocation"], has_touch=True, is_mobile=True)
    def cdn(route):
        u = route.request.url
        if "leaflet.min.js" in u: route.fulfill(body=REAL, content_type="application/javascript")
        elif "leaflet.min.css" in u: route.fulfill(body=CSS, content_type="text/css")
        else: route.abort()
    ctx.route("**/cdnjs.cloudflare.com/**", cdn)
    for pat in ("**/fonts.googleapis.com/**","**/fonts.gstatic.com/**","**/*tile*/**"): ctx.route(pat, lambda r: r.abort())
    ctx.route("**/photon.komoot.io/**", lambda r: r.fulfill(body='{"features":[]}', content_type="application/json"))
    ctx.route("**/overpass**", lambda r: r.fulfill(body='{"elements":[]}', content_type="application/json"))
    ctx.route("**/api.open-meteo.com/**", lambda r: r.fulfill(body='{}', content_type="application/json"))
    def api(route):
        req = route.request; st, data = E.local_api(req.method, req.url[len(E.API_HOST):], req.post_data_buffer)
        route.fulfill(status=st, body=data, headers={"content-type":"application/json","access-control-allow-origin":"*"})
    ctx.route(E.API_HOST + "/**", api)
    ctx.add_init_script(init)
    p = ctx.new_page(); p.on("pageerror", lambda e: errs.append(str(e)))
    return b, p
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{'54285:1809':1},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));localStorage.setItem('wouaf-acc-skip','1');"
PX = """(() => { const cv=[...document.querySelectorAll('.leaflet-fog-pane canvas, .leaflet-pane canvas')].find(c=>c.width>0); if(!cv) return null;
   const ctx=cv.getContext('2d'), r=cv.getBoundingClientRect(), mr=document.querySelector('#map').getBoundingClientRect();
   const d = ctx.getImageData(Math.round((mr.left+30-r.left)*cv.width/r.width), Math.round((mr.top+60-r.top)*cv.height/r.height), 1, 1).data; return Array.from(d); })()"""
errs = []
with sync_playwright() as pw:
    for who, sup in (("Éric", True), ("Léa", False)):
        extra = JEU + ("localStorage.setItem('wouaf-sup', JSON.stringify('tok-test'));" if sup else "")
        b, p = phone(pw, INIT(who, extra))
        p.goto(E.SITE); p.wait_for_function("window.__wouaf !== undefined", timeout=15000); p.wait_for_timeout(3500)
        p.evaluate("document.querySelectorAll('#sheetX').forEach(x => x.click())"); p.wait_for_timeout(500)
        p.evaluate("window.__wouaf.openExplore()"); p.wait_for_timeout(2500)
        px = p.evaluate(PX)
        if sup:
            check("superviseur : pas de brouillard sur la carte d'exploration", px and px[3] < 40, px)
            check("superviseur : bouton « 👁️ Brouillard » visible", p.locator("#fogBtn").is_visible())
            p.screenshot(path="/tmp/v67_sup_clear.png")
            p.click("#fogBtn"); p.wait_for_timeout(800); px2 = p.evaluate(PX)
            check("« 👁️ Brouillard » : la carte comme les promeneurs", px2 and px2[3] > 230 and px2[0] > 215, px2)
            p.screenshot(path="/tmp/v67_sup_fog.png")
            p.click("#fogBtn"); p.wait_for_timeout(800); px3 = p.evaluate(PX)
            check("re-toucher : carte claire de nouveau", px3 and px3[3] < 40, px3)
        else:
            check("promeneur : brouillard comme avant", px and px[3] > 230, px)
            check("promeneur : pas de bouton Brouillard", not p.locator("#fogBtn").is_visible())
        b.close()
check("aucune erreur JavaScript (vraie carte)", not errs, errs)
print("\n" + ("TOUT VERT" if not FAILS else "ÉCHECS : " + ", ".join(FAILS)))
