"""Le Mac garde les balades (mac/wouaf/serveur.py) : python3 tests/wouaf_mac_test.py"""
import importlib.util, json, os, sys, tempfile, threading, unittest, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
D = tempfile.mkdtemp(); V = tempfile.mkdtemp()
os.environ.update(WOUAF_DIR=D, WOUAF_VOLUMES=V, WOUAF_ORIGINE="http://appli")
sp = importlib.util.spec_from_file_location("serveur", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mac", "wouaf", "serveur.py"))
S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Wouaf); threading.Thread(target=srv.serve_forever, daemon=True).start()
A, B = "a" * 32, "b" * 32
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def post(p, b, origine="http://appli"):
    r = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_port, p), json.dumps(b).encode(), {"Origin": origine})
    try:
        with op.open(r, timeout=5) as x: return x.status, json.loads(x.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
class T(unittest.TestCase):
    def test_1_garder(self):
        b = {"tel": A, "walker": "Léa", "jour": "2026-12-27", "traces": [{"t": 5, "s": "abc", "w": "Léa"}], "carnet": [{"h": "h1", "e": {"id": 9, "min": 30}}], "jeu": {"h": "j1", "v": {"total": 3}}}
        for _ in range(2):   # renvoyé deux fois : gardé une seule fois
            s, j = post("/wouaf/garder", b)
            self.assertEqual((s, j["traces"], j["carnet"], j["jeu"]), (200, [5], {"9": "h1"}, "j1"))
        s, j = post("/wouaf/garder", {"tel": A, "carnet": [{"h": "h2", "e": {"id": 9, "void": 1}}]})
        self.assertEqual(j["carnet"], {"9": "h2"}); self.assertEqual(j["traces"], [5])
    def test_2_chacun_le_sien(self):
        s, j = post("/wouaf/etat", {"tel": B}); self.assertEqual((j["traces"], j["carnet"]), ([], {}))
        self.assertNotIn("abc", json.dumps(post("/wouaf/etat", {"tel": A})[1]))
    def test_3_refus(self):
        self.assertEqual(post("/wouaf/etat", {"tel": A}, "http://autre")[0], 403)
        for b in ({"tel": "x"}, {}, [], {"tel": A, "traces": [{"s": "sans numéro"}]}, {"tel": A, "carnet": [{"h": "h", "e": 3}]}, {"tel": A, "jour": "../x", "jeu": {"h": "", "v": {}}}):
            self.assertEqual(post("/wouaf/garder", b)[0], 400, b)
        self.assertEqual(post("/wouaf/etat", {"tel": A})[1]["traces"], [5])
    def test_4_copies(self):
        S.sauvegarder(); self.assertEqual(len(os.listdir(D + "/copies")), 1)
        for i in range(10, 41): S.copier(D + "/copies", "2020-01-%d" % i)
        self.assertLessEqual(len(os.listdir(D + "/copies")), 30)
        import sqlite3
        f = sorted(os.listdir(D + "/copies"))[-1]
        self.assertEqual(sqlite3.connect(D + "/copies/" + f).execute("SELECT count(*) FROM traces").fetchone()[0], 1)
        os.mkdir(V + "/CLE"); open(D + "/cle.txt", "w").write("CLE\n")
        self.assertIsNone(S.cle())   # simple dossier, pas une vraie clé
        vrai = os.path.ismount; os.path.ismount = lambda p: True
        try: S.sauvegarder()
        finally: os.path.ismount = vrai
        self.assertEqual(len(os.listdir(V + "/CLE/Wouaf-Balades")), 1)
unittest.main()
