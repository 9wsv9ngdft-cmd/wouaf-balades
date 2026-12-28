"""python3 tests/guetteur_test.py (il faut numpy et pillow ; le modèle d'image n'est pas nécessaire)."""

import json
import os
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mac"))
import guetteur as g

rng = np.random.default_rng(1)
DECOR = np.kron(rng.integers(60, 170, (30, 40, 3)), np.ones((20, 20, 1))).astype(np.int16)


def scene(person=None, parcel=None, light=0):
    """Un jardin 800 × 600, un peu de bruit, avec ou sans quelqu'un."""
    a = np.clip(DECOR + light + rng.integers(-5, 6, DECOR.shape), 0, 255).astype(np.uint8)
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    if parcel:
        d.rectangle((parcel, 450, parcel + 90, 520), fill=(225, 190, 130))
    if person is not None:
        d.rectangle((person, 200, person + 120, 540), fill=(20, 20, 30))
    im.person = person
    return im


def eye(im):
    """Fausse reconnaissance : la vraie position de la personne."""
    return [] if im.person is None else [("personne", 0.9, (im.person / 800, 200 / 600, (im.person + 120) / 800, 540 / 600))]


class Passages(unittest.TestCase):
    def setUp(self):
        self.t, self.started, self.ended = 1_800_000_000.0, [], []
        self.w = g.Watcher(lambda im: self.eye(im), self.start, self.ended.append)
        self.eye = eye

    def start(self, e):
        e["id"] = len(self.started)
        self.started.append(e)

    def play(self, seconds, **k):
        for _ in range(int(seconds / 1.5)):
            self.w.see(scene(**k), self.t)
            self.t += 1.5

    def kinds(self):
        return [e["sorte"] for e in self.started]

    def test_personne(self):
        self.play(60)
        for x in range(0, 700, 60):
            self.play(1.5, person=x)
        self.play(60)
        self.assertEqual(self.kinds(), ["personne"])
        self.assertEqual(len(self.ended), 1)

    def test_deux_passages(self):
        self.play(60)
        for _ in range(2):
            self.play(9, person=300)
            self.play(60)
        self.assertEqual(self.kinds(), ["personne", "personne"])

    def test_colis_depose_puis_repris(self):
        self.play(60)
        self.play(9, person=300)
        self.play(90, parcel=330)
        self.assertEqual(self.kinds(), ["personne", "depot"])
        self.play(9, person=300, parcel=330)
        self.play(90)
        self.assertEqual(self.kinds(), ["personne", "depot", "personne", "repris"])

    def test_colis_loin_de_la_personne_ignore(self):
        self.play(60)
        self.play(9, person=0)
        self.play(60, parcel=650)
        self.assertEqual(self.kinds(), ["personne"])

    def test_lumiere(self):
        self.play(60)
        self.play(9, person=300)
        self.play(60, light=18)
        self.assertEqual(self.kinds(), ["personne"])

    def test_statue_du_decor(self):
        self.play(60)
        self.eye = lambda im: [("personne", 0.6, (0.7, 0.3, 0.8, 0.6))]
        self.w.last = None
        self.play(30)
        self.assertEqual(self.kinds(), [])

    def test_apparition_douteuse(self):
        self.play(60)
        self.eye = lambda im: [("personne", 0.5, eye(im)[0][2])] if im.person is not None else []
        self.play(1.5, person=300)
        self.play(30)
        self.assertEqual(self.kinds(), [])


