"""v65 (4.9.4 : rangement G2/G3/G4) : barre Accueil · Défier · Roxy · Album · Moi, « EN DIRECT » sur le podium, version sous les onglets, tchat avec Roxy (local), Noël (guirlande, bonnet, neige)."""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
def INIT(who): return ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'%s'}));}" % who)
EV = lambda P, js: P.evaluate(js)
is_open = lambda P: P.evaluate("document.querySelector('#modal').classList.contains('open')")
sheet = lambda P: P.inner_text("#sheet") if is_open(P) else ""
T = lambda m, d, h=10: datetime.datetime(2026, m, d, h, 0, 0)
SHOTS = os.environ.get("SHOTS")
errs = []
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT("Marguerite"), legacy=False)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 2500)
    P.click("#tabbar [data-t=balades]"); P.wait_for_timeout(700)
    check("onglet Balades : Mes balades, Ta semaine, Chaleur, Exploration", all(x in sheet(P) for x in ["Mes balades", "Ta semaine", "Chaleur", "Exploration"]), sheet(P)[:150])
    P.click("#mbX"); P.wait_for_timeout(400)
    P.click("#tabbar [data-t=album]"); P.wait_for_timeout(700)
    check("onglet Album : photos, trophées, Avent", all(x in sheet(P) for x in ["Photos", "Trophées", "Avent"]), sheet(P)[:150])
    P.click("#alX"); P.wait_for_timeout(400)
    P.click("#tabbar [data-t=moi]"); P.wait_for_timeout(700)
    m = sheet(P)
    check("menu Moi allégé : Tirelire, Aide ; plus de Carnet ni Copains ni Dernières sorties", "Tirelire" in m and "Aide" in m and "Carnet" not in m and "Copains" not in m and "Dernières sorties" not in m, m[:200])
    P.click("#sheetX"); P.wait_for_timeout(500)
    P.click("#tabbar [data-t=roxy]"); P.wait_for_timeout(700)
    r = sheet(P)
    check("fiche Roxy : Propose-moi, Copains, plus de série", "Propose-moi" in r and "Copains" in r and "série" not in r, r[:250])
    P.click("#rxProp"); P.wait_for_timeout(700)
    check("Propose-moi ouvre le départ", "On y va" in sheet(P), sheet(P)[:100])
    P.click("#sheetX"); P.wait_for_timeout(400)
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
