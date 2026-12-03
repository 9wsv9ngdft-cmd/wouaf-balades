"""v4.9.20 : le quartier qui s'allume : générique d'ouverture (2,8 s, toucher = passer, pas si le plan arrive tard), lumières à la vraie tombée de la nuit
(réverbères, fenêtres), surprises dans le ciel (traîneau, étoile, avion, feux, cloches, fenêtre en fête), options et aperçus du superviseur."""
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
for i in range(-8, 8):
    for j in range(-8, 8):
        la, lo = lat0 + (i + .3) * dla, lon0 + (j + .3) * dlo
        els.append({"type": "way", "tags": {"building": "yes", "building:levels": str(2 + (i * j) % 5)}, "geometry": [{"lat": la, "lon": lo}, {"lat": la, "lon": lo + .4 * dlo}, {"lat": la + .4 * dla, "lon": lo + .4 * dlo}, {"lat": la + .4 * dla, "lon": lo}, {"lat": la, "lon": lo}]})
OVER = json.dumps({"elements": els})
def over(r):
    r.fulfill(body=OVER if "building" in urllib.parse.unquote(r.request.url) else '{"elements":[]}', content_type="application/json")
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));localStorage.setItem('wouaf-acc-skip','1');"
INIT = ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'Léa'}));" + JEU + "}")
def close_sheets(P):
    for _ in range(5):
        if P.evaluate("!!(document.querySelector('#modal') && document.querySelector('#modal').classList.contains('open'))"): P.evaluate("document.querySelector('#sheetX').click()"); P.wait_for_timeout(450)
def alpha_sum(P, sel):
    return P.evaluate("""(sel) => { const c = document.querySelector(sel); if (!c || !c.width) return 0; const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let s = 0; for (let i = 3; i < d.length; i += 16) s += d[i]; return s; }""", sel)
