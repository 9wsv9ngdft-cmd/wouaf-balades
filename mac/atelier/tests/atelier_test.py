"""python3 tests/atelier_test.py : le programme du Mac, avec ses propres recettes d'essai et un carnet temporaire."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

SOURCE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = [{"id": "dahl", "nom": "Dahl", "emoji": "🍛", "univers": "quotidien", "minutes": 30, "pers": 2,
           "ingredients": [{"q": 150, "u": "g", "nom": "lentilles corail"}, {"nom": "sel"}],
           "etapes": [{"texte": "Rincer les lentilles à l’eau froide, puis les égoutter dans une passoire fine et les laisser reposer un peu avant la suite."},
                      {"texte": "Cuire à feu doux.", "min": 15}]}]


class AtelierTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        shutil.copy(os.path.join(SOURCE, "atelier.py"), self.dir)
        os.mkdir(os.path.join(self.dir, "app"))
        with open(os.path.join(self.dir, "app", "index.html"), "w") as f:
            f.write("<title>__VERSION__</title>")
        with open(os.path.join(self.dir, "recettes.json"), "w") as f:
            json.dump(SAMPLE, f)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.start()

    def start(self):
        env = {**os.environ, "ATELIER_PORT": str(self.port), "ATELIER_CARNET": os.path.join(self.dir, "carnet.json")}
        self.process = subprocess.Popen([sys.executable, os.path.join(self.dir, "atelier.py")], env=env, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                self.get("etat.json")
                return
            except OSError:
                time.sleep(0.05)
        self.fail("pas démarré")

    def stop(self):
        self.process.terminate()
        self.process.wait()

    def tearDown(self):
        self.stop()
        shutil.rmtree(self.dir)

    def get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/atelier/{path}", timeout=5) as r:
            raw = r.read().decode()
        return json.loads(raw) if path.endswith(".json") else raw

    def post(self, path, body, kind="application/json"):
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}/atelier/{path}", json.dumps(body).encode(), {"Content-Type": kind})
        try:
            with urllib.request.urlopen(request, timeout=5) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.load(e)

    def test_notebook_survives_a_restart(self):
        code, answer = self.post("carnet", {"recette": {"nom": "Crêpes", "ingredients": [{"q": 250, "u": "g", "nom": "farine"}], "etapes": [{"texte": "Mélanger."}]}})
        self.assertEqual(code, 200)
        self.post("carnet", {"favori": "dahl", "oui": True})
        self.stop()
        self.start()
        everything = self.get("recettes.json")
        self.assertEqual([r["nom"] for r in everything["carnet"]], ["Crêpes"])
        self.assertEqual(everything["favoris"], ["dahl"])
        self.assertEqual(self.post("carnet", {"supprimer": answer["id"]})[0], 200)
        self.assertEqual(self.get("recettes.json")["carnet"], [])

    def test_bad_orders_change_nothing(self):
        for path, body in [("carnet", {"recette": {"nom": "", "ingredients": [], "etapes": [{"texte": "x"}]}}),
                           ("carnet", {"recette": {"id": "dahl", "nom": "x", "ingredients": [], "etapes": [{"texte": "x"}]}}),
                           ("carnet", {"recette": {"nom": "x", "ingredients": ["y"], "etapes": [{"texte": "x"}]}}),
                           ("carnet", {"supprimer": "dahl"}), ("carnet", {}), ("carnet", []), ("cours", {"id": "rien"}),
                           ("cours", {"id": "dahl", "etape": 9}), ("cours", {"pas": 5}), ("cours", {"minuteur": -1})]:
            self.assertEqual(self.post(path, body)[0], 400, body)
        self.assertEqual(self.post("cours", {"id": "dahl"}, "text/plain")[0], 404)
        self.assertEqual(self.get("recettes.json")["carnet"], [])
        self.assertIsNone(self.get("etat.json")["cours"])

    def test_cooking_is_shared_and_stays_in_bounds(self):
        self.post("cours", {"id": "dahl", "pers": 4})
        for _ in range(5):
            self.post("cours", {"pas": 1})
        self.assertEqual(self.get("etat.json")["cours"], {"id": "dahl", "etape": 1, "pers": 4})
        for _ in range(5):
            self.post("cours", {"pas": -1})
        self.assertEqual(self.get("etat.json")["cours"]["etape"], -1)
        self.assertIn("300 g lentilles", self.get("ecran"))
        self.post("cours", {"fin": True})
        self.assertIsNone(self.get("etat.json")["cours"])

    def test_screen_text_fits_the_oled(self):
        self.assertIn("#Atelier", self.get("ecran"))
        self.post("cours", {"id": "dahl", "etape": 0})
        self.post("cours", {"minuteur": 1, "nom": "Pâtes"})
        text = self.get("ecran")
        self.assertTrue(text.isascii())
        self.assertTrue(text.startswith("@0\n#0:01\nPates\n#Etape 1/2\n"))
        rows = 0
        for line in text.splitlines()[1:]:
            rows = 0 if line.startswith("#") else rows + 1
            self.assertLessEqual(len(line.lstrip("#")), 21)
            self.assertLessEqual(rows, 4)
        time.sleep(1.1)
        self.assertTrue(self.get("ecran").startswith("@1\n#C'EST PRET\n"))
        timer = self.get("etat.json")["minuteurs"][0]
        self.post("cours", {"arreter": timer["id"]})
        self.assertEqual(self.get("etat.json")["minuteurs"], [])


if __name__ == "__main__":
    unittest.main()
