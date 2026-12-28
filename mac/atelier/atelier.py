#!/usr/bin/env python3
"""L'Atelier Végétal : le carnet de recettes de la maison, servi par le Mac aux téléphones et au grand écran du salon.

Python seul, rien à installer, aucune sortie sur Internet. Tout le monde voit la même recette en cours et les mêmes minuteurs.

  GET  /atelier/               la page
  GET  /atelier/recettes.json  { recettes, carnet, favoris }
  GET  /atelier/frigo.json     { produits: [{ id, nom, groupe, la, base?, depuis?, finir? }],
                                 recettes: [{ id, nom, minutes, manque: [noms], sans: [petits plus], prend: [produits], absents: [n° d'ingrédient] }] }
                               (les plus faisables d'abord ; depuis en jours, finir = à cuisiner bientôt)
  GET  /atelier/etat.json      { version, carnet (numéro), frigo (numéro), cours: { id, etape, pers } | null, minuteurs: [{ id, nom, reste }] }
  Pour l'écran Waveshare, des réponses courtes aux textes déjà mis en forme :
  GET  /atelier/liste.json     [{ id, nom, univers, minutes, repos, niveau?, favori, manque }]   (manque = nombre d'ingrédients à acheter d'après le frigo)
  GET  /atelier/recette.json?id=…&pers=…  { id, nom, …, pers, portion, ingredients: [texte], etapes: [{ texte, durees }] }
  GET  /atelier/ecran.json     { cours: null | { id, nom, pers, portion, etape, total, texte, durees, ingredients }, minuteurs }
                               (etape -1 = les ingrédients, remplis seulement à ce moment-là ; durees en minutes)
  POST /atelier/carnet         { recette: {…} } | { supprimer: id } | { favori: id, oui: true | false }
  POST /atelier/frigo          { produit: id, la: true | false }
  POST /atelier/cours          { id, etape?, pers? } | { pas: 1 | -1 } | { fin: true }
                               | { minuteur: secondes, nom? } | { arreter: numéro }

Les recettes livrées sont dans recettes.json, les ingrédients reconnus dans produits.json ; le carnet, les favoris et le frigo dans ~/.atelier/carnet.json (jamais écrasé).
"""

import hashlib
import ipaddress
import json
import os
import re
import sys
import threading
import time
import unicodedata
from datetime import date
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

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
DURATION = re.compile(  # la même règle que « durees » dans la page
    r"(\d+)(?:\s?(?:-|à)\s?\d+)?\s?(?:(?:heures?|h)(?![a-zà-ü])(?:\s?(\d+)(?!\s?°|\d))?(?:\s?min)?|(min|mn|minutes?)(?![a-zà-ü]))", re.I)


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


def either(names):
    return " ou ".join(filter(None, [", ".join(names[:-1]), names[-1]]))


def plain(words):
    words = re.sub(r"\((s|x)\)", "", words).replace("œ", "oe").replace("Œ", "oe")
    return "".join(c for c in unicodedata.normalize("NFD", words) if not unicodedata.combining(c)).lower()


with open(os.path.join(HERE, "produits.json"), encoding="utf-8") as f:
    PRODUCTS = {p["id"]: p for p in json.load(f)}
WORDS = {word: p["id"] for p in PRODUCTS.values() for word in p["mots"]}
WORDS["eau"] = None  # reconnue, toujours là
# les mots les plus longs d'abord : « lait de coco » avant « lait », « pomme de terre » avant « pomme »
WORD = re.compile(r"\b(?:" + "|".join(
    f"({'[sx]? '.join(map(re.escape, w.split()))}[sx]?)" for w in sorted(WORDS, key=len, reverse=True)) + r")\b")
BY_LENGTH = [WORDS[w] for w in sorted(WORDS, key=len, reverse=True)]


