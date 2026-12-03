"""v75 (4.9.19) : plus de bouton Accueil (Roxy au centre), recalage invisible au lancement, pages jamais ouvertes (tableau de bord + « Tu connais… ? » dans le Point du jour)."""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
def INIT(who, ok="true", extra=""):
    return ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','%s');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'%s'}));"
            "const u={}; for(let i=1;i<=5;i++){ const d=new Date(Date.now()-i*86400000), p=n=>String(n).padStart(2,'0'); u[d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())]={o:1,s:60,p:{'🏠 Accueil':1,'💬 Tchat':1}}; } localStorage.setItem('wouaf-usage', JSON.stringify(u)); %s}") % (ok, who, extra)
EV = lambda P, js: P.evaluate(js)
is_open = lambda P: P.evaluate("document.querySelector('#modal').classList.contains('open')")
sheet = lambda P: P.inner_text("#sheet") if is_open(P) else ""
def to_card3(P):
    P.evaluate("__wouaf.dailyPop()"); P.wait_for_timeout(500)
    P.click("#popNext"); P.wait_for_timeout(300); P.click("#popNext"); P.wait_for_timeout(400)
SHOTS = os.environ.get("SHOTS")
errs = []
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT("Marguerite") + "window.__recale = true;", legacy=False, cl=True)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 5000)
    tabs = [t.split("\n")[-1] for t in P.locator("#tabbar button").all_inner_texts()]
    check("barre : Balades · Défier · Roxy · Album · Moi (plus d'Accueil)", tabs == ["Balades", "Défier", "Roxy", "Album", "Moi"], tabs)
    mid = EV(P, "(() => { const r = document.querySelector('#tabbar [data-t=roxy]').getBoundingClientRect(); return (r.left + r.right) / 2; })()")
    check("Roxy au centre", abs(mid - 393 / 2) < 3, mid)
    if SHOTS: P.screenshot(path=SHOTS + "/accueil.png")
    n = EV(P, "__wouaf.recaleN()")
    check("recalage fait au lancement, sans rien laisser", n >= 1 and not is_open(P) and not EV(P, "document.body.classList.contains('locked')") and not EV(P, "document.querySelector('#modal').classList.contains('recale')"), n)
    EV(P, "(() => { __wouaf.recale(); __wouaf.tabGo('moi'); })()"); P.wait_for_timeout(700)
    check("une vraie fiche ouverte pendant le recalage reste ouverte et visible", is_open(P) and "Tirelire" in sheet(P) and EV(P, "getComputedStyle(document.querySelector('#modal')).opacity") == "1", sheet(P)[:80])
    check("pas de recalage par-dessus une fiche", EV(P, "__wouaf.recale()") is False)
    P.click("#sheetX"); P.wait_for_timeout(500)
    P.click("#tabbar [data-t=balades]"); P.wait_for_timeout(600); P.click("#mbX"); P.wait_for_timeout(500)
    check("Fermer ramène à l'accueil", not is_open(P) and EV(P, "!document.body.classList.contains('page') && !document.body.classList.contains('locked')"))
    to_card3(P)
    check("Point du jour : « Tu connais le carnet d'enquête ? » ou une page jamais ouverte", P.locator("#popDec").count() == 1 and "Tu connais" in sheet(P), sheet(P)[:300])
    check("le tchat, déjà ouvert, n'est pas proposé", "tchat" not in sheet(P).lower(), sheet(P)[:300])
    if SHOTS: P.screenshot(path=SHOTS + "/connais.png")
    first = EV(P, "JSON.parse(localStorage.getItem('wouaf-decouv')).id")
    P.click("#popDecNo"); P.wait_for_timeout(300)
    st = EV(P, "JSON.parse(localStorage.getItem('wouaf-decouv'))")
    check("« Pas pour moi » gardé sur le téléphone", st["no"].get(first) == 1 and "C'est noté" in sheet(P), st)
    P.click("#sheetX"); P.wait_for_timeout(700)
    EV(P, "(() => { const s = JSON.parse(localStorage.getItem('wouaf-decouv')); s.day = ''; localStorage.setItem('wouaf-decouv', JSON.stringify(s)); })()")
    to_card3(P)
    second = EV(P, "JSON.parse(localStorage.getItem('wouaf-decouv')).id")
    check("la fois suivante : une autre page", second != first and P.locator("#popDecGo").count() == 1, [first, second])
    q = P.inner_text("#popDec")
    P.click("#popDecGo"); P.wait_for_timeout(1500)
    check("« Montre-moi » ouvre la page", (is_open(P) and P.locator("#popDec").count() == 0) or EV(P, "document.body.classList.contains('explore')"), [q, sheet(P)[:120]])
    sent = []
    P.on("request", lambda r: sent.append(r.post_data or "") if "/usage" in r.url else None)
    EV(P, "window.dispatchEvent(new Event('pagehide'))"); P.wait_for_timeout(800)
    keys = set().union(*[set(json.loads(x).keys()) for x in sent if x]) if sent else set()
    check("rien de nouveau envoyé : prénom et jours seulement, pas les réponses", keys == {"walker", "days"} and not any("decouv" in x or "Pas pour moi" in x for x in sent), keys)
    check("aucune erreur JavaScript", not errs, errs); b.close()

    b, c, P = new_phone(pw, errors=errs, init=INIT("Basile", ok="false"), legacy=False, cl=True)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 2500)
    check("sans l'app de l'écran d'accueil : pas de recalage", EV(P, "__wouaf.recaleN()") == 0)
    to_card3(P)
    check("statistiques refusées : aucune proposition", P.locator("#popDec").count() == 0, sheet(P)[:200]); b.close()

    b, c, P = new_phone(pw, errors=errs, init=INIT("Éric", ok="false"), legacy=False, cl=True)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 7000)
    local_api("POST", "/usage", json.dumps({"walker": "Marguerite", "days": {(datetime.date.today() - datetime.timedelta(days=i)).isoformat(): {"o": 1, "s": 60, "p": {"🏠 Accueil": 1, "📸 Album": 2}} for i in range(1, 6)}}).encode())
    local_api("POST", "/walk", json.dumps({"walker": "Marguerite", "walk": {"s": int(datetime.datetime.now().timestamp()) - 4000, "e": int(datetime.datetime.now().timestamp()) - 2000, "min": 30, "m": 2000, "cs": 20}, "sum": {"cs": 20}}).encode())
    check("téléphone d'Éric superviseur", bool(EV(P, "__wouaf.supToken()")))
    EV(P, "__wouaf.openDash(__wouaf.supAuth())"); P.wait_for_timeout(1500)
    t = EV(P, "[...document.querySelectorAll('#sheet .dnever')].map(e => e.innerText).join(' | ')")
    check("tableau de bord : pages jamais ouvertes (sans l'Album, déjà vu)", "Jamais ouvert" in t and "Mes balades" in t and "Album" not in t, [t, sheet(P)[:600]])
    if SHOTS:
        EV(P, "(() => { const e = document.querySelector('#sheet .dnever'); if (e) e.scrollIntoView({ block:'center' }); })()"); P.wait_for_timeout(300); P.screenshot(path=SHOTS + "/dash.png")
    EV(P, "document.querySelector('#sheetX').click()"); P.wait_for_timeout(500)
    to_card3(P)
    check("Éric voit un aperçu", "aperçu" in sheet(P), sheet(P)[:200])
    check("aucune erreur JavaScript", not errs, errs); b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
