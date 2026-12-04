"""v4.9.22 : 📲 une carte NFC pour partir ET rentrer (lien #go), plus de fin automatique devant la maison (rappel à 5 min, arrêt à 10 min
coupé à l'arrivée), parade « balade déjà terminée », pastille « Propose-moi » des 3 premières minutes, tuto de la carte NFC."""
import sys, os, json, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));"
INIT = ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'Léa'}));" + JEU + "}")
GEO = """(() => { const g = navigator.geolocation, pos = () => ({ coords: { latitude: 48.8566, longitude: 2.3522, accuracy: 8 }, timestamp: Date.now() });
  Object.defineProperty(g, 'watchPosition', { value: (s) => 1 });
  Object.defineProperty(g, 'clearWatch', { value: () => {} });
  Object.defineProperty(g, 'getCurrentPosition', { value: (s) => setTimeout(() => s(pos()), 50) }); })();"""
errs = []
def fix(P, dlat, dlon, acc=8):
    P.evaluate("([a, b, c]) => window.__wouaf.onFix({ coords: { latitude: 48.8566 + a, longitude: 2.3522 + b, accuracy: c }, timestamp: Date.now() })", [dlat, dlon, acc])
def closeAll(P):
    for _ in range(6):
        if not P.evaluate("document.querySelector('#modal').classList.contains('open')"): return
        P.evaluate("(document.querySelector('#closeRecap') || document.querySelector('#sheetX')).click()"); P.wait_for_timeout(450)