errs = []
SHOTS = os.environ.get("SHOTS")
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT, legacy=False, cl=True)
    c.route("**/overpass-api.de/**", over)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 1200)
    # 1. 1er lancement : le plan se télécharge 6 s après → pas de générique (il arriverait trop tard)
    P.wait_for_timeout(7500); close_sheets(P)
    check("1er lancement (plan téléchargé tard) : pas de générique", P.evaluate("window.__wouaf.introState()") == "non", P.evaluate("window.__wouaf.introState()"))
    check("le plan est là (réverbères calculés)", P.evaluate("window.__wouaf.planLamps()") > 50, P.evaluate("window.__wouaf.planLamps()"))
    # 2. 2e lancement : plan lu sur le téléphone → le générique joue tout de suite, puis s'efface
    P.goto(SITE); P.wait_for_function("window.__wouaf !== undefined", timeout=15000); close_sheets(P)
    st = None
    for _ in range(20):
        st = P.evaluate("window.__wouaf.introState()")
        if st == "joue": break
        P.wait_for_timeout(100)
    check("2e lancement : le générique joue", st == "joue", st)
    P.wait_for_timeout(700)
    if SHOTS: P.screenshot(path="/tmp/v76_intro1.png")
    check("pendant le générique, le calque #miniIntro est dessiné", alpha_sum(P, "#miniIntro") > 1000)
    P.wait_for_timeout(1200)
    if SHOTS: P.screenshot(path="/tmp/v76_intro2.png")
    P.wait_for_timeout(1800)
    check("après 2,8 s : le générique est fini", P.evaluate("window.__wouaf.introState()") == "non", P.evaluate("window.__wouaf.introState()"))
    check("après 2,8 s : le calque est vidé (la vraie carte dessous)", P.evaluate("document.querySelector('#miniIntro').width") == 0)
    check("la carte est penchée (relief gardé avec)", P.evaluate("document.querySelector('#miniTilt').classList.contains('tilt')"))
    # 3. un toucher passe le générique
    P.evaluate("window.__wouaf.introPlay()"); P.wait_for_timeout(300)
    check("rejoué : il joue", P.evaluate("window.__wouaf.introState()") == "joue")
    P.evaluate("""() => { const box = document.querySelector('#miniMap'), r = box.getBoundingClientRect(); box.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 1, clientX: r.left + 30, clientY: r.top + r.height * .7, bubbles: true, pointerType: 'touch', isPrimary: true })); box.dispatchEvent(new PointerEvent('pointerup', { pointerId: 1, clientX: r.left + 30, clientY: r.top + r.height * .7, bubbles: true, pointerType: 'touch', isPrimary: true })); }""")
    P.wait_for_timeout(80)
    check("un toucher : le générique s'efface aussitôt", P.evaluate("document.querySelector('#miniIntro').classList.contains('out')") or P.evaluate("window.__wouaf.introState()") == "non")
    P.wait_for_timeout(600)
    check("un toucher : fini en moins d'une demi-seconde", P.evaluate("window.__wouaf.introState()") == "non")
    # 4. la nuit : réverbères et fenêtres sur le calque animé, rien le jour
    P.evaluate("window.__wouaf.mvHome && window.__wouaf.mvHome()"); P.wait_for_timeout(500)
    P.evaluate("window.__wouaf.setNf(0)"); P.wait_for_timeout(400); day = alpha_sum(P, "#miniFx")
    P.evaluate("window.__wouaf.setNf(1)"); P.wait_for_timeout(1200); night = alpha_sum(P, "#miniFx")
    check("la nuit : réverbères allumés sur la carte (bien plus de lumière que le jour)", night > day * 3 + 2000, [day, night])
    if SHOTS: P.screenshot(path="/tmp/v76_night.png")
    P.evaluate("window.__wouaf.setNf(.3)"); P.wait_for_timeout(500); dusk = alpha_sum(P, "#miniFx")
    check("à la tombée de la nuit : une partie seulement est allumée", day < dusk < night, [day, dusk, night])
    nf = P.evaluate("(() => { window.__wouaf.setNf(null); return window.__wouaf.nightF(); })()")
    sun = P.evaluate("window.__wouaf.planSun({ lat: 48.8566, lon: 2.3522 })")
    check("heure du coucher à Paris début décembre ≈ 16 h 55 (16,7 à 17,1)", 16.7 < sun["set"] < 17.1, sun)
    check("facteur de nuit entre 0 et 1", 0 <= nf <= 1, nf)
    # 5. le ciel
    P.evaluate("window.__wouaf.setNf(1)")
    for k in ["sleigh", "star", "plane", "fire", "bells"]:
        ok = P.evaluate(f"window.__wouaf.skyPlay('{k}')"); P.wait_for_timeout(450)
        check(f"ciel : {k} joue", ok and P.evaluate("window.__wouaf.skyCount()") > 0 and alpha_sum(P, "#miniSky") > 0, ok)
        if SHOTS and k in ("sleigh", "fire"): P.wait_for_timeout(2600 if k == "sleigh" else 1200); P.screenshot(path=f"/tmp/v76_{k}.png")
    P.wait_for_timeout(12500)
    check("ciel : tout s'efface à la fin", P.evaluate("window.__wouaf.skyCount()") == 0 and P.evaluate("document.querySelector('#miniSky').width") == 0)
    check("fenêtre en fête", P.evaluate("window.__wouaf.skyPlay('party')") and P.evaluate("window.__wouaf.partyOn()"))
    picks = P.evaluate("(() => { const s = new Set(); for (let i = 0; i < 400; i++) s.add(String(window.__wouaf.skyPick())); return [...s]; })()")
    check("le soir en décembre : surtout rien, parfois traîneau / étoile / avion / fête", "null" in picks and set(picks) <= {"null", "sleigh", "star", "plane", "party"} and "sleigh" in picks, picks)
    P.evaluate("window.__wouaf.setNf(0)")
    picks = P.evaluate("(() => { const s = new Set(); for (let i = 0; i < 200; i++) s.add(String(window.__wouaf.skyPick())); return [...s]; })()")
    check("le jour (hors Pâques) : jamais de surprise dans le ciel", picks == ["null"], picks)
    P.evaluate("window.__wouaf.setNf(null)")
    # 6. options et aperçus du superviseur
    P.evaluate("window.__wouaf.supAuth && 0")
    html = P.evaluate("(() => { const o = window.__wouaf; return document.documentElement.innerHTML.length; })()")
    has = P.evaluate("""() => { const s = document.querySelector('script:not([src])') ? [...document.scripts].map(x => x.textContent).join('') : ''; return ['fxIntro', 'fxNuit', 'skyFx'].every(k => s.includes('sw("' + k + '"')); }""")
    check("Options › 🎬 : trois interrupteurs (générique, lumières, ciel)", has)
    b.close()
    # 7. option éteinte : pas de générique
    b, c, P = new_phone(pw, errors=errs, init=INIT + "window.__OPT = Object.assign(window.__OPT || {}, { fxIntro: false });", legacy=False, cl=True)
    c.route("**/overpass-api.de/**", over)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 1200); P.wait_for_timeout(7500)
    P.goto(SITE); P.wait_for_function("window.__wouaf !== undefined", timeout=15000); P.wait_for_timeout(900)
    check("option éteinte : pas de générique", P.evaluate("window.__wouaf.introState()") == "non")
    b.close()
check("aucune erreur JavaScript", not errs, errs[:3])
print("\n" + ("TOUT EST VERT" if not FAILS else f"{len(FAILS)} ÉCHEC(S) : " + " | ".join(FAILS)))
sys.exit(1 if FAILS else 0)
