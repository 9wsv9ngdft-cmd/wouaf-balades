"""v4.9.24 : relecture. Carnet et chemins relus seulement s'ils ont changé ; badge reçu loin de la maison = la balade continue."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));"
def INIT(w): return ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'%s'}));" % w + JEU + "}")
modal = "document.querySelector('#modal').classList.contains('open')"
fix = lambda P, la, lo: P.evaluate("([la, lo]) => __wouaf.onFix({ coords: { latitude: la, longitude: lo, accuracy: 8 } })", [la, lo])
with sync_playwright() as pw:
    errs = []
    b, c, P = new_phone(pw, errors=errs, init=INIT("Léa"), legacy=False, cl=True)
    open_app(P, 3500)
    # 1) carnet et chemins : mémorisés, mais toujours à jour
    r = P.evaluate("""() => { const W = __wouaf, a = W.getLog(); a.push({ id: 1 }); const b = W.getLog();
      localStorage.setItem('wouaf-carnet', JSON.stringify([{ id: 7, date: new Date().toISOString(), min: 25, m: 1500 }])); const c = W.getLog();
      localStorage.removeItem('wouaf-carnet'); const d = W.getLog();
      localStorage.setItem('wouaf-traces', '{"pas":"une liste"}'); const e = W.getTraces(); localStorage.removeItem('wouaf-traces');
      return [a.length, b.length, c.length && c[0].id, d.length, Array.isArray(e) && e.length]; }""")
    check("carnet : modifier la liste rendue ne change pas la suivante", r[0] == 1 and r[1] == 0, r)
    check("carnet : relu dès qu'il change (écrit, effacé)", r[2] == 7 and r[3] == 0, r)
    check("chemins abîmés : liste vide, pas de plantage", r[4] == 0, r)
    # 2) badge reçu loin de la maison : la balade continue ; près de la maison : elle se termine
    P.evaluate("__wouaf.nfcAct()"); P.wait_for_timeout(800)
    check("badge : la balade part", P.evaluate("!!__wouaf.state.walk"))
    P.evaluate("__wouaf.setT0(Date.now() - 30*60000)")
    fix(P, 48.8566, 2.3522); fix(P, 48.8656, 2.3522)   # 1 km au nord
    P.evaluate("__wouaf.nfcAct(true)"); P.wait_for_timeout(700)
    check("badge reçu par le serveur, loin de la maison : la balade continue", P.evaluate("!!__wouaf.state.walk"))
    check("… et un message le dit", "loin de la maison" in P.evaluate("document.body.innerText"))
    P.evaluate("__wouaf.nfcAct()"); P.wait_for_timeout(1200)
    ended = not P.evaluate("!!__wouaf.state.walk") or P.evaluate(modal)
    check("lien #go (badge sur ce téléphone) loin de la maison : il termine comme avant", ended)
    if P.evaluate("!!__wouaf.state.walk"):
        P.evaluate("document.querySelector('#sheetX') && document.querySelector('#sheetX').click()")
    b.close()
    b, c, P = new_phone(pw, errors=errs, init=INIT("Zoé"), legacy=False, cl=True)
    open_app(P, 3500)
    P.evaluate("__wouaf.nfcAct()"); P.wait_for_timeout(800)
    P.evaluate("__wouaf.setT0(Date.now() - 30*60000)")
    fix(P, 48.8566, 2.3522); fix(P, 48.8600, 2.3522); fix(P, 48.8567, 2.3523)   # revenue devant la maison
    P.evaluate("__wouaf.nfcAct(true)"); P.wait_for_timeout(1500)
    txt = P.evaluate(f"{modal} ? document.querySelector('#sheet').innerText : ''")
    check("badge reçu par le serveur, à la maison : la balade se termine", not P.evaluate("!!__wouaf.state.walk") or "bouger" in txt, txt[:120])
    check("pas d'erreur JS", not errs, errs[:3]); b.close()
print("FAILS", FAILS); sys.exit(1 if FAILS else 0)
