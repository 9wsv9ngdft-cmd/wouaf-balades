"""L'appli entière servie par le Mac (mac/wouaf) : gardée par le téléphone, ouverte et utilisée sans Mac ni Internet, balade envoyée au retour.
Avant : python3 mac/wouaf/fabriquer.py . /tmp/apli"""
import atexit, os, shutil, socket, sqlite3, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright
ICI = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(ICI, "..", "mac", "wouaf"); NOM = "mac-essai.local"
D = tempfile.mkdtemp(); subprocess.run(["sh", W + "/certificat.sh", NOM, D], check=True); shutil.copytree(os.environ.get("APPLI", "/tmp/apli"), D + "/appli")
def port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
P1, P2, P3 = port(), port(), port(); U = "https://%s:%d/" % (NOM, P2); srv = nod = None
def allumer():
    global srv, nod
    nod = subprocess.Popen([os.environ.get("NODE", "node"), W + "/maison.mjs", D + "/wouaf-rappels.mjs", D + "/wouaf.db", str(P3)])
    srv = subprocess.Popen([sys.executable, W + "/serveur.py", NOM], env=dict(os.environ, WOUAF_DIR=D, WOUAF_HTTP=str(P1), WOUAF_HTTPS=str(P2), WOUAF_MAISON=str(P3))); time.sleep(1.5)