@lru_cache(maxsize=4096)
def needs(name):
    """Les produits d'un ingrédient : une liste de choix possibles (« A ou B » = un choix), None s'il n'est pas reconnu."""
    words, choices, known = plain(name), [], False
    if re.match(r"option|ou ", words):
        return []
    for part in re.split(r"\+|&|,(?!.*\bou\b)", words):
        found = [BY_LENGTH[m.lastindex - 1] for m in WORD.finditer(part)]
        known = known or bool(found)
        found = list(dict.fromkeys(p for p in found if p))
        choices += [found] if re.search(r"\bou\b", part) and found else [[p] for p in found]
    return choices if known else None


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
        self.fridge = {p: None for p, product in PRODUCTS.items() if product.get("base")}  # produit : jour où il est arrivé
        self.edition = self.fridge_edition = 1
        try:
            with open(NOTEBOOK, encoding="utf-8") as f:
                saved = json.load(f)
            self.notebook, self.favorites = saved["carnet"], saved["favoris"]
            self.fridge = saved.get("frigo", self.fridge)
        except FileNotFoundError:
            pass
        # un fichier abîmé arrête le programme : mieux qu'un carnet vide enregistré par-dessus

    def save(self, notebook, favorites, fridge):
        os.makedirs(os.path.dirname(NOTEBOOK), exist_ok=True)
        temporary = NOTEBOOK + ".nouveau"
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump({"carnet": notebook, "favoris": favorites, "frigo": fridge}, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, NOTEBOOK)
        self.notebook, self.favorites, self.fridge = notebook, favorites, fridge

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
                "frigo": self.fridge_edition,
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
            self.save(notebook, favorites, self.fridge)
            self.edition += 1
            self.fridge_edition += 1  # les recettes du carnet comptent aussi dans « Mon frigo »
            return answer

    def change_fridge(self, order):
        with self.lock:
            key, here = order["produit"], order["la"]
            if key not in PRODUCTS or not isinstance(here, bool):
                raise ValueError
            fridge = {p: day for p, day in self.fridge.items() if p != key or here}
            if here:
                fridge.setdefault(key, date.today().isoformat())
            if fridge != self.fridge:
                self.save(self.notebook, self.favorites, fridge)
                self.fridge_edition += 1
            return self.kitchen()

    def kitchen(self):
        """Ce qu'il y a à la maison, et les recettes, les plus faisables d'abord."""
        with self.lock:
            fridge, recipes = self.fridge, self.notebook + self.recipes
        products, soon = [], set()
        for key, product in PRODUCTS.items():
            line = {"id": key, "nom": product["nom"], "groupe": product["groupe"], "la": key in fridge}
            if product.get("base"):
                line["base"] = True
            if fridge.get(key) and "jours" in product:
                line["depuis"] = max(0, (date.today() - date.fromisoformat(fridge[key])).days)
                if line["depuis"] >= max(1, product["jours"] - 2):
                    line["finir"] = True
                    soon.add(key)
            products.append(line)
        found = []
        for recipe in recipes:
            missing, extras, used, absent = [], [], [], []
            for place, item in enumerate(recipe["ingredients"]):
                choices = needs(item["nom"])
                if choices is None:
                    missing.append(plural(item["nom"], False))
                    absent.append(place)
                    continue
                for choice in choices:
                    here = [p for p in choice if p in fridge]
                    used += here
                    if not here:
                        absent.append(place)
                        extra = any(PRODUCTS[p].get("plus") for p in choice)
                        (extras if extra else missing).append(either([PRODUCTS[p]["court"] for p in choice]))
            missing, extras, used = (list(dict.fromkeys(x)) for x in (missing, extras, used))
            used = [p for p in used if not PRODUCTS[p].get("base")]
            order = (len(missing), -len(soon.intersection(used)), -len(used), recipe["minutes"])
            found.append((order, {"id": recipe["id"], "nom": recipe["nom"], "minutes": recipe["minutes"], "manque": missing,
                                  "sans": extras, "prend": used, "absents": sorted(set(absent))}))
        return {"produits": products, "recettes": [line for _, line in sorted(found, key=lambda x: x[0])]}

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

    def catalog(self):
        with self.lock:
            missing = {line["id"]: len(line["manque"]) for line in self.kitchen()["recettes"]}
            return [{"id": r["id"], "nom": r["nom"], "univers": r["univers"], "minutes": r["minutes"], "repos": r.get("repos", 0),
                     **({"niveau": r["niveau"]} if "niveau" in r else {}), "favori": r["id"] in self.favorites, "manque": missing[r["id"]]}
                    for r in self.notebook + self.recipes]

    def sheet(self, key, people):
        with self.lock:
            recipe = self.find(key)
        if not recipe:
            return None
        people = people or recipe["pers"]
        return {
            **{k: recipe[k] for k in ("id", "nom", "univers", "minutes", "niveau", "repos") if k in recipe},
            "pers": people,
            "portion": portion(recipe, people),
            "ingredients": [quantity(i, people / recipe["pers"]) for i in recipe["ingredients"]],
            "etapes": [{"texte": e["texte"], "durees": durations(e)} for e in recipe["etapes"]],
        }

    def screen(self):
        with self.lock:
            state = self.state()
            current = state["cours"]
            if current:
                sheet, step = self.sheet(current["id"], current["pers"]), current["etape"]
                shown = sheet["etapes"][step] if step >= 0 else {"texte": "", "durees": []}
                current = {**{k: sheet[k] for k in ("id", "nom", "pers", "portion")}, "etape": step, "total": len(sheet["etapes"]),
                           **shown, "ingredients": sheet["ingredients"] if step < 0 else []}
            return {"cours": current, "minuteurs": state["minuteurs"]}


