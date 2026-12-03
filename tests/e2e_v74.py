"""v4.9.16 + 4.9.17 : carte libre sans sauts (redressement doux, pas de redessin pendant le geste, pas de glissement au lâcher), bandeau un peu plus bas, guirlande ; Avent dans le bandeau, plus de « % des rues », bouton Trésors + animation sur la carte, rues pas faites en traits Tron (calque fixe + traînées)."""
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
FAR = []
def over(r):
    u = urllib.parse.unquote(r.request.url)
    if "around:1100" in u and "[highway]" in u and "building" not in u:   # rues autour d'un trésor lointain (4.9.18)
        la, lo = map(float, u.split("around:1100,")[1].split(")")[0].split(",")); FAR.append((la, lo))
        w = [{"type": "way", "tags": {"highway": "residential"}, "geometry": [{"lat": la + i * dla, "lon": lo + j * dlo} for j in range(-7, 8)]} for i in range(-7, 8)]
        w += [{"type": "way", "tags": {"highway": "residential"}, "geometry": [{"lat": la + j * dla, "lon": lo + i * dlo} for j in range(-7, 8)]} for i in range(-7, 8)]
        return r.fulfill(body=json.dumps({"elements": w}), content_type="application/json")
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
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 1500)
    P.evaluate("""() => { const W = window.__wouaf, a = [], b2 = []; for (let k = -6; k <= 6; k++) a.push({ lat: 48.8566, lon: 2.3522 + k * 0.00137 });
      for (let k = -6; k <= 6; k++) b2.push({ lat: 48.8566 + k * 0.0009, lon: 2.3522 + 3 * 0.00137 });
      localStorage.setItem('wouaf-traces', JSON.stringify([{ d: W.dayNum() - 40, s: W.encPoly(b2, 5), w: 'Léa', t: Date.now() - 40 * 864e5 }, { d: W.dayNum() - 3, s: W.encPoly(a, 5), w: 'Léa', t: Date.now() - 3 * 864e5 }]));
      const g = W.getGame(); for (let k = -6; k <= 6; k++){ g.seen[W.cellOf ? W.cellOf(a[k + 6]) : ''] = W.dayNum() - 3; } }""")
    P.wait_for_timeout(6800)
    for _ in range(5):
        if P.evaluate("!!(document.querySelector('#modal') && document.querySelector('#modal').classList.contains('open'))"): P.evaluate("document.querySelector('#sheetX').click()"); P.wait_for_timeout(500)
    P.evaluate("window.__wouaf.drawMiniMap()"); P.wait_for_timeout(400)
    P.evaluate("window.__wouaf.mvHome()"); P.wait_for_timeout(500)
    EV = """(t, id, x, y) => { const box = document.querySelector('#miniMap'); box.dispatchEvent(new PointerEvent(t, { pointerId: id, clientX: x, clientY: y, bubbles: true, pointerType: 'touch', isPrimary: id === 1 })); }"""
    def ev(t, id, x, y): P.evaluate("([t, id, x, y]) => (" + EV + ")(t, id, x, y)", [t, id, x, y])
    r = P.evaluate("(() => { const r = document.querySelector('#miniMap').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height * .6]; })()")
    X, Y = r
    T = "getComputedStyle(document.querySelector('#miniTilt')).transform"
    # 1. arrivée en 3D
    check("arrivée : la carte est penchée (3D)", P.evaluate("document.querySelector('#miniTilt').classList.contains('tilt')"))
    tr0 = P.evaluate(T); check("arrivée : transformation 3D réelle", tr0 != "none", tr0)
    # 2. 1er toucher : elle se pose à plat EN DOUCEUR, le geste attend
    ev("pointerdown", 1, X, Y); P.wait_for_timeout(120)
    st = P.evaluate("({ free: document.querySelector('#miniMap').classList.contains('free'), gest: document.querySelector('#miniMap').classList.contains('gest'), t: " + T + " })")
    check("1er toucher : elle commence à se redresser (free, pas encore gest)", st["free"] and not st["gest"], st)
    check("1er toucher : transition en cours (ni penchée à fond ni plate)", st["t"] not in ("none", tr0), st["t"])
    ev("pointermove", 1, X - 40, Y - 10); P.wait_for_timeout(30)
    check("pendant le redressement, la carte ne bouge pas encore", P.evaluate("document.querySelector('#miniTilt').style.transform") == "" and P.evaluate("window.__wouaf.getMv().dx") == 0)
    P.wait_for_timeout(400)
    st = P.evaluate("({ gest: document.querySelector('#miniMap').classList.contains('gest'), t: " + T + " })")
    check("après 0,4 s : à plat, le geste est prêt", st["gest"] and st["t"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), st)
    # 3. glisser (sans saut au début), redessin pendant le geste, lâcher sans glissement
    ev("pointermove", 1, X - 40, Y - 10); ev("pointermove", 1, X - 80, Y - 30); P.wait_for_timeout(30)
    inl = P.evaluate("document.querySelector('#miniTilt').style.transform")
    check("glisser : la carte suit le doigt", "translate(" in inl, inl)
    org0 = P.evaluate("document.querySelector('#miniTilt').style.transformOrigin")
    P.evaluate("window.__wouaf.drawMiniMap()"); P.wait_for_timeout(30)
    org1 = P.evaluate("document.querySelector('#miniTilt').style.transformOrigin"); inl1 = P.evaluate("document.querySelector('#miniTilt').style.transform")
    check("un redessin pendant le geste ne recentre plus la carte", org0 == org1 and inl1 == inl, [org0, org1, inl, inl1])
    ev("pointerup", 1, X - 80, Y - 30)
    a = P.evaluate("({ inline: document.querySelector('#miniTilt').style.transform, t: " + T + ", l: document.querySelector('#miniCv').getBoundingClientRect().left })")
    P.wait_for_timeout(60)
    b2 = P.evaluate("({ t: " + T + ", l: document.querySelector('#miniCv').getBoundingClientRect().left })")
    P.wait_for_timeout(500)
    c2 = P.evaluate("({ t: " + T + ", l: document.querySelector('#miniCv').getBoundingClientRect().left, gest: document.querySelector('#miniMap').classList.contains('gest') })")
    check("lâcher : plus de décalage en ligne, à plat tout de suite", a["inline"] == "" and a["t"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), a)
    check("lâcher : la carte ne glisse pas (même place à 0 ms, 60 ms et 0,5 s)", abs(a["l"] - b2["l"]) < .6 and abs(a["l"] - c2["l"]) < .6, [a["l"], b2["l"], c2["l"]])
    check("lâcher : les transitions reviennent (gest retiré)", not c2["gest"], c2)
    mv = P.evaluate("window.__wouaf.getMv()"); check("le déplacement est gardé", abs(mv["dx"]) > 20, mv)
    # 4. pincer à deux doigts après le redressement : pas de saut
    P.evaluate("window.__wouaf.mvHome()"); P.wait_for_timeout(500)
    P.evaluate("document.querySelector('#miniMap').classList.add('free')")
    ev("pointerdown", 1, X - 30, Y); ev("pointerdown", 2, X + 30, Y)
    for k in range(1, 7): ev("pointermove", 1, X - 30 - k * 10, Y); ev("pointermove", 2, X + 30 + k * 10, Y)
    s_in = P.evaluate("document.querySelector('#miniTilt').style.transform"); P.evaluate("window.__wouaf.drawMiniMap()")
    check("pincer : un redessin ne casse pas le geste", P.evaluate("document.querySelector('#miniTilt').style.transform") == s_in and "scale(" in s_in, s_in)
    ev("pointerup", 1, X - 90, Y); ev("pointerup", 2, X + 90, Y); P.wait_for_timeout(100)
    check("pincer : zoom gardé après le lâcher", P.evaluate("window.__wouaf.getMv().z") > 2, P.evaluate("window.__wouaf.getMv().z"))
    # 5. bandeau un peu plus bas, coins, guirlande
    P.evaluate("window.__wouaf.mvHome()"); P.evaluate("document.documentElement.classList.add('xmas')"); P.wait_for_timeout(300)
    g = P.evaluate("""(() => { const q = s => document.querySelector(s), r = e => e.getBoundingClientRect(), t = r(q('#g1Top')), gl = q('.g1gar');
      return { top: t.top, bot: t.bottom, gar: gl && gl.offsetParent ? [r(gl).top, r(gl).bottom, r(gl).width] : null, leg: r(q('#legBtn')).top, ev: r(q('#evCorner')).top }; })()""")
    check("bandeau Roxy : 8 px plus bas qu'avant (14 → 22)", 20 <= g["top"] <= 24, g)
    check("légende et Avent ~15 px sous le bandeau", 13 <= g["leg"] - g["bot"] <= 17 and 13 <= g["ev"] - g["bot"] <= 17, g)
    check("guirlande visible sous le bandeau en décembre", g["gar"] is not None and g["gar"][1] > g["bot"] and g["gar"][2] > 200, g)
    P.evaluate("document.documentElement.classList.remove('xmas')"); P.wait_for_timeout(100)
    check("hors décembre : pas de guirlande", P.evaluate("!document.querySelector('.g1gar').offsetParent"))
    P.screenshot(path="/tmp/v74_home.png")

    # ---- 4.9.17 : Avent dans le bandeau, plus de %, bouton Trésors, Tron
    P.evaluate("window.__wouaf.mvHome()"); P.wait_for_timeout(600)
    P.evaluate("""() => { localStorage.setItem('wouaf-silver', JSON.stringify({ id: 'sv1', lat: 48.8566 - 0.0035, lon: 2.3522 - 0.003, at: Date.now() })); window.__wouaf.renderHome(); window.__wouaf.drawMiniMap(); }""")
    P.wait_for_timeout(600)
    av = P.evaluate("(() => { const e = document.querySelector('#evDeco'), b = document.querySelector('#g1Top').getBoundingClientRect(), r = e.getBoundingClientRect(); return { par: e.parentNode.id, txt: e.textContent, inside: r.left >= b.left && r.right <= b.right && r.top >= b.top - 1 && r.bottom <= b.bottom + 1, w: r.width, h: r.height }; })()")
    check("🎄 Avent dans le bandeau du haut (icône seule)", av["par"] == "g1Top" and "🎄" in av["txt"] and "Avent" not in av["txt"] and av["inside"] and av["w"] >= 38, av)
    check("Avent après la tirelire et la coupe", P.evaluate("(() => { const k = [...document.querySelector('#g1Top').children].map(e => e.id); return k.indexOf('g1Purse') < k.indexOf('g1Rank') && k.indexOf('g1Rank') < k.indexOf('evDeco'); })()"))
    check("plus de « % des rues » sur la carte", P.inner_text("#miniPct") == "" and not P.evaluate("document.querySelector('#miniPct').offsetParent"))
    check("la légende ne bouge pas (coin haut droit)", P.evaluate("(() => { const b = document.querySelector('#legBtn').getBoundingClientRect(); return b.right > innerWidth - 20 && b.top < 120; })()"))
    lb = P.evaluate("(() => { const b = document.querySelector('#lotBtn'), r = b.getBoundingClientRect(); return { vis: !!b.offsetParent, txt: b.innerText.replace(/\\s+/g, ' '), l: r.left, t: r.top, ll: !!document.querySelector('#lotLine').offsetParent }; })()")
    check("un seul bouton « Trésors » (2 trésors dedans) en haut à gauche", lb["vis"] and "Trésors" in lb["txt"] and lb["txt"].strip().endswith("2") and lb["l"] < 30 and lb["t"] < 140, lb)
    check("plus de lignes « trésor par là » en bas", not lb["ll"])
    # v4.9.18 : le bouton ouvre un choix, la carte va au nuage choisi et le centre
    OPEN = "(() => { const m = document.querySelector('#lotMenu'); return !!m && !m.hidden; })()"
    CEN = """(() => { const g = document.querySelector('#lotGlow'), l = document.querySelector('#lotLab'), bk = document.querySelector('#lotBack'), m = window.__wouaf.getMv();
      if (!g || g.hidden) return null; const r = g.getBoundingClientRect(), lr = l.getBoundingClientRect(), br = bk.getBoundingClientRect(), t = document.querySelector('#g1Top').getBoundingClientRect(), tb = document.querySelector('#tabbar').getBoundingClientRect(), h = document.querySelector('#hierMap');
      return { cls: g.className, x: r.left + r.width / 2, y: r.top + r.height / 2, mid: (t.bottom + tb.top) / 2, w: innerWidth, lab: l.textContent, labOk: !l.hidden && lr.left >= 0 && lr.right <= innerWidth && lr.bottom < br.top, back: !bk.hidden && br.bottom <= tb.top, hier: !!h.offsetParent, tr: document.querySelector('#miniTilt').style.transform, dx: m.dx, dy: m.dy, menu: !document.querySelector('#lotMenu').hidden }; })()"""
    P.click("#lotBtn"); P.wait_for_timeout(300)
    mn = P.evaluate("[...document.querySelectorAll('#lotMenu button')].map(b => ({ t: b.innerText.replace(/\\s+/g, ' '), off: b.disabled, h: b.getBoundingClientRect().height }))")
    check("le bouton Trésors ouvre un choix à deux lignes", P.evaluate(OPEN) and len(mn) == 2 and "Trésor de la semaine" in mn[0]["t"] and "Cadeau argenté" in mn[1]["t"] and not mn[0]["off"] and not mn[1]["off"] and min(x["h"] for x in mn) >= 44, mn)
    check("rien ne bouge tant qu'on n'a pas choisi", P.evaluate("window.__wouaf.getMv().dx") == 0)
    P.screenshot(path="/tmp/v75_menu.png")
    P.click("#lotBtn"); P.wait_for_timeout(200)
    check("2e toucher du bouton : le choix se referme", not P.evaluate(OPEN))
    for k, nom, shot in (("gold", "Trésor", "/tmp/v75_gold.png"), ("silver", "Cadeau argenté", "/tmp/v75_silver.png")):
        P.click("#lotBtn"); P.wait_for_timeout(200); P.click("#lotMenu button[data-go=%s]" % k); P.wait_for_timeout(2200)
        c1 = P.evaluate(CEN)
        check(nom + " : le nuage choisi est allumé, menu fermé", c1 and k in c1["cls"] and " on" in c1["cls"] and not c1["menu"] and nom in c1["lab"], c1)
        check(nom + " : centré à l'écran", c1 and abs(c1["x"] - c1["w"] / 2) < 8 and abs(c1["y"] - c1["mid"]) < 60, c1)
        check(nom + " : étiquette et « Retour maison » visibles, mini-carte Hier cachée", c1 and c1["labOk"] and c1["back"] and not c1["hier"], c1)
        check(nom + " : aucun décalage laissé", c1 and c1["tr"] == "", c1)
        P.screenshot(path=shot)
        P.wait_for_timeout(3000)
        c2 = P.evaluate(CEN); check(nom + " : la carte reste là", c2 and abs(c2["x"] - c1["x"]) < 2 and abs(c2["y"] - c1["y"]) < 2, c2)
    # on bouge autour du trésor : pas de saut vers la maison, la lueur suit
    d0 = P.evaluate(CEN)
    ev("pointerdown", 1, X, Y); ev("pointermove", 1, X + 20, Y + 10); ev("pointermove", 1, X + 40, Y + 20); ev("pointerup", 1, X + 40, Y + 20); P.wait_for_timeout(500)
    d1 = P.evaluate(CEN)
    check("glisser autour du trésor : la lueur suit, pas de saut", d1 and 25 < d1["x"] - d0["x"] < 55 and 8 < d1["y"] - d0["y"] < 32, [d0, d1])
    HOME = "({ mv: window.__wouaf.getMv(), glow: !!(document.querySelector('#lotGlow') && !document.querySelector('#lotGlow').hidden), back: !document.querySelector('#lotBack').hidden, lab: !document.querySelector('#lotLab').hidden, hier: !!document.querySelector('#hierMap').offsetParent, free: document.querySelector('#miniMap').classList.contains('free'), tr: document.querySelector('#miniTilt').style.transform, op: document.querySelector('#miniTilt').style.opacity })"
    def athome(h): return h["mv"]["dx"] == 0 and h["mv"]["dy"] == 0 and h["mv"]["z"] == 1 and not h["glow"] and not h["back"] and not h["lab"] and h["hier"] and not h["free"] and h["tr"] == "" and h["op"] == ""
    P.click("#lotBack"); P.wait_for_timeout(600); h = P.evaluate(HOME); check("« Retour maison » : tout revient, carte repenchée", athome(h), h)
    # retour pendant le voyage, et toucher pendant le voyage
    for wait in (150, 700):
        P.click("#lotBtn"); P.wait_for_timeout(150); P.click("#lotMenu button[data-go=gold]"); P.wait_for_timeout(wait); P.evaluate("window.__wouaf.mvHome()"); P.wait_for_timeout(1500)
        h = P.evaluate(HOME); check("retour pendant le voyage (%d ms) : rien de laissé" % wait, athome(h), h)
    P.click("#lotBtn"); P.wait_for_timeout(150); P.click("#lotMenu button[data-go=silver]"); P.wait_for_timeout(200)
    ev("pointerdown", 1, X, Y); ev("pointerup", 1, X, Y); P.wait_for_timeout(500)
    c3 = P.evaluate(CEN); check("un doigt pendant le voyage : on arrive tout de suite", c3 and abs(c3["x"] - c3["w"] / 2) < 8 and c3["tr"] == "", c3)
    P.click("#lotLab"); P.wait_for_timeout(700)
    check("toucher l'étiquette ouvre la fiche", P.evaluate("document.querySelector('#modal').classList.contains('open') && /argent/i.test(document.querySelector('#sheet').innerText)"))
    P.evaluate("document.querySelector('#sheetX').click()"); P.wait_for_timeout(600)
    # plus de cadeau argenté : ligne grisée
    P.evaluate("() => { localStorage.removeItem('wouaf-silver'); window.__wouaf.renderHome(); window.__wouaf.mvHome(); }"); P.wait_for_timeout(600)
    P.click("#lotBtn"); P.wait_for_timeout(200)
    mn = P.evaluate("[...document.querySelectorAll('#lotMenu button')].map(b => ({ t: b.innerText.replace(/\\s+/g, ' '), off: b.disabled }))")
    check("sans cadeau : sa ligne est grisée", len(mn) == 2 and not mn[0]["off"] and mn[1]["off"] and "Pas de cadeau" in mn[1]["t"], mn)
    ev("pointerdown", 1, X, Y); ev("pointerup", 1, X, Y); P.wait_for_timeout(200)
    check("toucher la carte referme le choix", not P.evaluate(OPEN))
    # trésor lointain (1,6 km) : bien centré quand même
    P.evaluate("""() => { const W = window.__wouaf; localStorage.setItem('wouaf-silver', JSON.stringify({ id: 'sv2', lat: 48.8566 + 0.0120, lon: 2.3522 + 0.0145, at: Date.now() })); W.renderHome(); W.mvHome(); }"""); P.wait_for_timeout(600)
    P.click("#lotBtn"); P.wait_for_timeout(200); P.click("#lotMenu button[data-go=silver]"); P.wait_for_timeout(2200)
    c4 = P.evaluate(CEN); check("cadeau à 1,7 km : centré aussi (au-delà de l'ancienne limite)", c4 and abs(c4["x"] - c4["w"] / 2) < 8 and abs(c4["y"] - c4["mid"]) < 60 and (c4["dx"] ** 2 + c4["dy"] ** 2) ** .5 > 1300, c4)
    check("trésor au-delà du plan : les rues autour de lui sont chargées", len(FAR) >= 1, FAR)
    n0 = len(FAR)
    px = P.evaluate("""(() => { const cv = document.querySelector('#miniCv'), g = document.querySelector('#lotGlow').getBoundingClientRect(), r = cv.getBoundingClientRect(), k = cv.width / r.width; const cols = new Set(); const x = g.left + g.width / 2 + 130, y = g.top + g.height / 2 - 150;
      for (let i = 0; i < 120; i++){ const d = cv.getContext('2d').getImageData((x - r.left + (i % 12) * 5 - 60) * k, (y - r.top + Math.floor(i / 12) * 6) * k, 1, 1).data; cols.add(d[0] + ',' + d[1] + ',' + d[2]); } return cols.size; })()""")
    check("autour du trésor lointain : des rues sont dessinées (pas un vide)", px > 1, px)
    P.evaluate("window.__wouaf.mvHome()"); P.wait_for_timeout(400); P.click("#lotBtn"); P.wait_for_timeout(200); P.click("#lotMenu button[data-go=silver]"); P.wait_for_timeout(2200)
    check("même trésor revu : pas de 2e téléchargement", len(FAR) == n0, FAR)
    P.screenshot(path="/tmp/v75_far.png")
    P.emulate_media(color_scheme="dark"); P.evaluate("window.__wouaf.drawMiniMap()"); P.wait_for_timeout(600); P.screenshot(path="/tmp/v75_far_dark.png")
    P.click("#lotBtn"); P.wait_for_timeout(200); P.screenshot(path="/tmp/v75_menu_dark.png")
    P.evaluate("window.__wouaf.mvHome()"); P.wait_for_timeout(600)
    # traits Tron
    P.emulate_media(color_scheme="dark"); P.evaluate("window.__wouaf.mvHome(); window.__wouaf.drawMiniMap()"); P.wait_for_timeout(3500)
    tr = P.evaluate("""(() => { const cv = document.querySelector('#miniTron'), fx = document.querySelector('#miniFx');
      const px = c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0, mx = 0; for (let i = 3; i < d.length; i += 4 * 7){ if (d[i] > 8){ n++; if (d[i] > mx) mx = d[i]; } } return [n, mx]; };
      const r = { width: parseFloat(fx.style.width) || fx.width };
      return { tron: cv.width, tronPx: px(cv), anim: getComputedStyle(cv).animationName, fxW: fx.width, fxCss: Math.round(r.width), fxPx: px(fx) }; })()""")
    check("calque Tron : rues pas faites dessinées une seule fois, fixes", tr["tron"] > 0 and tr["tronPx"][0] > 200 and tr["anim"] == "tronBreath", tr)
    check("calque animé léger (dpr 1, plus de flou lourd)", tr["fxW"] == tr["fxCss"], tr)
    check("des traînées de lumière sur la carte", tr["fxPx"][0] > 0, tr)
    P.screenshot(path="/tmp/v75_tron_dark.png")
    P.emulate_media(color_scheme="light"); P.evaluate("window.__wouaf.drawMiniMap()"); P.wait_for_timeout(900)
    lt = P.evaluate("(() => { const cv = document.querySelector('#miniTron'); const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let n = 0; for (let i = 3; i < d.length; i += 28) if (d[i] > 8) n++; return n; })()")
    check("mode clair : les traits restent visibles (bleu foncé)", lt > 200, lt)
    P.screenshot(path="/tmp/v75_tron_light.png")
    P.emulate_media(color_scheme="dark")
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
