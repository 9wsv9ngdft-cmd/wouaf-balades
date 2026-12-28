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
        shutil.copy(os.path.join(SOURCE, "produits.json"), self.dir)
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
        self.assertEqual(self.get("ecran.json")["cours"]["ingredients"], ["300 g lentilles corail", "sel"])
        self.post("cours", {"fin": True})
        self.assertIsNone(self.get("etat.json")["cours"])

    def test_wall_screen(self):
        self.assertEqual(self.get("ecran.json"), {"cours": None, "minuteurs": []})
        self.assertEqual(self.get("liste.json"), [{"id": "dahl", "nom": "Dahl", "univers": "quotidien", "minutes": 30, "repos": 0, "favori": False, "manque": 1}])
        self.post("cours", {"id": "dahl", "etape": 1})
        self.post("cours", {"minuteur": 1, "nom": "Pâtes"})
        screen = self.get("ecran.json")
        self.assertEqual(screen["cours"], {"id": "dahl", "nom": "Dahl", "pers": 2, "portion": "personnes", "etape": 1, "total": 2,
                                           "texte": "Cuire à feu doux.", "durees": [15], "ingredients": []})
        time.sleep(1.1)
        timer = self.get("ecran.json")["minuteurs"][0]
        self.assertLessEqual(timer["reste"], 0)
        self.post("cours", {"arreter": timer["id"]})
        self.assertEqual(self.get("ecran.json")["minuteurs"], [])

    def test_fridge(self):
        def dahl():
            return next(r for r in self.get("frigo.json")["recettes"] if r["id"] == "dahl")
        self.assertEqual((dahl()["manque"], dahl()["absents"]), (["lentilles corail"], [0]))  # le sel est là d'office
        before = self.get("etat.json")
        self.assertEqual(self.post("frigo", {"produit": "lentilles-corail", "la": True})[0], 200)
        self.assertEqual((dahl()["manque"], dahl()["prend"]), ([], ["lentilles-corail"]))
        after = self.get("etat.json")
        self.assertEqual(after["carnet"], before["carnet"])
        self.assertGreater(after["frigo"], before["frigo"])
        self.post("frigo", {"produit": "sel", "la": False})
        for body in ({"produit": "rien", "la": True}, {"produit": "sel", "la": 1}, {"produit": [], "la": True}, {}):
            self.assertEqual(self.post("frigo", body)[0], 400, body)
        self.stop()
        path = os.path.join(self.dir, "carnet.json")
        with open(path) as f:
            saved = json.load(f)
        saved["frigo"]["epinards"] = "2026-01-01"
        with open(path, "w") as f:
            json.dump(saved, f)
        self.start()
        self.assertEqual(dahl()["manque"], ["sel"])
        spinach = next(p for p in self.get("frigo.json")["produits"] if p["id"] == "epinards")
        self.assertTrue(spinach["finir"])

    def test_every_supplied_ingredient_is_recognised(self):
        code = "import atelier, json, sys; print(json.dumps([i['nom'] for r in json.load(open(sys.argv[1])) for i in r['ingredients'] if atelier.needs(i['nom']) is None]))"
        out = subprocess.run([sys.executable, "-c", code, os.path.join(SOURCE, "recettes.json")], cwd=self.dir, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [])

    def test_recipe_sheet_follows_the_portions(self):
        def sheet(query):
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/atelier/recette.json?{query}", timeout=5) as r:
                return json.load(r)
        self.assertEqual(sheet("id=dahl&pers=3")["ingredients"][0], "225 g lentilles corail")
        for query in ("id=rien", "id=dahl&pers=99", "id=dahl&pers=x"):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                sheet(query)
            caught.exception.close()


if __name__ == "__main__":
    unittest.main()