class Page(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.store = g.Store(self.dir.name)
        self.guard = g.Web.guard = g.Guard(self.store, eye)
        self.sent = []
        self.guard.alert = lambda url, kind, t: self.sent.append(kind)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), g.Web)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.dir.cleanup()

    def ask(self, path, body=None, **headers):
        if body is not None:
            headers.setdefault("Content_Type", "application/json")
        req = urllib.request.Request(f"http://127.0.0.1:{self.srv.server_port}{path}", None if body is None else json.dumps(body).encode(), {k.replace("_", "-"): v for k, v in headers.items()})
        try:
            with urllib.request.urlopen(req) as r:
                raw = r.read()
                return r.status, json.loads(raw) if "json" in r.headers["Content-Type"] else raw
        except urllib.error.HTTPError as e:
            e.close()
            return e.code, None

    def event(self, kind, t=None):
        t = t or time.time()
        e = {"sorte": kind, "debut": t, "fin": t, "n": 1, "image": scene()}
        self.guard.start(e)
        return e["id"]

    def test_passage_photo_effacer(self):
        a, b = self.event("personne"), self.event("depot")
        self.assertNotEqual(a, b)
        etat = self.ask("/etat.json")[1]
        self.assertEqual([r["s"] for r in etat["l"]], ["depot", "personne"])
        self.assertEqual(self.ask(f"/photo/{a}.jpg")[1][:2], b"\xff\xd8")
        s = self.ask("/ecran.json")[1]
        self.assertTrue(s["personne"]["age"] < 5 and s["colis"] and s["n"] == 1 and s["chat"] is None)
        self.event("repris")
        self.assertEqual(self.ask("/ecran.json")[1]["colis"], "")
        self.ask("/effacer", {"id": a})
        self.assertEqual(self.ask(f"/photo/{a}.jpg")[0], 404)
        self.ask("/effacer", {"tout": True})
        self.assertEqual((self.ask("/etat.json")[1]["l"], os.listdir(self.store.photos)), ([], []))

    def test_vieux_passages_effaces(self):
        old = self.event("personne", time.time() - 8 * 86400)
        self.event("chat")
        self.assertEqual([r["s"] for r in self.store.events], ["chat"])
        self.assertFalse(os.path.exists(self.store.photo(old)))

    def test_alertes(self):
        self.store.set["ntfy"] = "https://exemple.invalid/secret"
        now = time.time()
        for dt in (0, 60, 700):
            self.event("personne", now + dt)
        self.event("chien")  # Roxy : pas d'alerte au départ
        self.event("depot")
        time.sleep(0.2)
        self.assertEqual(sorted(self.sent), ["depot", "personne", "personne"])
        self.assertNotIn("secret", json.dumps(self.ask("/etat.json")[1]))

    def test_reglages(self):
        r = self.ask("/reglages", {"alertes": {"chien": True, "x": True}, "masque": [0, 0, 99, "a"], "pause": 60, "ntfy": "http://pirate"})[1]
        self.assertTrue(r["alertes"]["chien"] and "x" not in r["alertes"] and 50 < r["pause"] <= 60 and not r["ntfy"])
        self.assertEqual(g.Store(self.dir.name).set["masque"], [0])
        self.assertEqual(g.masked(scene(), [0]).getpixel((50, 50)), (0, 0, 0))

    def test_image_retournee(self):
        self.assertTrue(self.ask("/ecran.json")[1]["miroir"])
        self.ask("/reglages", {"masque": [0, 10]})
        r = self.ask("/reglages", {"miroir": False})[1]
        self.assertEqual((r["miroir"], r["masque"]), (False, [7, 13]))
        self.assertEqual(self.ask("/reglages", {"miroir": False})[1]["masque"], [7, 13])
        # réglages d'avant : les zones suivent l'image, une seule fois
        old = {k: v for k, v in self.store.set.items() if k != "miroir"}
        self.store.write("reglages.json", old)
        for _ in range(2):
            self.assertEqual(g.Store(self.dir.name).set["masque"], [0, 10])

    def test_trop_chaude(self):
        g_, sent, now = g.Web.guard, [], time.time()
        g_.push = lambda *a, **k: sent.append(a[1:])
        self.store.set["ntfy"] = "https://exemple.invalid/secret"
        self.assertTrue(g_.resting(now))  # température encore inconnue
        g_.heat(66, now)
        self.assertFalse(g_.resting(now))
        self.assertTrue(g_.resting(now + 400))  # plus de nouvelles
        for temp in (80, 95, 78, 81):
            g_.heat(temp, now)
        time.sleep(0.1)
        self.assertEqual(len(sent), 1)
        self.assertIn("80 °C", sent[0][1])
        g_.heat(65, now)
        self.assertTrue(g_.resting(now) and g.Store(self.dir.name).set["arret"])  # ne repart pas toute seule
        self.assertEqual(self.ask("/etat.json")[1]["puce"], 65)
        self.assertFalse(self.ask("/reglages", {"pause": 0})[1]["arret"])
        self.assertFalse(g_.resting(time.time()))
        g_.heat(90, now)
        time.sleep(0.1)
        self.assertEqual(len(sent), 2)

    def test_alerte_sur_l_ecran(self):
        g_, now = g.Web.guard, time.time()
        g_.push = lambda *a, **k: None
        self.assertFalse(g_.camera(now)["pb"])  # vient de démarrer : on ne sait pas encore
        self.assertTrue(g_.camera(now + 400)["pb"])
        g_.heat(60, now)
        self.assertEqual(self.ask("/ecran.json")[1]["camera"], {"pb": False, "oeil": True, "t": "Tout va bien, puce à 60 °C.\nElle surveille l'entrée."})
        g_.heat(85, now)
        self.assertIn("85 °C", g_.camera(now)["t"])
        g_.heat(75, now)
        self.assertTrue(g_.camera(now)["pb"])  # encore trop chaude
        g_.heat(65, now)
        c = g_.camera(now)
        self.assertEqual((c["pb"], c["oeil"]), (False, False))  # arrêtée, mais plus en danger
        self.assertIn("Plus de nouvelles depuis", g_.camera(now + 400)["t"])

    def test_wifi_faible(self):
        g_, now = g.Web.guard, time.time()
        g_.heat(60, now)
        g_.signal(-83)
        self.assertFalse(g_.resting(now))
        g_.signal(-89)
        self.assertTrue(g_.resting(now))
        self.assertIn("Wi-Fi est trop faible", self.ask("/ecran.json")[1]["camera"]["t"])
        self.assertTrue(self.ask("/etat.json")[1]["faible"])
        g_.signal(-83)  # à peine mieux : on attend encore
        self.assertTrue(g_.resting(now))
        g_.signal(-75)
        self.assertFalse(g_.resting(now))
        self.assertFalse(self.ask("/ecran.json")[1]["camera"]["pb"])

    def test_plus_d_image(self):
        g_ = g.Web.guard
        g_.heat(55, time.time())
        g_.signal(-60)
        g_.blind = True
        try:
            c = self.ask("/ecran.json")[1]["camera"]
        finally:
            g_.blind = False
        self.assertTrue(c["pb"])
        self.assertIn("plus d'image", c["t"])
        self.assertFalse(self.ask("/ecran.json")[1]["camera"]["pb"])

    def test_debranchee_expres(self):
        g_, now = g.Web.guard, time.time()
        g_.push = lambda *a, **k: self.fail("aucune alerte")
        g_.store.set["ntfy"] = "https://exemple/x"
        g_.heat(60, now)
        self.assertTrue(self.ask("/reglages", {"debranchee": True})[1]["debranchee"])
        g_.heat(60, now + 60)  # pas encore débranchée : elle répond toujours
        self.assertIn("Tout va bien", g_.camera(now + 61)["t"])
        c = g_.camera(now + 40000)
        self.assertEqual((c["pb"], c["oeil"]), (False, False))
        self.assertIn("débranchée", c["t"])
        self.assertTrue(g.Store(self.dir.name).set["debranchee"])  # retenu si le Mac redémarre
        g_.heat(40, now + 40000)  # rallumée le lendemain
        self.assertFalse(g_.store.set["debranchee"])
        self.assertIn("Tout va bien", g_.camera(now + 40001)["t"])
        self.assertTrue(g_.camera(now + 40400)["pb"])  # la panne suivante se voit
        # bouton touché, mais jamais débranchée : oublié au bout d'un quart d'heure
        self.ask("/reglages", {"debranchee": True})
        g_.temp_at = now + 850
        g_.heat(60, now + 910)
        self.assertFalse(g_.store.set["debranchee"])
        # touché alors qu'elle ne répond déjà plus
        g_.temp_at = g_.since = now - 900
        self.assertTrue(g_.camera(now)["pb"])
        self.ask("/reglages", {"debranchee": True})
        self.assertFalse(self.ask("/ecran.json")[1]["camera"]["pb"])
        self.assertEqual(self.ask("/filmer", {"on": True})[1], {"t": "Elle est débranchée.", "on": False})

    def test_relais(self):
        """Le flux de la caméra arrive entier à ffmpeg par une adresse du Mac, puis la porte se referme."""
        import socket, threading
        cam = socket.create_server(("127.0.0.1", 0))
        asked = []

        def camera():
            c, _ = cam.accept()
            with c:
                asked.append(c.recv(999))
                c.sendall(b"HTTP/1.0 200 OK\r\n\r\n" + b"abc" * 90000)

        threading.Thread(target=camera, daemon=True).start()
        r = g.Relay(*cam.getsockname())
        with urllib.request.urlopen(r.url + "/son.wav", timeout=5) as a:
            self.assertEqual(a.read(), b"abc" * 90000)
        self.assertTrue(asked[0].startswith(b"GET /son.wav "))
        cam.close()
        with self.assertRaises(OSError):  # caméra muette : ffmpeg le sait tout de suite
            urllib.request.urlopen(r.url, timeout=5)
        r.close()
        time.sleep(1.5)
        self.assertEqual(r.door.fileno(), -1)

    def test_enregistrer(self):
        """ffmpeg est remplacé par un petit programme qui attend « q » : la vraie commande est essayée à la main, avec une fausse caméra."""
        g_ = g.Web.guard
        fake = "import sys; f = open(sys.argv[1], 'wb'); sys.stdin.read(1); f.write(b'0123456789' * 200)"
        g_.film.command = lambda host, sound, out: [sys.executable, "-c", fake, out]
        with unittest.mock.patch.object(g, "ipv4", lambda u: "http://127.0.0.1:80/"):
            self.assertTrue(self.ask("/filmer", {"on": True})[1]["on"])
            self.assertTrue(self.ask("/ecran.json")[1]["film"])
            time.sleep(1)
            self.ask("/filmer", {"on": False})
            for _ in range(50):
                if not g_.film.job:
                    break
                time.sleep(0.1)
            r = self.ask("/etat.json")[1]
            self.assertEqual((r["film"]["on"], r["film"]["erreur"], len(r["videos"])), (False, "", 1))
            path = f"/video/{r['videos'][0]['id']}.mp4"
            for ask, want in (("bytes=0-1", (206, b"01")), ("bytes=1995-", (206, b"56789")), ("bytes=-3", (206, b"789")), ("bytes=5000-", (416, b""))):
                q = urllib.request.Request(f"http://127.0.0.1:{self.srv.server_port}{path}", headers={"Range": ask})
                try:
                    with urllib.request.urlopen(q) as a:
                        got = a.status, a.read()
                except urllib.error.HTTPError as x:
                    got = x.code, x.read()
                self.assertEqual(got, want)
            self.ask("/effacer", {"tout": True})
            self.assertEqual(len(self.ask("/etat.json")[1]["videos"]), 1)  # « toutes les photos » ne touche pas les vidéos
            # trop chaude : l'enregistrement s'arrête, et ne repart pas
            self.ask("/filmer", {"on": True})
            time.sleep(0.5)
            g_.heat(85, time.time())
            time.sleep(1)
            self.assertFalse(g_.film.job)
            self.assertIn("trop chaude", self.ask("/filmer", {"on": True})[1]["t"])
            self.assertEqual(self.ask("/etat.json")[1]["film"]["on"], False)
        self.ask("/effacer", {"video": r["videos"][0]["id"]})
        self.assertNotIn(r["videos"][0]["id"], [v["id"] for v in self.ask("/etat.json")[1]["videos"]])

    def test_petite_video(self):
        """Vrai ffmpeg : 10 s avant, 10 s après, à la vraie vitesse, avec les seules images de la surveillance."""
        import io, subprocess
        c, t0 = self.guard.clips, time.time() - 100
        out = io.BytesIO()
        scene().save(out, "JPEG")
        e = None
        for n in range(80):  # une image par seconde ; quelqu'un de 30 à 35 s
            t = t0 + n
            c.add(out.getvalue(), t)
            if n == 30:
                e = {"sorte": "personne", "debut": t, "fin": t, "n": 1, "image": scene()}
                self.guard.start(e)
            elif n in range(31, 36):
                e["fin"] = t
            c.tick(t)
            self.assertLess(len(c.ring), 13)
        self.assertEqual(c.jobs, [])
        for _ in range(100):
            row = self.ask("/etat.json")[1]["l"][0]
            if row.get("v"):
                break
            time.sleep(0.1)
        path = f"/passage/{e['id']}.mp4"
        self.assertEqual(self.ask(path)[1][4:8], b"ftyp")
        info = subprocess.run([g.FFMPEG, "-i", self.store.clip(e["id"])], capture_output=True, text=True).stderr
        self.assertRegex(info, r"Duration: 00:00:2[67]")
        self.event("depot")  # pas de vidéo pour un objet : le geste est dans celle de la personne
        self.assertEqual(c.jobs, [])
        # surveillance arrêtée en plein passage : la vidéo s'arrête là, plus rien en mémoire
        c.add(out.getvalue(), t0 + 90)
        c.add(out.getvalue(), t0 + 91)
        b = self.event("chat", t0 + 91)
        self.ask("/effacer", {"id": b})  # et effacé avant que la vidéo soit prête
        c.reset()
        self.assertEqual((c.jobs, len(c.ring)), ([], 0))
        time.sleep(1.5)
        self.assertEqual(os.listdir(self.store.clips), [f"{e['id']}.mp4"])
        self.ask("/effacer", {"id": e["id"]})
        self.assertEqual((self.ask(path)[0], os.listdir(self.store.clips)), (404, []))

    def test_autre_site_refuse(self):
        self.assertEqual(self.ask("/etat.json", Host="pirate.example")[0], 403)
        self.assertEqual(self.ask("/effacer", {"tout": True}, Origin="https://pirate.example")[0], 403)
        self.assertEqual(self.ask("/effacer", {"tout": True}, Content_Type="text/plain")[0], 403)
        self.assertEqual(self.ask("/photo/..%2f..%2freglages.json")[0], 404)
        self.assertEqual(self.ask("/")[0], 200)


if __name__ == "__main__":
    unittest.main()
