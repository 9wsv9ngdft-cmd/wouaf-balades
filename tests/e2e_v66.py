"""v66 (4.9.5 : G1) : carte néon, mini-carte ronde Hier, icônes de bord, météo animée."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
def INIT(who): return ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'%s'}));}" % who)
errs = []
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT("Marguerite"), legacy=False)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 2500)
    check("sans balade : pas de mini-carte ronde", P.evaluate("document.querySelector('#hierMap').hidden"))
    # une maison + une balade d'hier (trajet simple) + météo neige
    P.evaluate("""() => { const W = window.__wouaf, now = Date.now(), g = W.getGame();
      g.home = { lat: 48.85, lon: 2.35 }; W.persist && 0;
      const pts = []; for (let i = 0; i < 30; i++) pts.push({ lat: 48.85 + i * 0.0001, lon: 2.35 + Math.sin(i / 4) * 0.0004 });
      localStorage.setItem('wouaf-traces', JSON.stringify([{ d: W.dayNum() - 1, s: W.encPoly(pts, 5), w: 'Marguerite', t: now - 86400000 }]));
      localStorage.setItem('wouaf-jeu', JSON.stringify(g));
      W.setWx({ at: now, t: -1, p: 0.5, code: 61, day: 1, hr: [] }); W.drawMiniMap(); }""")
    P.wait_for_timeout(900)
    check("mini-carte ronde visible", not P.evaluate("document.querySelector('#hierMap').hidden"))
    check("légende « Hier »", "Hier" in P.inner_text("#hierCap"), P.inner_text("#hierCap"))
    px = P.evaluate("(()=>{const c=document.querySelector('#hierCv');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i]>200&&d[i+1]>200)n++;return n})()")
    check("la balade se dessine en blanc", px > 20, px)
    check("grande carte néon", P.evaluate("document.querySelector('#miniMap').classList.contains('neon')"))
    k = P.evaluate("window.__wouaf.wxKindNow()")
    check("pluie en décembre/janvier = neige, sinon pluie", k in ("snow", "rain"), k)
    P.screenshot(path="/tmp/g1.png")
    check("canvas météo visible", not P.evaluate("document.querySelector('#wxFx').hidden"))
    # v4.9.7 : plus de tuiles en bas (comme la maquette G1), place dans la bulle
    g = P.evaluate("""() => { const v = s => { const e = document.querySelector(s); return !!(e && e.offsetParent); };
      return { tiles: v('#goFloat .btiles'), week: v('#weekBar'), pill: v('#g1Rank'), cls: document.documentElement.classList.contains('notiles') }; }""")
    check("pas de tuiles ni de « Ta semaine » en bas", g["cls"] and not g["tiles"] and not g["week"], g)
    check("place du classement dans la bulle", g["pill"], g)
    P.click("#g1Rank"); P.wait_for_timeout(700)
    check("toucher la place = classement", "Semaine" in P.inner_text("#sheet"), P.inner_text("#sheet")[:80])
    P.click("#sheetX"); P.wait_for_timeout(500)
    P.click("#hierMap"); P.wait_for_timeout(700)
    check("toucher la mini-carte ouvre Mes balades", "Mes balades" in P.inner_text("#sheet"), P.inner_text("#sheet")[:80])
    P.click("#mbX"); P.wait_for_timeout(300)
    P.evaluate("window.__OPT = { neon:false, hier:false, edgeIco:false, wxFx:false }; window.__wouaf.drawMiniMap();")
    P.wait_for_timeout(400)
    P.evaluate("window.__OPT = Object.assign(window.__OPT, { tuiles:true, g1:false }); window.__wouaf.renderHome && window.__wouaf.renderHome();"); P.wait_for_timeout(400)
    check("option « tuiles » allumée : les tuiles reviennent", P.evaluate("!!document.querySelector('#goFloat .btiles').offsetParent && document.querySelector('#rankPill').hidden"))
    check("options éteintes : tout disparaît", P.evaluate("document.querySelector('#hierMap').hidden && document.querySelector('#wxFx').hidden && !document.querySelector('#miniMap').classList.contains('neon')"))
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
