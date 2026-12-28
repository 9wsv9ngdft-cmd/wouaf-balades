"""Page d'accueil « Maison » : boutons, état des applis, commande d'ajout. python3 tests/accueil_test.py"""
import json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request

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
serveur = subprocess.Popen([sys.executable, prog], env={**os.environ, "ACCUEIL_PORT": str(port)}, stdout=subprocess.DEVNULL)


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
    print("ok")
finally:
    serveur.kill()
    shutil.rmtree(d)
