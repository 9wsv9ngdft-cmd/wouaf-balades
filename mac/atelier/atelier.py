#!/usr/bin/env python3
"""L'Atelier Végétal : le carnet de recettes de la maison, servi par le Mac aux téléphones et au petit écran de la cuisine.

Python seul, rien à installer, aucune sortie sur Internet. Tout le monde voit la même recette en cours et les mêmes minuteurs.

  GET  /atelier/               la page
  GET  /atelier/recettes.json  { recettes, carnet, favoris }
  GET  /atelier/etat.json      { version, carnet (numéro), cours: { id, etape, pers } | null, minuteurs: [{ id, nom, reste }] }
  GET  /atelier/ecran          texte sans accents pour l'écran OLED (voir screen_text)
  POST /atelier/carnet         { recette: {…} } | { supprimer: id } | { favori: id, oui: true | false }
  POST /atelier/cours          { id, etape?, pers? } | { pas: 1 | -1 } | { fin: true }
                               | { minuteur: secondes, nom? } | { arreter: numéro }

Les recettes livrées sont dans recettes.json ; le carnet et les favoris dans ~/.atelier/carnet.json (jamais écrasé).
"""

import hashlib
import ipaddress
import json
import os
import re
import sys
import textwrap
import threading
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

PORT = int(os.environ.get("ATELIER_PORT", "8104"))
HERE = os.path.dirname(os.path.abspath(__file__))
NOTEBOOK = os.path.expanduser(os.environ.get("ATELIER_CARNET", "~/.atelier/carnet.json"))
FILES = {
    "/atelier/": ("index.html", "text/html; charset=utf-8"),
    "/atelier/manifest.json": ("manifest.json", "application/manifest+json"),
    "/atelier/icone.png": ("icone.png", "image/png"),
}
MAX_BODY = 40_000
MAX_RECIPES = 500
MAX_TIMERS = 8
RINGING = 120  # un minuteur fini sonne 2 minutes au plus, puis s'efface
IDLE = 6 * 3600  # une recette oubliée se ferme toute seule
COLS, ROWS = 21, 4  # l'écran OLED 128 x 64, sous le titre


def text(value, limit, needed=True):
    if not isinstance(value, str):
        raise ValueError
    value = value.strip()
    if len(value) > limit or (needed and not value):
        raise ValueError
    return value


def number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise ValueError
    return value


def clean_recipe(raw):
    """Une recette du carnet : seulement les champs connus, avec des tailles raisonnables."""
    if not isinstance(raw, dict):
        raise ValueError
    ingredients, steps = raw.get("ingredients"), raw.get("etapes")
    if not isinstance(ingredients, list) or not isinstance(steps, list) or not 1 <= len(steps) <= 40 or len(ingredients) > 60:
        raise ValueError
    key = raw.get("id") or f"perso-{time.time_ns() // 1_000_000:x}"
    if not isinstance(key, str) or not re.fullmatch(r"perso-[0-9a-z-]{1,40}", key):
        raise ValueError
    recipe = {
        "id": key,
        "nom": text(raw.get("nom"), 80),
        "emoji": text(raw.get("emoji", ""), 8, False) or "🌱",
        "univers": "perso",
        "minutes": int(number(raw.get("minutes", 30), 1, 2000)),
        "pers": int(number(raw.get("pers", 2), 1, 30)),
        "ingredients": [],
        "etapes": [],
    }
    for item in ingredients:
        line = {"nom": text(item["nom"], 120)}
        if item.get("q") is not None:
            line["q"] = number(item["q"], 0, 100_000)
        if item.get("u"):
            line["u"] = text(item["u"], 30)
        recipe["ingredients"].append(line)
    for item in steps:
        step = {"texte": text(item["texte"], 600)}
        if item.get("min"):
            step["min"] = number(item["min"], 0.1, 1440)
        recipe["etapes"].append(step)
    return recipe


def plain(value):
    """Le petit écran ne connaît que l'ASCII."""
    value = value.replace("œ", "oe").replace("Œ", "OE").replace("’", "'").replace("½", "1/2").replace("¼", "1/4").replace("°", " deg")
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", value).strip()


