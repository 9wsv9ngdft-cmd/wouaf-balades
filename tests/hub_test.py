"""Hub du Mac (python3 tests/hub_test.py) : agenda, et vue d'ensemble des oiseaux avec un faux BirdNET-Go."""
import json
import os
import sys
import tempfile
import threading
import unittest
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mac"))
import hub  # noqa: E402

PIE, MERLE = "Pica pica", "Turdus merula"
HEARD = {  # jour -> espèce -> {heure: nombre}
    "2026-12-25": {PIE: {9: 2}},
    "2026-12-26": {PIE: {9: 3, 16: 1}},
    "2026-12-27": {PIE: {10: 1}, MERLE: {8: 4}},
}
NAMES = {PIE: "Pie bavarde", MERLE: "Merle noir"}


def ask(path):
    if path.startswith("analytics/species/summary"):
        return [{"scientific_name": PIE, "first_heard": "2026-12-25 09:01:00"}, {"scientific_name": MERLE, "first_heard": "2026-12-27 08:01:00"}]
    if path.startswith("analytics/species/daily"):
        return [
            {"scientific_name": s, "common_name": NAMES[s], "hourly_counts": [h.get(i, 0) for i in range(24)], "latest_heard": f"{max(h):02d}:42:10"}
            for s, h in HEARD.get(path[-10:], {}).items()
        ]
    if path.startswith("detections?"):
        return {"data": [{"id": 7, "scientificName": PIE, "confidence": 0.8}, {"id": 5, "scientificName": PIE, "confidence": 0.974}]}
    raise OSError(path)


class Agenda(unittest.TestCase):
    sent = date(2026, 12, 27)

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.addCleanup(setattr, hub, "FILE", hub.FILE)
        hub.FILE = os.path.join(self.dir.name, "agenda.json")

    def test_two_weeks_survive_a_missed_morning(self):
        hub.save(hub.received({"jours": {"2026-12-27": ["09:00 Dentiste"], "2026-12-28": ["00:00 Férié", "18:30 Judo"], "2026-12-29": []}}), self.sent)
        self.assertEqual(hub.read(self.sent), {"old": False, "l": [{"h": "9 h 00", "t": "Dentiste"}], "age": 0})
        tomorrow = hub.read(date(2026, 12, 28))
        self.assertEqual((tomorrow["old"], tomorrow["age"], [x["h"] for x in tomorrow["l"]]), (False, 1, ["Toute la journée", "18 h 30"]))
        self.assertEqual(hub.read(date(2026, 12, 29)), {"old": False, "l": [], "age": 2})  # rien de prévu
        self.assertTrue(hub.read(date(2026, 12, 30))["old"])  # jour jamais reçu

    def test_old_shortcut_only_changes_today(self):
        today = date.today()
        hub.save({today.isoformat(): [], "2999-01-01": hub.parse("Fête")})
        hub.save(hub.received({"agenda": "09:00 Dentiste || Courses"}))
        self.assertEqual([x["t"] for x in hub.read()["l"]], ["Dentiste", "Courses"])
        self.assertEqual(len(hub.read(date(2999, 1, 1))["l"]), 1)
        hub.save(hub.received({"jours": {"2999-01-01": []}}))  # rendez-vous supprimé
        self.assertEqual(hub.read(date(2999, 1, 1))["l"], [])

    def test_file_of_the_previous_version(self):
        self.assertEqual(hub.read(self.sent), {"old": True, "l": [], "age": None})
        with open(hub.FILE, "w", encoding="utf-8") as f:
            json.dump({"day": "2026-12-27", "l": [{"h": "9 h 00", "t": "Dentiste"}]}, f)
        self.assertEqual(len(hub.read(self.sent)["l"]), 1)
        self.assertTrue(hub.read(date(2026, 12, 28))["old"])

    def test_bad_date(self):
        for bad in ({"jours": {"demain": []}}, {"jours": {"2026-12-27": None}}, {"jours": 3}):
            with self.assertRaises((ValueError, TypeError, AttributeError)):
                hub.received(bad)


