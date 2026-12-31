"""Page d'accueil « Maison » : boutons, état des applis, commande d'ajout. python3 tests/accueil_test.py"""
import http.server, json, os, shutil, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mac", "accueil")
d = tempfile.mkdtemp()
shutil.copytree(SRC, d, dirs_exist_ok=True)
prog = os.path.join(d, "accueil.py")


def libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def cmd(*a):
    return subprocess.run([sys.executable, prog, *a], capture_output=True, text=True)


port, vivant, mort = libre(), socket.create_server(("127.0.0.1", 0)), libre()
json.dump([{"id": "a", "nom": "A", "emoji": "🅰️", "url": "http://{mac}:%d/" % vivant.getsockname()[1]},
           {"id": "b", "nom": "B", "emoji": "🅱️", "url": "https://{nom}:%d/" % mort}], open(os.path.join(d, "applis.json"), "w"))
ligne, demandes = [""], []


class Hub(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        demandes.append((self.command, self.path))
        self.send_response(200 if ligne[0] else 502)
        self.end_headers()
        self.wfile.write(ligne[0].encode())

    def log_message(self, *a):
        pass


hub = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Hub)
threading.Thread(target=hub.serve_forever, daemon=True).start()
serveur = subprocess.Popen([sys.executable, prog], env={**os.environ, "ACCUEIL_PORT": str(port), "ACCUEIL_CAPTEURS": "http://127.0.0.1:%d/capteurs" % hub.server_port}, stdout=subprocess.DEVNULL)


def get(p):
    return urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, p), timeout=10).read()


try:
    for _ in range(50):
        try:
            get("/")
            break
        except OSError:
            time.sleep(.1)
    for p in ("/", "/icone.png", "/manifest.json"):
        assert get(p)
    x = json.loads(get("/applis.json"))
    assert x["applis"][0]["url"].startswith("http://{mac}:") and "{nom}" not in x["applis"][1]["url"]
    a_url = "http://{mac}:%d/" % vivant.getsockname()[1]
    assert json.loads(get("/etat.json")) == {"a": a_url, "b": False}
    # un ajout se voit sans relancer, à la place demandée
    assert cmd("ajouter", "--id", "c", "--nom", "C", "--emoji", "🌿", "--url", "http://{mac}:1/", "--avant", "b").returncode == 0
    ids = lambda: [a["id"] for a in json.loads(get("/applis.json"))["applis"]]
    assert ids() == ["a", "c", "b"]
    # le même id met à jour sans bouger
    assert cmd("ajouter", "--id", "c", "--nom", "C2", "--emoji", "🌿", "--url", "http://{mac}:2/").returncode == 0
    assert ids() == ["a", "c", "b"] and json.loads(get("/applis.json"))["applis"][1]["nom"] == "C2"
    assert cmd("ajouter", "--id", "z", "--nom", "Z", "--emoji", "z", "--url", "javascript:alert(1)").returncode
    assert cmd("ajouter", "--id", "z", "--nom", "Z", "--emoji", "z", "--url", "http://x/", "--avant", "rien").returncode
    # deux adresses possibles : celle qui répond
    assert cmd("ajouter", "--id", "c", "--nom", "C", "--emoji", "c", "--url", "http://{mac}:%d/" % mort, "--sinon", a_url).returncode == 0
    assert json.loads(get("/etat.json"))["c"] == a_url
    assert cmd("retirer", "--id", "rien").returncode and cmd("retirer", "--id", "c").returncode == 0 and ids() == ["a", "b"]
    try:
        get("/../accueil.py")
        raise AssertionError("fichier servi")
    except urllib.error.HTTPError as e:
        assert e.code == 404
    # la lavante-séchante : ce que l'écran en dit, et rien pour la commander
    for l, attendu in [
        ("nan 9 nan 393.4 nan 1 1 1798288980 0 nan nan", {"etat": "tourne", "watts": 393, "debut": 1798288980}),
        ("5.1 9 60 3.0 nan 1 1 1798288980 0 nan nan", {"etat": "verifie", "watts": 3, "debut": 1798288980}),
        ("5.1 9 60 2.0 nan 1 2 1798288980 1798310000 nan nan", {"etat": "finie", "watts": 2, "fin": 1798310000}),
        ("5.1 9 60 0.0 nan 1 0 1798288980 1798310000 nan nan", {"etat": "repos", "watts": 0, "fin": 1798310000}),
        ("5.1 9 60 57 nan 1 0 0 0 nan nan", {"etat": "demarre", "watts": 57}),
        ("5.1 9 60 nan nan 1 1 1798288980 0 nan nan", {"etat": "inconnu"}),
        ("5.1 9 60 393 nan 0 1 1798288980 0 nan nan", {"etat": "inconnu"}),
        ("bizarre", {"etat": "inconnu"}), ("", {"etat": "inconnu"}),
    ]:
        ligne[0] = l
        assert json.loads(get("/machine.json")) == attendu, l
    assert set(demandes) == {("GET", "/capteurs")}
    try:
        urllib.request.urlopen("http://127.0.0.1:%d/machine.json" % port, data=b"off", timeout=5)
        raise AssertionError("une commande est acceptée")
    except urllib.error.HTTPError as e:
        assert e.code == 501
    print("ok")
finally:
    serveur.kill()
    shutil.rmtree(d)