class Workshop:
    def __init__(self):
        with open(os.path.join(HERE, "recettes.json"), encoding="utf-8") as f:
            self.recipes = json.load(f)
        self.lock = threading.RLock()
        self.current = None
        self.touched = 0.0
        self.timers = []
        self.count = 0
        self.notebook, self.favorites = [], []
        self.edition = 1
        try:
            with open(NOTEBOOK, encoding="utf-8") as f:
                saved = json.load(f)
            self.notebook, self.favorites = saved["carnet"], saved["favoris"]
        except FileNotFoundError:
            pass
        # un fichier abîmé arrête le programme : mieux qu'un carnet vide enregistré par-dessus

    def save(self, notebook, favorites):
        os.makedirs(os.path.dirname(NOTEBOOK), exist_ok=True)
        temporary = NOTEBOOK + ".nouveau"
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump({"carnet": notebook, "favoris": favorites}, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, NOTEBOOK)
        self.notebook, self.favorites = notebook, favorites
        self.edition += 1

    def find(self, key):
        return next((r for r in self.recipes + self.notebook if r["id"] == key), None)

    def all(self):
        with self.lock:
            return {"recettes": self.recipes, "carnet": self.notebook, "favoris": self.favorites}

    def tidy(self):
        now = time.monotonic()
        self.timers = [t for t in self.timers if t["end"] > now - RINGING]
        if self.current and now - self.touched > IDLE and not self.timers:
            self.current = None

    def state(self):
        with self.lock:
            self.tidy()
            now = time.monotonic()
            return {
                "version": VERSION,
                "carnet": self.edition,
                "cours": dict(self.current) if self.current else None,
                "minuteurs": [{"id": t["id"], "nom": t["name"], "reste": round(t["end"] - now, 1)} for t in self.timers],
            }

    def change_notebook(self, order):
        with self.lock:
            notebook, favorites = list(self.notebook), list(self.favorites)
            answer = {"ok": True}
            if "recette" in order:
                recipe = clean_recipe(order["recette"])
                place = next((i for i, r in enumerate(notebook) if r["id"] == recipe["id"]), None)
                if place is not None:
                    notebook[place] = recipe
                elif len(notebook) < MAX_RECIPES:
                    notebook.append(recipe)
                else:
                    raise ValueError
                answer["id"] = recipe["id"]
                if self.current and self.current["id"] == recipe["id"]:
                    self.current["etape"] = min(self.current["etape"], len(recipe["etapes"]) - 1)
            elif "supprimer" in order:
                key = order["supprimer"]
                if not any(r["id"] == key for r in notebook):
                    raise ValueError
                notebook = [r for r in notebook if r["id"] != key]
                favorites = [f for f in favorites if f != key]
                if self.current and self.current["id"] == key:
                    self.current = None
            else:
                key = order["favori"]
                if not self.find(key) or not isinstance(order["oui"], bool):
                    raise ValueError
                favorites = [f for f in favorites if f != key] + ([key] if order["oui"] else [])
            self.save(notebook, favorites)
            return answer

    def cook(self, order):
        with self.lock:
            self.tidy()
            if "id" in order:
                recipe = self.find(order["id"])
                if not recipe:
                    raise ValueError
                step = int(number(order.get("etape", 0), -1, len(recipe["etapes"]) - 1))  # -1 = les ingrédients
                people = int(number(order.get("pers", recipe["pers"]), 1, 30))
                self.current = {"id": recipe["id"], "etape": step, "pers": people}
            elif "pas" in order:
                if order["pas"] not in (1, -1) or isinstance(order["pas"], bool):
                    raise ValueError
                if self.current:
                    last = len(self.find(self.current["id"])["etapes"]) - 1
                    self.current["etape"] = max(-1, min(last, self.current["etape"] + order["pas"]))
            elif "minuteur" in order:
                seconds = number(order["minuteur"], 1, 86_400)
                if len(self.timers) >= MAX_TIMERS:
                    raise ValueError
                self.count += 1
                name = text(order.get("nom", "Minuteur"), 60)
                self.timers.append({"id": self.count, "name": name, "end": time.monotonic() + seconds})
            elif "arreter" in order:
                self.timers = [t for t in self.timers if t["id"] != order["arreter"]]
            elif order.get("fin") is True:
                self.current = None
                self.timers = []
            else:
                raise ValueError
            self.touched = time.monotonic()
            return self.state()

    def screen_text(self):
        """Ligne 1 : « @1 » si un minuteur sonne, sinon « @0 ». Puis, comme /ecran de Wouaf, « #Titre » = nouvel écran, et ses lignes."""
        with self.lock:
            state = self.state()
            ringing = any(t["reste"] <= 0 for t in state["minuteurs"])
            out = [f"@{int(ringing)}"]
            recipe = self.find(state["cours"]["id"]) if state["cours"] else None
        for timer in sorted(state["minuteurs"], key=lambda t: t["reste"])[:1]:
            left = max(0, int(timer["reste"] + 0.99))
            clock = f"{left // 3600}:{left // 60 % 60:02d}:{left % 60:02d}" if left >= 3600 else f"{left // 60}:{left % 60:02d}"
            out += ["#C'EST PRET" if left == 0 else f"#{clock}", *wrap(timer["nom"])[:ROWS]]
        if not recipe:
            return "\n".join(out if len(out) > 1 else out + ["#Atelier", "Choisis une recette", "sur ton telephone"]) + "\n"
        step = state["cours"]["etape"]
        if step < 0:
            title = "Ingredients"
            lines = [line for item in recipe["ingredients"] for line in wrap(quantity(item, state["cours"]["pers"] / recipe["pers"]))]
        else:
            title = f"Etape {step + 1}/{len(recipe['etapes'])}"
            lines = wrap(recipe["etapes"][step]["texte"])
        for start in range(0, max(1, len(lines)), ROWS):
            out += [f"#{title}", *lines[start:start + ROWS]]
        return "\n".join(out) + "\n"


