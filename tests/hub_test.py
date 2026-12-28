"""Hub du Mac (python3 tests/hub_test.py) : agenda, et vue d'ensemble des oiseaux avec un faux BirdNET-Go."""
import json
import os
import sys
import tempfile
import unittest
from datetime import date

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


if __name__ == "__main__":
    unittest.main()
