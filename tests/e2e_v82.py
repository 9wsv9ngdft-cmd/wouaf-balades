"""v4.9.26 : les balades vont aussi au Mac de la maison (vrai mac/wouaf/serveur.py en http derrière une route du navigateur)."""
import sys, os, tempfile, sqlite3, importlib.util, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
from http.server import ThreadingHTTPServer
D = tempfile.mkdtemp(); os.environ.update(WOUAF_DIR=D, WOUAF_ORIGINE="http://127.0.0.1:8000")
sp = importlib.util.spec_from_file_location("serveur", os.path.join(HERE, "..", "mac", "wouaf", "serveur.py")); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Wouaf); threading.Thread(target=srv.serve_forever, daemon=True).start()
FAILS = []; LA = [False]; VUS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
def mac(route):
    q = route.request
    VUS.append(q.method + " " + q.url)
    if not LA[0]: return route.abort()
    h = {"Origin": "http://127.0.0.1:8000"}
    r = urllib.request.Request("http://127.0.0.1:%d/%s" % (srv.server_port, q.url.split("/", 3)[3]), q.post_data_buffer, h, method=q.method)
    try:
        with _opener.open(r, timeout=5) as x: st, d = x.status, x.read()
    except urllib.error.HTTPError as e: st, d = e.code, e.read()
    route.fulfill(status=st, body=d, headers={"content-type": "application/json", "access-control-allow-origin": "*", "access-control-allow-headers": "*"})
import e2e_common; _opener = e2e_common._opener
sql = lambda q: sqlite3.connect(D + "/wouaf.db").execute(q).fetchall()
local_api("GET", "/__wipe")
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()}));"
def INIT(w, plus=""): return "if(!localStorage.getItem('wouaf-init')){for (const [k,v] of Object.entries({'wouaf-init':'1','wouaf-tuto':'1','wouaf-vu':'64','wouaf-stats-ok':'false','wouaf-sc-tip':'1','wouaf-hon-vu':'\"2099-01\"','wouaf-wa-sent':'[]'})) localStorage.setItem(k,v);localStorage.setItem('wouaf-profil', JSON.stringify({walker:'%s'}));%s%s}" % (w, JEU, plus)
LOG = "const N=Date.now();localStorage.setItem('wouaf-carnet', JSON.stringify([...Array(150)].map((_, i) => ({ id: N - i*9e6, date: new Date(N - i*9e6).toISOString(), min: 5, m: 300, walker:'Éric', title:'Balade', icon:'🐾', line: [...Array(300)].map((_, j) => [48.85 + j/1e5, 2.35]) }))));localStorage.setItem('wouaf-traces', JSON.stringify([{d:1,s:'_p~iF~ps|U_ulLnnqC',w:'Éric',t:N},{d:1,s:'_p~iF~ps|U_ulLnnqC',w:'Éric',t:N-9e6}]));"
with sync_playwright() as pw:
    errs = []
    b, c, P = new_phone(pw, errors=errs, init=INIT("Éric", LOG), legacy=False, cl=True); c.route("https://mac-essai.local:8443/**", mac)
    open_app(P, 6500)
    txt = lambda: P.evaluate("document.querySelector('#sheet').innerText")
    check("sans adresse : l'app ne cherche pas le Mac", not VUS, VUS)
    P.evaluate("__wouaf.sheetSupMenu()"); P.click("#muSupN"); P.wait_for_timeout(500)
    P.fill("#macHost", "exemple.com"); P.click("#macGo"); check("adresse d'Internet refusée", ".local" in txt() and not VUS)
    P.fill("#macHost", "https://Mac-Essai.local:8443/"); P.click("#macGo"); P.wait_for_timeout(700)
    check("Mac absent : dit clairement, rien d'enregistré", "ne répond pas" in txt() and P.evaluate("__wouaf.macCfg()") is None, txt())
    LA[0] = True; P.click("#macGo"); P.wait_for_function("document.querySelector('#sheet').innerText.includes('Tout est sur le Mac')", timeout=15000)
    check("tout l'historique est sur le Mac, avec les trajets", sql("select count(*) from carnet")[0][0] == 150 and sql("select count(*) from traces")[0][0] == 2 and "150 balades" in txt() and '"line"' in sql("select data from carnet limit 1")[0][0], txt())
    check("envoyé en plusieurs paquets", sum("garder" in v for v in VUS) >= 3, len(VUS)); P.screenshot(path="/tmp/mac.png")
    VUS.clear(); P.evaluate("__wouaf.macSync(true)"); P.wait_for_timeout(500)
    check("rien de nouveau : une seule question, aucun envoi", sum("garder" in v for v in VUS) == 0 and len(VUS) >= 1, VUS)
    # balade annulée : la version du Mac suit ; dehors puis retour
    P.evaluate("() => { const l = JSON.parse(localStorage.getItem('wouaf-carnet')); l[0].void = { r: 'essai' }; l.unshift({ id: Date.now(), date: new Date().toISOString(), min: 22, m: 1500, walker:'Éric', title:'Dehors', line: [] }); localStorage.setItem('wouaf-carnet', JSON.stringify(l)); }")
    LA[0] = False; check("dehors : l'envoi échoue sans rien perdre", P.evaluate("__wouaf.macSync(true)") is False and sql("select count(*) from carnet")[0][0] == 150)
    LA[0] = True; check("au retour : tout part", P.evaluate("__wouaf.macSync(true)") is True and sql("select count(*) from carnet")[0][0] == 151 and len(sql("select 1 from carnet where data like '%\"void\"%'")) == 1)
    # vraie balade, de bout en bout : envoyée au serveur habituel ET au Mac
    P.evaluate("document.querySelector('#sheetX') && document.querySelector('#sheetX').click()"); P.wait_for_timeout(400)
    fix = lambda la: P.evaluate("la => __wouaf.onFix({ coords: { latitude: la, longitude: 2.3522, accuracy: 8 } })", la)
    P.evaluate("__wouaf.nfcAct()"); P.wait_for_timeout(700); P.evaluate("__wouaf.setT0(Date.now() - 30*60000)")
    n0 = len(VUS); check("pendant la balade : rien n'est envoyé", P.evaluate("__wouaf.macSync(true)") is False and len(VUS) == n0)
    for la in (48.8566, 48.8580, 48.8600, 48.8580, 48.8567): fix(la)
    P.evaluate("__wouaf.nfcAct(true)"); P.wait_for_timeout(5500)
    check("balade finie : sur le Mac toute seule", sql("select count(*) from carnet")[0][0] == 152 and sql("select count(*) from traces")[0][0] == 3, sql("select count(*) from carnet"))
    check("… et toujours sur le serveur habituel", any(k == "d:éric" for k in kv()), [k for k in kv()])
    P.evaluate("document.querySelector('#modal').classList.contains('open') && document.querySelector('#sheetX').click()")
    P.evaluate("__wouaf.sheetMac()"); P.wait_for_timeout(300); P.click("#macOff"); P.wait_for_timeout(300); VUS.clear(); P.evaluate("__wouaf.macSync(true)")
    check("arrêté : plus rien n'est envoyé, le Mac garde tout", not VUS and sql("select count(*) from carnet")[0][0] == 152)
    check("pas d'erreur JS", not errs, errs[:3]); b.close()
print("FAILS", FAILS); sys.exit(1 if FAILS else 0)