def scaled(value, ratio):
    """Même arrondi que la page (arrondi) : un quart, une demie ou un compte rond."""
    if ratio == 1:
        return value
    value *= ratio
    step = 5 if value >= 100 else 1 if value >= 20 else 0.5 if value >= 3 else 0.25
    return value if value < 0.25 else int(value / step + 0.5) * step


def quantity(item, ratio):
    parts = []
    if item.get("q") is not None:
        value = scaled(item["q"], ratio)
        parts.append(f"{value:.0f}" if value >= 20 else f"{value:.2f}".rstrip("0").rstrip("."))
    if item.get("u"):
        parts.append(item["u"])
    words = " ".join(parts + [item["nom"]])
    return re.sub(r"\((s|x)\)", r"\1" if scaled(item.get("q") or 0, ratio) >= 2 else "", words)  # « 1 gousse », « 2 gousses »


def wrap(value):
    return textwrap.wrap(plain(value), COLS) or [""]


with open(os.path.join(HERE, "app", "index.html"), "rb") as f:
    PAGE = f.read()
VERSION = hashlib.sha256(PAGE).hexdigest()[:12]  # les téléphones rechargent la page quand elle change
PAGE = PAGE.replace(b"__VERSION__", VERSION.encode())


class Site(BaseHTTPRequestHandler):
    timeout = 10

    def send(self, code, kind, raw):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def reply(self, code, body):
        self.send(code, "application/json; charset=utf-8", json.dumps(body, ensure_ascii=False).encode())

    def home(self):
        ip = ipaddress.ip_address(self.client_address[0])
        return ip.is_private or ip.is_loopback

    def do_GET(self):
        if not self.home():
            return self.reply(403, {"error": "maison"})
        path = urlsplit(self.path).path
        if path in ("/", "/atelier"):
            self.send_response(302)
            self.send_header("Location", "/atelier/")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if path == "/atelier/recettes.json":
            return self.reply(200, workshop.all())
        if path == "/atelier/etat.json":
            return self.reply(200, workshop.state())
        if path == "/atelier/ecran":
            return self.send(200, "text/plain; charset=us-ascii", workshop.screen_text().encode("ascii"))
        if path in FILES:
            name, kind = FILES[path]
            if name == "index.html":
                return self.send(200, kind, PAGE)
            with open(os.path.join(HERE, "app", name), "rb") as f:
                return self.send(200, kind, f.read())
        return self.reply(404, {"error": "?"})

    def do_POST(self):
        if not self.home():
            return self.reply(403, {"error": "maison"})
        actions = {"/atelier/carnet": workshop.change_notebook, "/atelier/cours": workshop.cook}
        # exiger du JSON empêche un site ouvert sur un téléphone de toucher au carnet à son insu
        if self.path not in actions or self.headers.get_content_type() != "application/json":
            return self.reply(404, {"error": "?"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BODY:
                raise ValueError
            order = json.loads(self.rfile.read(size))
            if not isinstance(order, dict):
                raise ValueError
            answer = actions[self.path](order)
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.reply(400, {"error": "ordre"})
        except OSError:
            return self.reply(500, {"error": "disque"})
        return self.reply(200, answer)

    def log_message(self, *args):
        pass


workshop = Workshop()

if __name__ == "__main__":
    print(f"Atelier Végétal : port {PORT}", file=sys.stderr)
    ThreadingHTTPServer(("0.0.0.0", PORT), Site).serve_forever()