class Overview(unittest.TestCase):
    today = date(2026, 12, 27)

    def setUp(self):
        hub.Birds.ask = staticmethod(ask)
        hub.Birds.kept, hub.Birds.begin = {}, (0, None)

    def test_day(self):
        x = hub.overview("jour", 0, self.today, 11)
        self.assertEqual((x["t"], x["n"], x["k"], x["now"], x["avant"]), ("Aujourd'hui", 5, 2, 11, True))
        self.assertEqual([(s["n"], s["c"], s["new"]) for s in x["sp"]], [("Merle noir", 4, True), ("Pie bavarde", 1, False)])
        self.assertEqual(x["f"], "La plus entendue : merle noir, surtout entre 8 h et 9 h, première fois : merle noir")

    def test_first_day_has_no_past_and_nothing_new(self):
        x = hub.overview("jour", 2, self.today, 11)
        self.assertEqual((x["t"], x["n"], x["avant"], x["sp"][0]["new"]), ("Vendredi 25 décembre", 2, False, False))

    def test_week_month_year(self):
        w = hub.overview("semaine", 0, self.today, 11)
        self.assertEqual((w["sum"], w["des"], w["now"]), ([0, 0, 0, 0, 2, 4, 5], 4, 6))
        self.assertEqual(w["lab"][0], [0, "lun 21"])
        m = hub.overview("mois", 0, self.today, 11)
        self.assertEqual((m["t"], len(m["sum"]), m["sum"][24:27], m["now"]), ("Décembre 2026", 31, [2, 4, 5], 26))
        y = hub.overview("annee", 0, self.today, 11)
        self.assertEqual((y["t"], y["sum"], y["des"]), ("Année 2026", [0] * 11 + [11], 11))

    def test_before_listening(self):
        x = hub.overview("semaine", 1, self.today, 11)
        self.assertEqual((x["t"], x["n"], x["sp"], x["f"]), ("Du 14 au 20 décembre", 0, [], ""))

    def test_story(self):
        x = hub.species_story(PIE, self.today)
        self.assertEqual((x["c"], x["j"], x["d"], x["l"], x["id"], x["p"]), (7, 3, "le 25 décembre", "aujourd'hui à 10 h 42", 5, 97))
        self.assertEqual((x["h"][9], x["h"][10], x["h"][16]), (5, 1, 1))
        self.assertEqual(hub.species_story("Corvus corone", self.today)["c"], 0)


class FakeHouse(BaseHTTPRequestHandler):
    """Home Assistant : l'historique des watts, clé exigée, et la liste de ce qu'on lui demande."""
    points, calls, covers = [], [], []

    def do_GET(self):
        FakeHouse.calls.append((self.command, self.path))
        if self.headers["Authorization"] != "Bearer aaa.bbb.ccc":
            self.send_response(401)
            return self.end_headers()
        if self.path.startswith("/api/states"):
            found = self.covers if self.path == "/api/states" else next((c for c in self.covers if self.path == "/api/states/" + c["entity_id"]), None)
            self.send_response(404 if found is None else 200)
            self.end_headers()
            return self.wfile.write(json.dumps(found).encode())
        iso = lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()
        start = iso(self.path.split("/period/")[1].split("?")[0])
        end = iso(parse_qs(urlsplit(self.path).query)["end_time"][0])
        before = [p for p in self.points if p[0] <= start][-1:]
        rows = [(start, w) for _, w in before] + [p for p in self.points if start < p[0] <= end]
        raw = json.dumps([[{"state": str(w), "last_changed": datetime.fromtimestamp(t, timezone.utc).isoformat()} for t, w in rows]] if rows else []).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