def walkOut(P):   # un aller de ~500 m puis retour devant la maison
    fix(P, 0, 0)
    for k in range(1, 9): fix(P, 0, k * 0.0009)
    for k in range(8, -1, -1): fix(P, 0.0002, k * 0.0009)
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT + GEO, legacy=False)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 1500); closeAll(P)
    # ---------- départ par la carte ----------
    P.evaluate("location.hash = '#go'"); P.wait_for_timeout(1200)
    check("badge : la balade démarre", P.evaluate("!!window.__wouaf.state.walk"))
    check("pastille « Propose-moi un parcours » au départ", P.evaluate("!document.querySelector('#wProp').hidden"))
    P.screenshot(path="/tmp/v78_depart.png")
    P.evaluate("location.hash = ''"); P.wait_for_timeout(100)
    P.evaluate("location.hash = '#go'"); P.wait_for_timeout(800)
    check("re-badge dans les 2 premières minutes : la balade continue", P.evaluate("!!window.__wouaf.state.walk") and "Badge la carte en rentrant" in P.evaluate("document.body.innerText"))
    P.evaluate("window.__wouaf.setT0(Date.now() - 4 * 60000); window.__wouaf.propPill()")
    check("après 3 min : plus de pastille", P.evaluate("document.querySelector('#wProp').hidden"))
    # ---------- retour par la carte ----------
    P.evaluate("window.__wouaf.setT0(Date.now() - 25 * 60000)")
    walkOut(P)
    check("devant la maison : plus de fin automatique (pas de compte à rebours)", P.evaluate("!!window.__wouaf.state.walk") and "Fin de la balade dans" not in P.evaluate("document.body.innerText"))
    check("arrivée notée", P.evaluate("!!window.__wouaf.getHomeAt()"))
    P.evaluate("location.hash = ''"); P.wait_for_timeout(100)
    P.evaluate("location.hash = '#go'"); P.wait_for_timeout(1500)
    check("badge au retour : la balade se termine", not P.evaluate("!!window.__wouaf.state.walk"))
    check("récap affiché", "Bravo" in P.inner_text("#sheet"), P.inner_text("#sheet")[:120])
    P.evaluate("location.hash = ''"); P.wait_for_timeout(100)
    P.evaluate("location.hash = '#go'"); P.wait_for_timeout(800)
    check("re-badge, récap ouvert : rien ne repart", not P.evaluate("!!window.__wouaf.state.walk") and "déjà terminée" in P.evaluate("document.body.innerText"))
    closeAll(P)
    P.evaluate("location.hash = ''"); P.wait_for_timeout(100)
    P.evaluate("location.hash = '#go'"); P.wait_for_timeout(800)
    st = P.inner_text("#sheet")
    check("re-badge peu après : « Ta balade est déjà terminée ✓ » + Repartir quand même", "déjà terminée" in st and "Repartir quand même" in st and not P.evaluate("!!window.__wouaf.state.walk"), st[:150])
    P.click("#nfcAgain"); P.wait_for_timeout(1000)
    check("« Repartir quand même » : la balade démarre", P.evaluate("!!window.__wouaf.state.walk"))
    # ---------- rentré sans badger ----------
    P.evaluate("window.__wouaf.setT0(Date.now() - 30 * 60000)")
    walkOut(P)
    P.evaluate("window.__wouaf.checkHome({ lat: 48.8566, lon: 2.3522 + 0.02, a: 8, t: Date.now() })")   # repart loin : arrivée oubliée
    check("repartir loin efface l'arrivée", not P.evaluate("window.__wouaf.getHomeAt()"))
    P.evaluate("window.__wouaf.checkHome({ lat: 48.8567, lon: 2.3522, a: 8, t: Date.now() - 6 * 60000 })"); P.evaluate("window.__wouaf.homeTick()"); P.wait_for_timeout(200)
    bt = P.evaluate("(() => { const e = document.querySelector('#walkBanner'); return e.hidden ? '' : e.innerText; })()")
    check("5 min à la maison : « Tu es rentré ? Badge la carte ou touche Fini »", "Tu es rentré" in bt and "Badge la carte" in bt, bt)
    P.screenshot(path="/tmp/v78_rentre.png")
    P.click("#wbB"); P.wait_for_timeout(200)
    check("« Je continue » : la balade continue", P.evaluate("!!window.__wouaf.state.walk") and not P.evaluate("window.__wouaf.getHomeAt()"))
    arr = P.evaluate("Date.now() - 11 * 60000")
    P.evaluate("(t) => window.__wouaf.checkHome({ lat: 48.8567, lon: 2.3522, a: 8, t })", arr); P.evaluate("window.__wouaf.homeTick()"); P.wait_for_timeout(1500)
    check("10 min à la maison sans badger : arrêt automatique", not P.evaluate("!!window.__wouaf.state.walk"))
    e = P.evaluate("window.__wouaf.getLog()[0]")
    t0 = P.evaluate("Date.now()") - 30 * 60000
    check("coupée à l'arrivée (+1 min), pas au moment de l'arrêt", e and abs(e["min"] - ((arr + 60000 - t0) / 60000)) < 1.5, e and e.get("min"))
    check("message « le temps passé à la maison ne compte pas »", "ne compte pas" in P.evaluate("document.body.innerText"))
    closeAll(P)
    # ---------- ancienne fin automatique (option) ----------
    P.evaluate("localStorage.setItem('wouaf-fin', '0'); window.__OPT = { homeAuto: true }"); P.evaluate("location.hash = ''"); P.wait_for_timeout(100)
    P.evaluate("location.hash = '#go'"); P.wait_for_timeout(1000)
    P.evaluate("window.__wouaf.setT0(Date.now() - 25 * 60000)"); walkOut(P); P.wait_for_timeout(300)
    check("option « Fin automatique devant la maison » : compte à rebours d'avant", "Fin de la balade dans" in P.evaluate("document.body.innerText"))
    P.evaluate("window.__wouaf.cancelWalk()"); P.wait_for_timeout(400); closeAll(P)
    P.evaluate("window.__OPT = {}")
    # ---------- Propose-moi pendant la balade ----------
    P.evaluate("localStorage.setItem('wouaf-fin', '0'); location.hash = ''"); P.wait_for_timeout(100)
    P.evaluate("location.hash = '#go'"); P.wait_for_timeout(1000)
    P.click("#wProp"); P.wait_for_timeout(500)
    check("pastille touchée : choix d'un parcours, la balade continue", P.evaluate("document.body.classList.contains('choosing')") and P.evaluate("!!window.__wouaf.state.walk"))
    P.screenshot(path="/tmp/v78_choisir.png")
    P.click("#chooseBack"); P.wait_for_timeout(300)
    check("« Continuer en libre » : retour à la balade", P.evaluate("document.body.classList.contains('walking')"))
    P.evaluate("window.__wouaf.cancelWalk()"); P.wait_for_timeout(400); closeAll(P)
    # ---------- tuto et options ----------
    P.evaluate("window.__wouaf.sheetShortcut()"); P.wait_for_timeout(300)
    tt = P.inner_text("#sheet")
    check("tuto : « Badger pour partir et rentrer », 4 étapes, Automatisation › NFC", "Badger pour partir et rentrer" in tt and "Automatisation" in tt and "NFC" in tt and "Exécuter immédiatement" in tt, tt[:200])
    check("tuto : lien de secours copiable", P.locator("#nfcCopy").count() == 1)
    P.screenshot(path="/tmp/v78_tuto.png", full_page=False)
    closeAll(P)
    P.evaluate("window.__wouaf.sheetOptions()"); P.wait_for_timeout(300)
    check("Options : « Fin automatique devant la maison »", "Fin automatique devant la maison" in P.inner_text("#sheet"))
    closeAll(P)
    # ---------- app fermée pendant la balade, badge du retour ----------
    P.evaluate("localStorage.setItem('wouaf-fin', '0')")
    P.evaluate("location.hash = ''"); P.wait_for_timeout(100); P.evaluate("location.hash = '#go'"); P.wait_for_timeout(1000)
    P.evaluate("window.__wouaf.setT0(Date.now() - 25 * 60000)"); walkOut(P); P.evaluate("window.__wouaf.persist(true)")
    P.goto(SITE + "#go"); P.wait_for_function("window.__wouaf !== undefined", timeout=15000); P.wait_for_timeout(3500)
    check("app rouverte par le badge du retour : la balade reprend puis se termine", not P.evaluate("!!window.__wouaf.state.walk") and P.evaluate("window.__wouaf.getLog().length") >= 2, P.evaluate("window.__wouaf.getLog().length"))
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
