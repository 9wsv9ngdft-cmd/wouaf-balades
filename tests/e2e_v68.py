"""v4.9.9 : animations. Relief CSS de l'accueil, three.js jamais chargé au lancement, coffre / fin de balade / année en 3D, options, aperçus.
three.js : lancer d'abord tests/build-three.sh (→ /tmp/three.min.js)."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
THREE = open("/tmp/three.min.js", encoding="utf-8").read()
def INIT(who): return ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'%s'}));}" % who)
SETUP = """() => { const W = window.__wouaf, now = Date.now(), g = W.getGame();
  g.home = { lat: 48.85, lon: 2.35 };
  const tr = []; for (let k = 0; k < 5; k++){ const pts = W.fxFake(10 + k, 8, g.home); tr.push({ d: W.dayNum() - 1 - k, s: W.encPoly(pts, 5), w: 'Marguerite', t: now - 86400000 * (k + 1) }); }
  localStorage.setItem('wouaf-traces', JSON.stringify(tr)); localStorage.setItem('wouaf-jeu', JSON.stringify(g)); }"""
errs, reqs = [], []
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT("Marguerite"), legacy=False)
    c.route("**/three.min.js", lambda r: (reqs.append(r.request.url), r.fulfill(body=THREE, content_type="application/javascript")))
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 2500)
    P.evaluate(SETUP); P.reload(); P.wait_for_timeout(3000)
    check("three.js pas chargé au lancement", not reqs and not P.evaluate("!!window.THREE"), reqs)
    st = P.evaluate("({ tilt: document.querySelector('#miniTilt').classList.contains('tilt'), rel: document.querySelector('#miniMap').classList.contains('relief'), day: localStorage.getItem('wouaf-relief') })")
    check("relief : la carte néon est penchée à la 1re ouverture du jour", st["tilt"] and st["rel"] and st["day"], st)
    P.reload(); P.wait_for_timeout(2000)
    st2 = P.evaluate("({ tilt: document.querySelector('#miniTilt').classList.contains('tilt'), go: document.querySelector('#miniTilt').classList.contains('tgo') })")
    check("2e ouverture du jour : penchée tout de suite, sans animation", st2["tilt"] and not st2["go"], st2)
    P.screenshot(path="/tmp/relief.png")
    P.evaluate("window.__OPT = { fxRelief: false }; window.__wouaf.drawMiniMap();")
    check("option éteinte : carte plate", not P.evaluate("document.querySelector('#miniTilt').classList.contains('tilt')"))
    P.evaluate("window.__OPT = {}; window.__wouaf.drawMiniMap();")
    # three.js à la demande
    ok = P.evaluate("window.__wouaf.fx3dLoad()")
    check("three.js se charge à la demande", ok and len(reqs) == 1, reqs)
    played = P.evaluate("window.__wouaf.fxChest('coffre', 100, false, () => { window.__end = 1; })")
    check("coffre en 3D : démarre", played and P.evaluate("!!document.querySelector('#fx3d canvas')"))
    P.wait_for_timeout(4200)
    g = P.evaluate("({ pig: (document.querySelector('#fxPig')||{}).textContent, card: document.querySelector('#fxCard').classList.contains('show') })")
    check("les pièces arrivent dans la tirelire (+100) et la carte s'affiche", "+100" in (g["pig"] or "") and g["card"], g)
    P.screenshot(path="/tmp/coffre.png")
    P.wait_for_timeout(3000)
    check("coffre : fini tout seul, rien ne reste à l'écran", P.evaluate("!document.querySelector('#fx3d') && window.__end === 1"))
    P.evaluate("window.__OPT = { fxCoffre: false }")
    check("option coffre éteinte : pas de 3D (l'écran d'avant)", not P.evaluate("window.__wouaf.fxChest('tresor', 500, false)"))
    P.evaluate("window.__OPT = {}")
    # fin de balade : toucher = passer, puis le récap (onEnd)
    played = P.evaluate("""() => { const W = window.__wouaf, pts = W.fxFake(77, 13, W.getGame().home).map((q, i) => Object.assign(q, { t: i }));
      return W.fxWalk(pts, { m: 3400, min: 52, nc: 3, cs: 120 }, () => { window.__recap = 1; }); }""")
    P.wait_for_timeout(5500)
    check("fin de balade en 3D : le tracé puis la carte « Balade finie ! »", played and P.evaluate("document.querySelector('#fxCard').classList.contains('show')") and "Balade finie" in P.inner_text("#fx3d"))
    P.screenshot(path="/tmp/fin.png")
    P.click("#fx3d"); P.wait_for_timeout(600)
    check("toucher = passer, puis le récap", P.evaluate("window.__recap === 1 && !document.querySelector('#fx3d')"))
    check("trop peu de points : pas de 3D", not P.evaluate("window.__wouaf.fxWalk([{lat:48.85,lon:2.35}], {}, () => {})"))
    # ton année
    n = P.evaluate("window.__wouaf.fxYearWalks(new Date().getFullYear()).length")
    check("année : balades de l'année lues sur le téléphone", n >= 1, n)
    P.evaluate("window.__wouaf.fxDemo('annee')"); P.wait_for_timeout(6500)
    mo = P.evaluate("(document.querySelector('#fxMo')||{}).textContent")
    check("aperçu « Ton année » : les mois défilent", mo and mo != "janvier", mo)
    P.screenshot(path="/tmp/annee.png")
    P.click("#fx3d"); P.wait_for_timeout(900)
    check("à la fin d'un aperçu, retour à la fiche des surprises", "Les surprises" in P.inner_text("#sheet"), P.inner_text("#sheet")[:60])
    check("11 boutons d'aperçu (6 + quartier, rue mystère, 3 couronnes)", P.evaluate("document.querySelectorAll('#sheet [data-fx]').length") == 11)
    P.evaluate("window.__wouaf.sheetOptions()"); P.wait_for_timeout(400)
    check("Options : 4 interrupteurs 🎬", P.evaluate("['fxRelief','fxFin','fxCoffre','fxAnnee'].every(k => document.querySelector('#sheet [data-o=' + k + ']'))"))
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
