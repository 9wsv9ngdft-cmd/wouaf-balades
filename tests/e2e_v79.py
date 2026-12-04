"""v4.9.23 : 📲 carte NFC par le serveur. L'iPhone jette le « #go » du lien webapp:// : le raccourci appelle /badge, l'app ouvre
sur l'accueil et prend le badge (/badge-take) → la balade part ; rebadge (app revenue au premier plan) → elle se termine ; un seul téléphone le prend."""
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
with sync_playwright() as pw:
    errs = []
    b, c, p = new_phone(pw, errors=errs, init=INIT("Léa"), legacy=False, cl=True)
    open_app(p, 3500)
    check("sans badge : l'app s'ouvre sur l'accueil, pas de balade", not p.evaluate("!!__wouaf.state.walk"))
    st, _ = local_api("GET", "/badge")
    check("le raccourci prévient le serveur (GET /badge)", st == 200)
    open_app(p, 4000)   # l'iPhone ouvre l'app SANS #go
    check("ouverte juste après le badge, sans #go : la balade part", p.evaluate("!!__wouaf.state.walk") and p.evaluate("location.hash") == "")
    b2, c2, q = new_phone(pw, errors=errs, init=INIT("Zoé"), legacy=False, cl=True)
    open_app(q, 3500)
    check("un autre téléphone ouvert juste après : rien (badge déjà pris)", not q.evaluate("!!__wouaf.state.walk"))
    # retour : badge, puis l'app revient au premier plan
    p.evaluate("__wouaf.setT0(Date.now() - 25*60000)")
    local_api("GET", "/badge")
    p.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false}); document.dispatchEvent(new Event('visibilitychange'))")
    p.wait_for_timeout(2500)
    txt = p.evaluate(f"{modal} ? document.querySelector('#sheet').innerText : ''")
    check("rebadge, app revenue au premier plan : la balade se termine", not p.evaluate("!!__wouaf.state.walk") or "bouger" in txt, txt[:120])
    if p.evaluate(modal): p.evaluate("document.querySelector('#sheetX') && document.querySelector('#sheetX').click()")
    # tuto : deux liens
    q.evaluate("__wouaf.sheetShortcut()"); q.wait_for_timeout(300)
    t = q.evaluate("document.querySelector('#sheet').innerHTML")
    check("tuto : « Obtenir le contenu de l'URL » puis « Ouvrir les URL », deux boutons", "Obtenir le contenu de l'URL" in t and "nfcCopyB" in t and "nfcCopy\"" in t)
    check("pas d'erreur JS", not errs, errs[:3])
print("FAILS", FAILS); sys.exit(1 if FAILS else 0)