class Laundry(unittest.TestCase):
    T = 1798700000

    def setUp(self):
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeHouse)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.dir = tempfile.TemporaryDirectory()
        hub.HA, hub.HA_KEY = f"http://127.0.0.1:{self.srv.server_port}", os.path.join(self.dir.name, "cle-ha")
        with open(hub.HA_KEY, "w") as f:
            f.write("aaa.bbb.ccc\n")
        FakeHouse.calls = []
        self.fresh()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.dir.cleanup()

    def fresh(self):
        hub.House.washer, hub.House.since = hub.Washer(), 0

    def at(self, minute):
        """(watts, état, départ, fin) à cette minute, départ et fin en minutes."""
        x = hub.House.read(self.T + minute * 60).split()
        m = lambda v: None if v == "0" else (int(v) - self.T) // 60
        return x[0], int(x[3]), m(x[4]), m(x[5])

    def cycle(self):
        FakeHouse.points = [(self.T + m * 60, w) for m, w in [(-600, 0.4), (0, 60), (30, 1100), (40, 3), (45, 900), (120, 0.4)]]

    def test_whole_cycle_step_by_step(self):
        self.cycle()
        self.assertEqual(self.at(-5), ("0.4", 0, None, None))
        self.assertEqual(self.at(2)[:2], ("60.0", 0))
        self.assertEqual(self.at(4), ("60.0", 1, 0, None))
        self.assertEqual(self.at(44), ("3.0", 1, 0, None))  # une pause courte n'est pas la fin
        self.assertEqual(self.at(129), ("0.4", 1, 0, None))
        self.assertEqual(self.at(131), ("0.4", 2, 0, 120))
        self.assertEqual(self.at(131 + 6 * 60)[1], 0)

    def test_same_answer_after_a_restart(self):
        self.cycle()
        for minute in range(-10, 200, 7):
            step = self.at(minute)
            kept = hub.House.washer, hub.House.since
            self.fresh()
            self.assertEqual(self.at(minute), step, minute)
            hub.House.washer, hub.House.since = kept

    def test_next_load_within_the_hour_is_a_new_cycle(self):
        FakeHouse.points = [(self.T + m * 60, w) for m, w in [(-600, 0), (0, 60), (60, 0), (90, 60), (120, 0), (300, 60)]]
        self.assertEqual(self.at(100)[1:3], (1, 90))
        self.assertEqual(self.at(140)[1:], (2, 90, 120))
        self.assertEqual(self.at(310)[1:3], (1, 300))

    def test_silent_plug_is_neither_a_start_nor_an_end(self):
        FakeHouse.points = [(self.T, 0), (self.T + 60, 60), (self.T + 1200, "unavailable")]
        self.assertEqual(self.at(60), ("nan", 1, 1, None))

    def test_no_key_bad_key_or_nobody_home(self):
        self.cycle()
        with open(hub.HA_KEY, "w") as f:
            f.write("autre")
        self.assertIsNone(hub.House.read())
        os.remove(hub.HA_KEY)
        FakeHouse.calls = []
        self.assertIsNone(hub.House.read())
        self.assertEqual(FakeHouse.calls, [])

    def test_line_without_the_screen(self):
        self.cycle()
        hub.ECRAN = "http://127.0.0.1:9/capteurs"
        hub.Sensors.raw, hub.Sensors.again, hub.Sensors.house_again = b"", 0, 0
        self.assertEqual(len(hub.Sensors.read().split()), 11)
        self.assertTrue(FakeHouse.calls and all(c == "GET" and p.startswith("/api/history/period/") for c, p in FakeHouse.calls))

    def cover(self, state, pos=None):
        FakeHouse.covers = [
            {"entity_id": "cover.brut", "state": "unknown", "attributes": {"friendly_name": "Volet fenêtre salon"}},
            {"entity_id": "cover.volet_fenetre_du_salon", "state": state, "attributes": {"friendly_name": "Volet fenêtre du salon", **({} if pos is None else {"current_position": pos})}},
        ]

    def test_shutter(self):
        hub.Shutter.entity, hub.Shutter.asked = "", 0
        FakeHouse.covers = [{"entity_id": "cover.brut", "state": "open", "attributes": {"friendly_name": "Volet fenêtre salon"}}]
        self.assertEqual(hub.Shutter.read(), {"etat": "absent"})  # le volet brut ne sait pas où il en est : pas lui
        hub.Shutter.asked = 0
        for state, pos, want in [("open", 100, {"etat": "ouvert", "pos": 100}), ("open", 42, {"etat": "ouvert", "pos": 42}), ("closing", 60, {"etat": "descend", "pos": 60}), ("closed", None, {"etat": "ferme", "pos": 0}),
                                 ("opening", None, {"etat": "monte"}), ("unknown", 50, {"etat": "inconnu"}), ("unavailable", None, {"etat": "panne"})]:
            self.cover(state, pos)
            self.assertEqual(hub.Shutter.read(), want)
        self.assertTrue(all(c == "GET" for c, _ in FakeHouse.calls))
        FakeHouse.covers = []
        self.assertEqual(hub.Shutter.read(), {"etat": "absent"})
        self.cover("open", 100)
        hub.Shutter.asked = 0
        hub.Shutter.read()
        hub.HA = "http://127.0.0.1:9"
        self.assertEqual(hub.Shutter.read(), {"etat": "muet"})
        os.remove(hub.HA_KEY)
        self.assertEqual(hub.Shutter.read(), {"etat": "absent"})


class Scenes(unittest.TestCase):
    def test_tree_only_at_christmas(self):
        with tempfile.TemporaryDirectory() as d:
            hub.SCENES = d
            os.mkdir(os.path.join(d, "sapin"))
            for p, raw in (("3d-jour-clair.jpg", b"sans"), ("sapin/3d-jour-clair.jpg", b"avec")):
                with open(os.path.join(d, p), "wb") as f:
                    f.write(raw)
            got = [hub.scene("3d-jour-clair.jpg", date(*x)) for x in ((2026, 11, 30), (2026, 12, 1), (2027, 1, 10), (2027, 1, 11))]
            self.assertEqual(got, [b"sans", b"avec", b"avec", b"sans"])
            self.assertIsNone(hub.scene("3d-nuit-clair.jpg"))
        for bad in ("/maison3d/../cle-ha", "/maison3d/3d-jour-clair.jpg/..", "/maison3d/sapin/3d-jour-clair.jpg", "/maison3d/cle-ha"):
            self.assertIsNone(hub.SCENE.fullmatch(bad))


if __name__ == "__main__":
    unittest.main()