def eteindre():
    for x in (srv, nod):
        if x: x.terminate(); x.wait()
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
sql = lambda q: sqlite3.connect(D + "/wouaf.db").execute(q).fetchall()
shutil.copy(ICI + "/../worker/wouaf-rappels.js", D + "/wouaf-rappels.mjs"); atexit.register(eteindre); allumer(); DEHORS = set(); ERR = []
with sync_playwright() as pw:
    c = pw.chromium.launch_persistent_context(tempfile.mkdtemp(), viewport={"width": 393, "height": 852}, geolocation={"latitude": 48.8566, "longitude": 2.3522}, permissions=["geolocation"],
        args=["--no-proxy-server", "--ignore-certificate-errors", "--host-resolver-rules=MAP %s 127.0.0.1 , MAP * ~NOTFOUND , EXCLUDE 127.0.0.1" % NOM])
    c.on("request", lambda r: None if r.url.startswith((U, "data:", "blob:")) else DEHORS.add(r.url.split("/")[2]))
    P = c.new_page(); P.on("pageerror", lambda e: ERR.append(str(e)))
    P.goto(U); P.wait_for_function("window.__wouaf !== undefined"); P.wait_for_timeout(3500); P.screenshot(path="/tmp/ma1.png")
    check("gardée dans le téléphone", P.evaluate("!!localStorage.getItem('wouaf-gardee')") and P.evaluate("caches.keys().then(async k => (await (await caches.open(k[0])).keys()).length)") == 15)
    check("adresse du Mac trouvée toute seule", P.evaluate("__wouaf.macCfg().host") == "%s:%d" % (NOM, P2))
    P.evaluate("localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'Éric'}))"); P.close()
    # dehors : ni Mac, ni Internet
    eteindre()
    P = c.new_page(); P.on("pageerror", lambda e: ERR.append(str(e)))
    t = time.time(); P.goto(U); P.wait_for_function("window.__wouaf !== undefined"); dt = time.time() - t
    check("dehors : l'appli s'ouvre", dt < 4, dt); P.wait_for_timeout(2500)
    check("carte et polices là", P.evaluate("document.fonts.load('600 20px Fraunces').then(f => !!window.L && f.length > 0, () => false)")); P.screenshot(path="/tmp/ma2.png")
    check("3D disponible", P.evaluate("new Promise(r => { const s = document.createElement('script'); s.src = 'three.min.js'; s.onload = () => r(!!window.THREE); s.onerror = () => r(false); document.head.append(s); })"))
    P.evaluate("document.querySelector('#modal').classList.contains('open') && document.querySelector('#sheetX') && document.querySelector('#sheetX').click()"); P.wait_for_timeout(400)
    P.evaluate("__wouaf.nfcAct()"); P.wait_for_timeout(2500)
    check("position acceptée", not P.evaluate("!!document.querySelector('.wbanner.gps')")); P.screenshot(path="/tmp/ma3.png")
    P.evaluate("__wouaf.setT0(Date.now() - 30*60000)")
    for la in (48.8566, 48.8580, 48.8600, 48.8580, 48.8567): P.evaluate("la => __wouaf.onFix({ coords: { latitude: la, longitude: 2.3522, accuracy: 8 } })", la)
    P.evaluate("__wouaf.nfcAct(true)"); P.wait_for_timeout(5000)
    n = P.evaluate("JSON.parse(localStorage.getItem('wouaf-carnet') || '[]').length"); check("balade faite et gardée dehors", n == 1, n); P.screenshot(path="/tmp/ma4.png")
    check("rien sur le Mac pour l'instant", sql("select count(*) from carnet")[0][0] == 0); P.close()
    # retour à la maison
    allumer(); P = c.new_page(); P.on("pageerror", lambda e: ERR.append(str(e))); P.goto(U); P.wait_for_timeout(8500); P.screenshot(path="/tmp/ma5.png")
    check("au retour : balade et trajet sur le Mac", sql("select count(*) from carnet")[0][0] == 1 and sql("select count(*) from traces")[0][0] == 1)
    check("et c'est dit à l'écran", "1 balade sur le Mac" in P.evaluate("document.body.innerText"))
    # superviseur : prénom Éric, sans code, puis fausses balades (rues simulées)
    def rues(route):
        import json
        L = [[{"lat": 48.8566 + i * .001, "lon": 2.3522 + j * .0015} for j in range(-12, 13)] for i in range(-12, 13)]
        L += [list(x) for x in zip(*L)]
        route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps({"elements": [{"type": "way", "tags": {"highway": "residential"}, "geometry": g} for g in L]}))
    c.route("**/overpass-api.de/**", rues)
    P.wait_for_timeout(3000)
    check("prénom Éric à la maison : superviseur tout seul", P.evaluate("!!JSON.parse(localStorage.getItem('wouaf-sup') || 'null')"))
    check("pas d'écran de comptes", "Je m'inscris" not in P.evaluate("document.body.innerText"))
    P.evaluate("__wouaf.sheetSupMenu()"); P.wait_for_timeout(300); P.screenshot(path="/tmp/ma6.png")
    P.click("#muSupW"); P.wait_for_timeout(300); P.click("#dmGo"); P.wait_for_timeout(6000); P.screenshot(path="/tmp/ma7.png")
    check("90 fausses balades", "90 fausses balades" in P.evaluate("document.querySelector('#sheet').innerText"), P.evaluate("document.querySelector('#sheet').innerText"))
    check("elles restent sur le téléphone", sql("select count(*) from traces")[0][0] == 1)
    P.evaluate("__wouaf.sheetSupMenu()"); P.wait_for_timeout(300); P.click("#muSupO"); P.wait_for_timeout(1500); P.screenshot(path="/tmp/ma8.png")
    j = P.evaluate("""async () => { const t = JSON.parse(localStorage.getItem('wouaf-sup')), p = (u, b) => fetch('/api' + u, { method: 'POST', body: JSON.stringify(b) }).then(r => r.status);
      return [await p('/dash', { token: t }), await p('/dash', { token: 'faux' }), await p('/claim', { walker: 'Éric' }), (await fetch('/api/douches')).status, (await fetch('/api/pause')).status]; }""")
    check("tableau de bord : oui avec le jeton, non sans ; douches ailleurs", j == [200, 403, 403, 404, 200], j)
    check("base de la partie serveur dans la copie du jour", sql("select count(*) from kv where k = 'admin'")[0][0] == 1)
    # nouvelle version sur le Mac
    h = open(D + "/appli/index.html", encoding="utf-8").read(); import re
    open(D + "/appli/index.html", "w", encoding="utf-8").write(re.sub(r'APP_VERSION = "[^"]+"', 'APP_VERSION = "2099-01-01.000000"', h))
    P.close(); P = c.new_page(); P.goto(U); P.wait_for_timeout(4000)
    P.close(); eteindre(); P = c.new_page(); P.goto(U); P.wait_for_timeout(1500)
    check("nouvelle version prise, puis gardée hors ligne", P.evaluate("document.documentElement.outerHTML.includes('2099-01-01.000000')"))
    check("jamais Cloudflare ni GitHub", not [x for x in DEHORS if "workers.dev" in x or "github" in x or "cdnjs" in x or "google" in x], DEHORS); print("Internet demandé :", sorted(DEHORS))
    check("pas d'erreur JS", not ERR, ERR[:4]); c.close()
print("FAILS", FAILS); sys.exit(bool(FAILS))