def plural(words, many):
    return re.sub(r"\((s|x)\)", r"\1" if many else "", words)  # « 1 gousse », « 2 gousses »


def portion(recipe, people):
    return plural(recipe.get("portion", "personne(s)"), people >= 2)


def durations(step):
    found = [int(a) if c else int(a) * 60 + int(b or 0) for a, b, c in DURATION.findall(step["texte"])]
    found = list(dict.fromkeys(m for m in found if 0 < m <= 1440))[:4]
    return found or ([step["min"]] if step.get("min") else [])


def scaled(value, ratio):
    """Même arrondi que la page (arrondi) : un quart, une demie ou un compte rond."""
    if ratio == 1:
        return value
    value *= ratio
    step = 5 if value >= 100 else 1 if value >= 20 else 0.5 if value >= 3 else 0.25
    return value if value < 0.25 else int(value / step + 0.5) * step


def quantity(item, ratio):
    value = scaled(item.get("q") or 0, ratio)
    parts = [] if item.get("q") is None else [readable(value)]
    if item.get("u"):
        parts.append(item["u"])
    return plural(" ".join(parts + [item["nom"]]), value >= 2)


def readable(value):
    """« 1½ », « 0,2 », « 250 », comme dans la page."""
    if value >= 20:
        return str(int(value + 0.5))
    whole = int(value + 0.01)
    for part, sign in ((0.25, "¼"), (0.5, "½"), (0.75, "¾")):
        if abs(value - whole - part) < 0.02:
            return f"{whole or ''}{sign}"
    return str(int(value * 10 + 0.5) / 10).removesuffix(".0").replace(".", ",")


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
        address = urlsplit(self.path)
        path = address.path
        if path in ("/", "/atelier"):
            self.send_response(302)
            self.send_header("Location", "/atelier/")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if path == "/atelier/recettes.json":
            return self.reply(200, workshop.all())
        if path == "/atelier/etat.json":
            return self.reply(200, workshop.state())
        if path == "/atelier/frigo.json":
            return self.reply(200, workshop.kitchen())
        if path == "/atelier/ecran.json":
            return self.reply(200, workshop.screen())
        if path == "/atelier/liste.json":
            return self.reply(200, workshop.catalog())
        if path == "/atelier/recette.json":
            wanted = parse_qs(address.query)
            people = wanted.get("pers", ["0"])[0]
            if not re.fullmatch(r"[0-9]|[12][0-9]|30", people):
                return self.reply(400, {"error": "pers"})
            sheet = workshop.sheet(wanted.get("id", [""])[0], int(people))
            return self.reply(200, sheet) if sheet else self.reply(404, {"error": "?"})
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
        actions = {"/atelier/carnet": workshop.change_notebook, "/atelier/frigo": workshop.change_fridge, "/atelier/cours": workshop.cook}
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
