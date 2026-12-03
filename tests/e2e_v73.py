"""v4.9.15 : carte libre sur l'accueil (pincer, glisser, toucher une rue, double toucher = maison), départ par la patte, bandeau unique, coins, dégradé des rues, animation qui repart."""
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
    b, c, P = new_phone(pw, errors=errs, init=INIT + GEO, legacy=False, cl=True)
    c.route("**/overpass-api.de/**", over)
    THREE = open("/tmp/three.min.js", encoding="utf-8").read(); treq = []
    c.route("**/three.min.js", lambda r: (treq.append(1), r.fulfill(body=THREE, content_type="application/javascript")))
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 1500)
    P.evaluate("""() => { const W = window.__wouaf, a = [], b2 = []; for (let k = -6; k <= 6; k++) a.push({ lat: 48.8566, lon: 2.3522 + k * 0.00137 });
      for (let k = -6; k <= 6; k++) b2.push({ lat: 48.8566 + k * 0.0009, lon: 2.3522 + 3 * 0.00137 });
      localStorage.setItem('wouaf-traces', JSON.stringify([{ d: W.dayNum() - 40, s: W.encPoly(b2, 5), w: 'Léa', t: Date.now() - 40 * 864e5 }, { d: W.dayNum() - 3, s: W.encPoly(a, 5), w: 'Léa', t: Date.now() - 3 * 864e5 }]));
      const g = W.getGame(); for (let k = -6; k <= 6; k++){ g.seen[W.cellOf ? W.cellOf(a[k + 6]) : ''] = W.dayNum() - 3; } }""")
    P.wait_for_timeout(6800)
    for _ in range(5):
        if P.evaluate("!!(document.querySelector('#modal') && document.querySelector('#modal').classList.contains('open'))"): P.evaluate("document.querySelector('#sheetX').click()"); P.wait_for_timeout(500)
    P.evaluate("window.__wouaf.drawMiniMap()"); P.wait_for_timeout(400)
    check("plan téléchargé", P.evaluate("window.__wouaf.planUse()"))
    # bandeau unique, titre en bas, coins
    check("plus de gros titre en haut", P.evaluate("getComputedStyle(document.querySelector('header')).display") == "none")
    top = P.evaluate("document.querySelector('#g1Top').getBoundingClientRect().top")
    check("le bandeau Roxy est tout en haut", 0 <= top <= 60, top)
    foot = P.inner_text("#homeFoot")
    check("« Wouaf Balades · v4.9.17 » en bas", "Wouaf Balades" in foot and "4.9.17" in foot, foot)
    ev = P.evaluate("(() => { const e = document.querySelector('#evDeco'); return e && e.parentNode.id + '|' + e.textContent; })()")
    check("🎄 Avent dans le bandeau du haut (4.9.17)", ev.startswith("g1Top|") and "🎄" in ev, ev)
    check("légende repliée", not P.evaluate("document.querySelector('#miniLeg').offsetParent"))
    P.click("#legBtn"); P.wait_for_timeout(200)
    lt = P.evaluate("document.querySelector('#miniLeg').offsetParent ? document.querySelector('#miniLeg').innerText : ''")
    check("légende ouverte au toucher, avec le dégradé 7 j → 30 j +", "7 j → 30 j +" in lt, lt)
    P.click("#legBtn"); P.wait_for_timeout(200)
    check("« Touche la carte pour partir » caché", not P.evaluate("document.querySelector('#miniTap').offsetParent"))
    tiers = P.evaluate("window.__wouaf.planFxFresh().map(q => q[4])")
    check("dégradé : rues à 1 mois (niveau 3) et à 3 jours (pas dans le doré)", 3 in tiers, sorted(set(tiers)))
    P.screenshot(path="/tmp/v73_home.png")
    # la carte bouge sans lancer la balade (4.9.16 : la carte penchée se pose d'abord à plat ; ici on la pose avant)
    P.evaluate("document.querySelector('#miniMap').classList.add('free')"); P.wait_for_timeout(450)
    box = P.locator("#miniMap").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] * .65
    P.mouse.move(cx, cy); P.mouse.down(); P.mouse.move(cx - 60, cy - 40, steps=6); P.mouse.up(); P.wait_for_timeout(500)
    mv = P.evaluate("window.__wouaf.getMv()")
    check("glisser déplace la carte", abs(mv["dx"]) > 20 and abs(mv["dy"]) > 10, mv)
    check("glisser ne lance pas la balade", not P.evaluate("!!window.__wouaf.state.walk") and not P.locator("#chFree").is_visible())
    P.mouse.move(cx, cy); P.mouse.wheel(0, -400); P.wait_for_timeout(300)
    z = P.evaluate("window.__wouaf.getMv().z")
    check("zoom (molette / pincer)", z > 1.3, z)
    # pincer à deux doigts (événements pointer)
    P.evaluate("window.__wouaf.mvHome(); document.querySelector('#miniMap').classList.add('free')")
    zz = P.evaluate("""(() => { const box = document.querySelector('#miniMap'), r = box.getBoundingClientRect(), X = r.left + r.width / 2, Y = r.top + r.height * .6;
      const ev = (t, id, x, y) => box.dispatchEvent(new PointerEvent(t, { pointerId: id, clientX: x, clientY: y, bubbles: true, pointerType: 'touch', isPrimary: id === 1 }));
      ev('pointerdown', 1, X - 30, Y); ev('pointerdown', 2, X + 30, Y);
      for (let k = 1; k <= 6; k++){ ev('pointermove', 1, X - 30 - k * 10, Y); ev('pointermove', 2, X + 30 + k * 10, Y); }
      ev('pointerup', 1, X - 90, Y); ev('pointerup', 2, X + 90, Y); return window.__wouaf.getMv().z; })()""")
    check("pincer à deux doigts zoome", zz > 2, zz)
    # 4.9.15 : la carte est dessinée plus grande que l'écran (pas de bords noirs au geste), la patte garde sa taille, on reste dans le plan
    ov = P.evaluate("(() => { const cv = document.querySelector('#miniCv'), b = document.querySelector('#miniMap'); return [cv.getBoundingClientRect().width, b.getBoundingClientRect().width, parseFloat(cv.style.left) || 0]; })()")
    check("toile plus grande que l'écran (marge tout autour)", ov[0] > ov[1] * 1.4 and ov[2] < -50, ov)
    inv = P.evaluate("""(() => { const box = document.querySelector('#miniMap'), r = box.getBoundingClientRect(), X = r.left + r.width / 2, Y = r.top + r.height * .6;
      const ev = (t, id, x, y) => box.dispatchEvent(new PointerEvent(t, { pointerId: id, clientX: x, clientY: y, bubbles: true, pointerType: 'touch' }));
      window.__wouaf.mvHome(); document.querySelector('#miniMap').classList.add('free'); ev('pointerdown', 1, X - 30, Y); ev('pointerdown', 2, X + 30, Y); ev('pointermove', 1, X - 60, Y); ev('pointermove', 2, X + 60, Y);
      const v = parseFloat(document.querySelector('#miniTilt').style.getPropertyValue('--inv')); ev('pointerup', 1, X - 60, Y); ev('pointerup', 2, X + 60, Y); return v; })()""")
    check("pendant le pincement, la patte garde sa taille (--inv)", inv and inv < .8, inv)
    P.evaluate("window.__wouaf.mvHome(); document.querySelector('#miniMap').classList.add('free')")
    P.mouse.move(cx, cy); P.mouse.down()
    for k in range(1, 9): P.mouse.move(cx + 300, cy + 300 * (k % 2), steps=3); P.mouse.move(cx, cy, steps=1)
    P.mouse.up(); P.wait_for_timeout(300)
    for _ in range(6):
        P.mouse.move(cx, cy); P.mouse.down(); P.mouse.move(cx + 350, cy + 350, steps=8); P.mouse.up(); P.wait_for_timeout(200)
    mv = P.evaluate("window.__wouaf.getMv()")
    check("on ne part pas au-delà du plan (1,1 km au plus)", (mv["dx"] ** 2 + mv["dy"] ** 2) ** .5 <= 1101, mv)
    P.evaluate("window.__wouaf.mvHome(); document.querySelector('#miniMap').classList.add('free')"); P.mouse.move(cx, cy)
    for _ in range(8): P.mouse.wheel(0, 500); P.wait_for_timeout(60)
    check("dézoom limité (0,85)", abs(P.evaluate("window.__wouaf.getMv().z") - .85) < .01, P.evaluate("window.__wouaf.getMv().z"))
    # double toucher = retour maison
    P.evaluate("window.__wouaf.mvHome(); document.querySelector('#miniMap').classList.add('free')")
    P.mouse.move(cx, cy); P.mouse.down(); P.mouse.move(cx - 80, cy, steps=5); P.mouse.up(); P.wait_for_timeout(300)
    P.mouse.click(cx + 40, cy + 40); P.wait_for_timeout(80); P.mouse.click(cx + 40, cy + 40); P.wait_for_timeout(500)
    mv = P.evaluate("window.__wouaf.getMv()")
    check("toucher deux fois = retour à la maison", mv["dx"] == 0 and mv["dy"] == 0 and mv["z"] == 1, mv)
    # toucher une rue : l'avenue faite il y a 3 jours, puis une rue jamais faite
    v = P.evaluate("window.__wouaf.getMiniView()")
    P.evaluate("document.querySelector('#miniMap').classList.add('free')")
    P.mouse.click(box["x"] + v["cx"] + 1.5 * 0.00137 * 111320 * 0.6578 / v["mpp"], box["y"] + v["cy"]); P.wait_for_timeout(900)
    t1 = P.evaluate("document.body.innerText")
    check("toucher une rue faite : « Faite il y a 3 jours »", "il y a 3 jours" in t1, "")
    P.wait_for_timeout(2600)
    P.mouse.click(box["x"] + v["cx"] + 1.5 * 0.00137 * 111320 * 0.6578 / v["mpp"], box["y"] + v["cy"] - 2 * 0.0009 * 110540 / v["mpp"]); P.wait_for_timeout(900)
    t2 = P.evaluate("document.body.innerText")
    check("toucher une rue jamais faite : « Jamais faite »", "Jamais faite" in t2 or "Rue mystère" in t2, "")
    check("toucher la carte ne lance pas la balade", not P.evaluate("!!window.__wouaf.state.walk"))
    # la patte lance la balade
    P.evaluate("window.__wouaf.mvHome(); document.querySelector('#miniMap').classList.add('free')"); P.wait_for_timeout(300)
    P.click("#miniDog", force=True); P.wait_for_timeout(500)
    check("toucher la patte : « On y va ? »", P.locator("#chFree").is_visible())
    # l'animation repart après une fiche
    P.evaluate("document.querySelector('#sheetX').click()"); P.wait_for_timeout(600)
    P.evaluate("window.__wouaf.planAnimStop()"); P.wait_for_timeout(200)
    P.evaluate("document.body.classList.add('locked')"); P.wait_for_timeout(100); P.evaluate("document.body.classList.remove('locked')"); P.wait_for_timeout(500)
    check("la carte qui vit repart toute seule", P.evaluate("window.__wouaf.planAnimOn()"))
    # ---------- 🎬 les trois animations ----------
    check("three.js pas chargé au lancement", not treq)
    P.evaluate("window.__OPT = {}; document.body.classList.add('x'); document.body.classList.remove('x')"); P.wait_for_timeout(300)
    for _ in range(3):
        if P.evaluate("!!(document.querySelector('#modal') && document.querySelector('#modal').classList.contains('open'))"): P.evaluate("document.querySelector('#sheetX').click()"); P.wait_for_timeout(500)
    P.evaluate("window.__wouaf.fx3dLoad()"); P.wait_for_timeout(500)
    # beaucoup de rues faites pour passer un palier
    P.evaluate("""() => { const W = window.__wouaf, tr = JSON.parse(localStorage.getItem('wouaf-traces') || '[]');
      for (let i = -5; i <= 5; i++){ const a = [], b2 = []; for (let k = -6; k <= 6; k++){ a.push({ lat: 48.8566 + i * 0.0009, lon: 2.3522 + k * 0.00137 }); b2.push({ lat: 48.8566 + k * 0.0009, lon: 2.3522 + i * 0.00137 }); }
        tr.push({ d: W.dayNum(), s: W.encPoly(a, 5), w: 'Léa', t: Date.now() - 1000 * (i + 10) }, { d: W.dayNum(), s: W.encPoly(b2, 5), w: 'Léa', t: Date.now() - 500 * (i + 10) }); }
      localStorage.setItem('wouaf-traces', JSON.stringify(tr)); localStorage.setItem('wouaf-palier', '0'); }""")
    pct = P.evaluate("window.__wouaf.planPct().pct")
    P.evaluate("window.__end = 0; window.__wouaf.fxAfterWalk({ walk: null, myst: null }, () => { window.__end = 1; })"); P.wait_for_timeout(300)
    check("palier passé : le quartier se lève (3D)", P.evaluate("!!document.querySelector('#fx3d canvas')"), pct)
    P.wait_for_timeout(5200)
    hud = P.evaluate("(document.querySelector('#fx3d .fxhud') || {}).innerText || ''")
    check("« N % ! » et « Nouveau palier »", "Nouveau palier" in hud and "%" in hud, hud[:120])
    P.screenshot(path="/tmp/v73_quartier.png")
    P.wait_for_timeout(3000)
    check("puis le récap (suite)", P.evaluate("window.__end") == 1)
    check("palier retenu (pas rejoué)", int(P.evaluate("localStorage.getItem('wouaf-palier')")) >= 10)
    # rue mystère
    my = P.evaluate("(() => { const g = window.__wouaf.getGame(); g.myst = null; return window.__wouaf.mystToday(); })()")
    ok = P.evaluate("(l) => window.__wouaf.fxMyst(l, 10, false, () => { window.__end = 2; })", my["line"] if my else [[48.86, 2.35], [48.861, 2.352]])
    check("rue mystère qui s'embrase (3D)", ok)
    P.wait_for_timeout(3200); hud = P.evaluate("(document.querySelector('#fx3d .fxhud') || {}).innerText || ''")
    check("« Rue mystère ! » et « +10 »", "Rue mystère" in hud and "+10" in hud, hud[:120])
    P.screenshot(path="/tmp/v73_myst.png"); P.wait_for_timeout(2500)
    # couronne : prise (par crownWatch), volée, lundi
    P.evaluate("""() => { localStorage.setItem('wouaf-explo', JSON.stringify({ wk: '2026-11-30', rank: [{ w: 'Léa', r: 1 }, { w: 'Zoé', r: 2 }], prev: { wk: '2026-11-23', rank: [{ w: 'Tom', r: 1 }] } }));
      localStorage.setItem('wouaf-crown-had', JSON.stringify({ wk: '2026-11-30', on: false })); window.__wouaf.crownWatch(); }""")
    P.wait_for_timeout(2600)
    check("couronne prise : elle tombe sur Roxy (3D)", P.evaluate("!!document.querySelector('#fx3d canvas')"))
    P.wait_for_timeout(2400); hud = P.evaluate("(document.querySelector('#fx3d .fxhud') || {}).innerText || ''")
    check("« En tête ! »", "En tête" in hud, hud[:80]); P.screenshot(path="/tmp/v73_prise.png"); P.wait_for_timeout(2500)
    P.evaluate("""() => { localStorage.setItem('wouaf-explo', JSON.stringify({ wk: '2026-11-30', rank: [{ w: 'Zoé', r: 1 }, { w: 'Léa', r: 2 }], prev: { wk: '2026-11-23', rank: [{ w: 'Léa', r: 1 }, { w: 'Tom', r: 2 }, { w: 'Zoé', r: 3 }] } })); window.__wouaf.crownWatch(); }""")
    P.wait_for_timeout(2600)
    check("couronne volée (3D)", P.evaluate("!!document.querySelector('#fx3d canvas')"))
    P.wait_for_timeout(2200); hud = P.evaluate("(document.querySelector('#fx3d .fxhud') || {}).innerText || ''")
    check("« Zoé t'a piqué la couronne ! »", "Zoé t'a piqué" in hud, hud[:80]); P.screenshot(path="/tmp/v73_vole.png")
    P.wait_for_timeout(5600)
    hud = P.evaluate("(document.querySelector('#fx3d .fxhud') || {}).innerText || ''")
    P.screenshot(path="/tmp/v73_lundi.png")
    check("puis le podium du lundi (couronne de la semaine passée)", "La couronne est à toi" in hud and "2026-11-23" in (P.evaluate("localStorage.getItem('wouaf-crown-lundi')") or ""), hud[:80])
    P.wait_for_timeout(5000)
    P.evaluate("window.__OPT = { fxCouronne: false }")
    check("option éteinte : pas de 3D pour la couronne", not P.evaluate("window.__wouaf.fxCrown('prise', {})"))
    P.evaluate("window.__OPT = {}")
    # option éteinte
    P.evaluate("window.__NOCL = true; document.body.classList.add('x'); document.body.classList.remove('x')"); P.wait_for_timeout(300)
    check("option éteinte : le titre revient en haut", P.evaluate("getComputedStyle(document.querySelector('header')).display") != "none")
    P.click("#miniMap", position={"x": 60, "y": 500}); P.wait_for_timeout(500)
    check("option éteinte : toucher la carte = partir", P.locator("#chFree").is_visible())
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
