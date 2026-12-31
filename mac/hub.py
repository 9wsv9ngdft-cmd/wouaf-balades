#!/usr/bin/env python3
"""Hub de la maison : sert l'agenda du jour et les oiseaux à l'écran du brief (esphome/ecran-brief.yaml).

Le raccourci de l'iPhone envoie l'agenda (POST /agenda), l'écran le lit (GET /agenda.json), le tout sur le Wi-Fi de la maison :
rien ne part sur Internet. Python seul, sans rien à installer. Pour changer d'ordinateur : copier ce fichier et installer-hub.sh.

Format accepté : du texte, un rendez-vous par ligne ou séparés par « || », l'heure au début si elle existe (« 09:00 Dentiste »).
Un envoi sans date ne concerne que le jour même. Le script de l'iPhone (iphone/agenda-ecran.js) envoie deux semaines d'un coup,
{"jours": {"2026-12-28": ["09:00 Dentiste"], "2026-12-29": []}} : un matin sans envoi ne vide pas l'écran.

Oiseaux (BirdNET-Go, sur ce même Mac ; ffmpeg, déjà installé pour lui) :
  GET  /oiseaux.json?r=jour&o=0         vue d'ensemble : jour, semaine, mois ou annee ; o=1 : la période d'avant
  GET  /oiseau/bilan.json?sp=…          tout ce qu'on sait d'une espèce depuis le début
  GET  /oiseau.jpg?sp=Turdus%20merula   photo de l'espèce, à la taille de l'écran (gardée dans ~/.ecran-hub/photos)
  GET  /capteurs                        machine à laver et thermomètre, pour la page Maison, la maison en 3D et la copie de l'écran sur l'iPhone.
                                        La machine est lue dans Home Assistant s'il y a une clé (~/.ecran-hub/cle-ha, posée par cle-ha.command) :
                                        l'écran peut alors être débranché. Lire seulement : aucune commande n'est jamais envoyée à la prise.
  GET  /volet.json                      le volet roulant du salon, lu dans Home Assistant. Lire seulement : il ne se commande pas d'ici.
  GET  /maison3d/3d-jour-clair.jpg      la maison d'Eric en 3D, pour l'accueil de l'écran (images rangées dans ~/.ecran-hub/maison3d, jamais dans le dépôt)
  GET  /camera.jpg                      image de la caméra en ce moment, à la taille de l'écran (jamais gardée)
  GET  /oiseau.json?sp=Turdus%20merula  auteur et licence de cette photo
  GET  /oiseau.wav?id=123               extrait enregistré, volume remonté (pour une enceinte à part)
  POST /oiseau/ecouter?id=123           joue l'extrait sur les haut-parleurs du Mac ; /oiseau/taire l'arrête
"""

import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlsplit, urlunsplit

PORT = int(os.environ.get("HUB_PORT", "8095"))
FILE = os.path.expanduser(os.environ.get("HUB_FILE", "~/.ecran-hub/agenda.json"))
MAX = 60_000
DAYS = 31
BIRDNET = os.environ.get("HUB_BIRDNET", "http://127.0.0.1:8080/api/v2")
ECRAN = os.environ.get("HUB_ECRAN", "http://ecran-brief.local:8000/capteurs")
HA = os.environ.get("HUB_HA", "http://192.168.1.12")
HA_KEY = os.path.join(os.path.dirname(FILE), "cle-ha")  # clé d'accès : jamais dans le dépôt, ni dans un message d'erreur
HA_WATTS = "sensor.kessapeutfoot_kessapeutfoot_consommation_actuelle"
HA_COVER = "volet fenêtre du salon"  # son nom dans Home Assistant
SCENES = os.path.join(os.path.dirname(FILE), "maison3d")  # la vraie maison d'Eric : ces images ne sortent pas du Mac
SCENE = re.compile(r"/maison3d/(3d-(?:matin|jour|soir|nuit)-(?:clair|couvert|pluie|neige)(?:-m)?\.jpg)")
CAMERA = os.environ.get("HUB_CAMERA", "http://oiseaux.local/photo.jpg")
GUETTEUR = os.environ.get("HUB_GUETTEUR", "http://127.0.0.1:8097/ecran.json")
PHOTOS = os.path.join(os.path.dirname(FILE), "photos")
PHOTO_SIZE = "320:240"  # la place sur l'écran, et la taille des photos de BirdNET-Go
CAMERA_SIZE = "528:396"
# lancé par le Mac, ce programme ne connaît pas le dossier de Homebrew
PATHS = os.pathsep.join([os.environ.get("PATH", ""), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"])
FFMPEG = shutil.which("ffmpeg", path=PATHS) or "ffmpeg"
# la sortie normale du Mac peut être la télé : on vise ses propres haut-parleurs, par leur nom
SPEAKER = os.environ.get("HUB_SPEAKER", "BuiltInSpeakerDevice")
CLIP = re.compile(r"[0-9]{1,12}")
SPECIES = re.compile(r"[A-Za-z][A-Za-z .-]{2,60}")
HOUR = re.compile(r"^(\d{1,2})\s*[:hH]\s*(\d{2})?\s*[-–:,]?\s*")


def parse(text):
    """« 09:00 Dentiste || Anniversaire » -> [{h: « 9 h 00 », t: « Dentiste »}, {h: « Toute la journée », t: … }]"""
    out = []
    for item in re.split(r"\|\||[\r\n]+", text):
        item = " ".join(item.split())
        if not item:
            continue
        m = HOUR.match(item)
        hour, title = "Toute la journée", item
        if m and int(m[1]) < 24 and int(m[2] or 0) < 60 and item[m.end():]:
            title = item[m.end():]
            if int(m[1]) or int(m[2] or 0):  # 00:00 = journée entière, dans les raccourcis d'Apple
                hour = f"{int(m[1])} h {m[2] or '00'}"
        out.append({"h": hour, "t": title[:90]})
    return out[:20]


def stored():
    """Les jours connus {« 2026-12-28 »: [rendez-vous]} et le jour du dernier envoi."""
    try:
        with open(FILE, encoding="utf-8") as f:
            data = json.load(f)
        if "days" in data:
            return data["days"], data["day"]
        return {data["day"]: data["l"]}, data["day"]  # fichier d'avant : un seul jour
    except (OSError, ValueError, KeyError, TypeError):
        return {}, None


def read(today=None):
    today = today or date.today()
    days, sent = stored()
    items = days.get(today.isoformat())
    # age : jours écoulés depuis le dernier envoi, pour ne pas montrer un vieil agenda comme s'il était à jour
    age = max(0, (today - date.fromisoformat(sent)).days) if sent else None
    return {"old": items is None, "l": items or [], "age": age}


def save(new, today=None):
    """Remplace les jours reçus, garde les autres jours à venir."""
    today = (today or date.today()).isoformat()
    days = {d: items for d, items in {**stored()[0], **new}.items() if d >= today}
    days = dict(sorted(days.items())[:DAYS])
    os.makedirs(os.path.dirname(FILE), mode=0o700, exist_ok=True)
    tmp = FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump({"day": today, "days": days}, f, ensure_ascii=False)
    os.replace(tmp, FILE)


def received(value):
    """Ce qu'envoie l'iPhone -> {jour: [rendez-vous]} ; sans date, c'est pour aujourd'hui."""
    if isinstance(value, dict) and "jours" in value:
        # date.fromisoformat refuse une date mal écrite (ValueError)
        return {date.fromisoformat(d).isoformat(): parse("\n".join(map(str, items))) for d, items in value["jours"].items()}
    value = value.get("agenda", "") if isinstance(value, dict) else value
    text = "\n".join(map(str, value)) if isinstance(value, list) else str(value or "")
    return {date.today().isoformat(): parse(text)}


def download(url, limit=20_000_000):
    with urllib.request.urlopen(url, timeout=8) as r:
        raw = r.read(limit + 1)
    if not raw or len(raw) > limit:
        raise OSError("réponse vide ou trop grosse")
    return raw


def ipv4(url):
    """Adresse en chiffres : un nom en .local cherché aussi en IPv6 fait attendre 5 secondes."""
    u = urlsplit(url)
    ip = socket.getaddrinfo(u.hostname, u.port or 80, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    return urlunsplit(u._replace(netloc=f"{ip}:{u.port or 80}"))


def ffmpeg(raw, *args):
    """Passe des octets à ffmpeg par un fichier (certains formats doivent être lus en désordre), rend le résultat."""
    with tempfile.NamedTemporaryFile() as f:
        f.write(raw)
        f.flush()
        done = subprocess.run([FFMPEG, "-v", "error", "-i", f.name, *args, "pipe:1"], capture_output=True, timeout=15)
    if done.returncode or not done.stdout:
        raise OSError("ffmpeg n'a pas pu lire le fichier")
    return done.stdout


def frame(raw, size, before=""):
    """Remplit le cadre de l'écran sans déformer ; coupe plutôt le bas (la tête de l'oiseau est en haut)."""
    crop = f"{before}scale={size}:force_original_aspect_ratio=increase,crop={size}:(iw-ow)/2:(ih-oh)/3"
    return ffmpeg(raw, "-frames:v", "1", "-vf", crop, "-pix_fmt", "yuvj420p", "-q:v", "4", "-f", "mjpeg")


class Washer:
    """La machine à laver, d'après les watts de sa prise. Mêmes règles que l'alerte de Home Assistant : elle tourne après 3 min au-dessus
    de 10 W, elle a fini après 10 min en dessous. Si elle repart ensuite, c'est une nouvelle machine : Eric en enchaîne plusieurs dans l'heure."""

    def __init__(self, state=0, start=0, end=0, high=0, low=0):
        self.state, self.start, self.end, self.high, self.low = state, start, end, high, low

    def copy(self):
        return Washer(self.state, self.start, self.end, self.high, self.low)

    def feed(self, w, t0, t1):
        """w watts de t0 à t1 ; None : prise ou Home Assistant muets, ni départ ni arrêt."""
        if w is None:
            self.high = self.low = 0
        elif w > 10:
            self.low, self.high = 0, self.high or t0
            if self.state != 1 and t1 - self.high >= 180:
                self.state, self.start = 1, self.high
            if self.state == 1:
                self.end = t1
        else:
            self.high, self.low = 0, self.low or t0
            if self.state == 1 and t1 - self.low >= 600:
                self.state = 2

    def line(self, w, now):
        """Comme l'écran : watts, puis état, départ et fin ; linge oublié depuis 6 h = au repos."""
        state = 0 if self.state == 2 and now - self.end > 6 * 3600 else self.state
        return "nan" if w is None else f"{w:.1f}", state, int(self.start), 0 if self.state == 1 else int(self.end)


class House:
    """Home Assistant, en lecture seule. On relit l'historique des watts depuis la dernière fois : rien n'est manqué, même après un redémarrage."""

    DAYS = 3
    LAG = 30  # Home Assistant range ses mesures avec quelques secondes de retard : la fin est relue la fois d'après
    washer, since, lock = Washer(), 0, threading.Lock()

    @staticmethod
    def key():
        try:
            with open(HA_KEY, encoding="ascii") as f:
                return f.read().strip()
        except (OSError, ValueError):
            return ""

    @staticmethod
    def samples(key, start, end):
        """[(heure, watts ou None)], le premier valant dès « start »."""
        iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        url = f"{HA}/api/history/period/{iso(start)}?end_time={iso(end)}&filter_entity_id={HA_WATTS}&minimal_response&no_attributes"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": "Bearer " + key}), timeout=20 if end - start > 7200 else 4) as r:
            rows = json.load(r)
        out = []
        for row in rows[0] if rows else []:
            try:
                w = float(row["state"])
                w = w if 0 <= w < 1e5 else None
            except ValueError:  # « unavailable », « unknown »
                w = None
            out.append((max(start, datetime.fromisoformat(row["last_changed"].replace("Z", "+00:00")).timestamp()), w))
        return out

    @classmethod
    def read(cls, now=None):
        """La fin de la ligne /capteurs, ou None sans clé ou sans réponse."""
        with cls.lock:  # une seule relecture à la fois : les mesures ne sont comptées qu'une fois
            return cls.catch_up(now)

    @classmethod
    def catch_up(cls, now):
        key = cls.key()
        if not key:
            return None
        now = int(now or time.time())
        start = max(cls.since, now - cls.DAYS * 86400)
        try:
            rows = cls.samples(key, start, now + 1)
        except (OSError, ValueError, KeyError, TypeError):
            return None
        keep, w = max(start, now - cls.LAG), None
        done, live = cls.washer.copy(), None
        for (t, w), (after, _) in zip(rows, rows[1:] + [(now, None)]):
            after = min(after, now)
            if live is None and t < keep:
                done.feed(w, t, min(after, keep))
            if live is None and after >= keep:
                live = done.copy()
            if live is not None and after > keep:
                live.feed(w, max(t, keep), after)
        cls.washer, cls.since = done, keep
        watts, state, begin, end = (live or done).line(w, now)
        return f"{watts} nan 1 {state} {begin} {end} nan nan"


class Shutter:
    """Le volet roulant du salon, vu par Home Assistant. Aucune commande n'est jamais envoyée."""

    STATES = {"open": "ouvert", "closed": "ferme", "opening": "monte", "closing": "descend", "unavailable": "panne"}
    entity, asked, lock = "", 0.0, threading.Lock()

    @staticmethod
    def get(key, path):
        with urllib.request.urlopen(urllib.request.Request(HA + path, headers={"Authorization": "Bearer " + key}), timeout=4) as r:
            return json.load(r)

    @classmethod
    def read(cls):
        """etat : absent (pas encore relié), muet (Home Assistant ne répond pas), panne, inconnu, ouvert, ferme, monte ou descend ; pos : 0 fermé, 100 ouvert."""
        key = House.key()
        if not key:
            return {"etat": "absent"}
        with cls.lock:
            try:
                if not cls.entity:
                    if cls.asked and time.time() - cls.asked < 60:
                        return {"etat": "absent"}
                    cls.entity = next((x["entity_id"] for x in cls.get(key, "/api/states") if x["entity_id"].startswith("cover.") and (x["attributes"].get("friendly_name") or "").strip().lower() == HA_COVER), "")
                    cls.asked = time.time()
                    if not cls.entity:
                        return {"etat": "absent"}
                x = cls.get(key, "/api/states/" + cls.entity)
            except urllib.error.HTTPError as e:
                if e.code == 404:  # renommé ou enlevé : on le cherchera de nouveau
                    cls.entity = ""
                    return {"etat": "absent"}
                return {"etat": "muet"}
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                return {"etat": "muet"}
        out, pos = {"etat": cls.STATES.get(x.get("state"), "inconnu")}, (x.get("attributes") or {}).get("current_position")
        if out["etat"] in ("panne", "inconnu"):
            return out
        if isinstance(pos, (int, float)) and 0 <= pos <= 100:
            out["pos"] = round(pos)
        elif out["etat"] in ("ouvert", "ferme"):
            out["pos"] = 100 if out["etat"] == "ouvert" else 0
        return out


def scene(name, today=None):
    """Une image de la maison en 3D ; avec le sapin en décembre et jusqu'au 10 janvier."""
    d = today or date.today()
    paths = [os.path.join(SCENES, name)]
    if d.month == 12 or (d.month == 1 and d.day <= 10):
        paths.insert(0, os.path.join(SCENES, "sapin", name))
    for p in paths:
        if os.path.isfile(p):
            with open(p, "rb") as f:
                return f.read()
    return None


class Sensors:
    """La ligne /capteurs : température, son âge, humidité, watts, kWh, Home Assistant répond, état, départ, fin, compteur au départ et à la fin."""

    raw, again, lock = b"", 0, threading.Lock()   # ce que dit l'écran
    house, house_again = None, 0                  # ce que dit Home Assistant
    asking = threading.Lock()

    @classmethod
    def screen(cls):
        """L'écran est le seul à connaître le thermomètre de dehors."""
        with cls.lock:
            if time.monotonic() >= cls.again:
                try:
                    with urllib.request.urlopen(ipv4(ECRAN), timeout=3) as r:
                        cls.raw = r.read(500)
                    cls.again = time.monotonic() + 10
                except OSError:  # écran débranché : on ne fait pas attendre l'iPhone à chaque fois
                    cls.raw, cls.again = b"", time.monotonic() + 60
            return cls.raw

    @classmethod
    def read(cls):
        with cls.asking:
            if time.monotonic() >= cls.house_again:
                cls.house = House.read()
                cls.house_again = time.monotonic() + 10
            house = cls.house
        if not house:
            raw = cls.screen()
            if not raw:
                raise OSError("ni Home Assistant ni l'écran ne répondent")
            return raw
        # la machine n'attend pas l'écran : on prend ce qu'il a dit la dernière fois
        if time.monotonic() >= cls.again and not cls.lock.locked():
            threading.Thread(target=cls.screen, daemon=True).start()
        air = cls.raw.decode("ascii", "replace").split()[:3]
        return (" ".join(air if len(air) == 3 else ["nan", "999999", "nan"]) + " " + house).encode()


def camera():
    """Image de dehors, à l'endroit : la page du guetteur dit s'il faut échanger gauche et droite."""
    try:
        flip = json.loads(download(GUETTEUR)).get("miroir", True)
    except (OSError, ValueError):
        flip = True
    return frame(download(ipv4(CAMERA)), CAMERA_SIZE, "hflip," if flip else "")


def cached(name, ending, make):
    path = os.path.join(PHOTOS, name.lower().replace(" ", "-") + ending)
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        pass
    raw = make()
    os.makedirs(PHOTOS, mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=PHOTOS, delete=False) as f:
        f.write(raw)
    os.replace(f.name, path)
    return raw


def species_photo(name):
    return cached(name, ".jpg", lambda: frame(download(f"{BIRDNET}/media/species-image?name={quote(name)}"), PHOTO_SIZE))


def species_credit(name):
    def make():
        info = json.loads(download(f"{BIRDNET}/media/species-image/info?name={quote(name)}"))
        credit = ", ".join(str(info[k]) for k in ("authorName", "licenseName") if info.get(k))
        return json.dumps({"credit": "Photo : " + credit if credit else ""}, ensure_ascii=False).encode()

    return cached(name, ".json", make)


JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def said(d):
    """25/12 -> « 25 décembre »"""
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]}"


class Birds:
    """Ce que BirdNET-Go a entendu, jour par jour : {nom latin: (nom français, 24 nombres, dernière heure)}."""

    lock = threading.Lock()
    kept = {}  # jour -> (quand on l'a lu, contenu)
    begin = (0, None)

    @staticmethod
    def ask(path):
        return json.loads(download(f"{BIRDNET}/{path}"))

    @classmethod
    def first_day(cls, today):
        when, day = cls.begin
        if time.monotonic() - when > 600 or day is None:
            heard = [str(x.get("first_heard") or "")[:10] for x in cls.ask("analytics/species/summary") or []]
            day = min((date.fromisoformat(h) for h in heard if re.fullmatch(r"\d{4}-\d\d-\d\d", h)), default=today)
            cls.begin = (time.monotonic(), day)
        return min(day, today)

    @classmethod
    def day(cls, d, today):
        # aujourd'hui change sans cesse ; un vieux jour ne change que si on efface une erreur dans BirdNET-Go
        keep = 45 if d == today else 1800 if (today - d).days <= 7 else 86400
        with cls.lock:
            when, found = cls.kept.get(d, (0, None))
        if found is not None and time.monotonic() - when < keep:
            return found
        found = {}
        for x in cls.ask(f"analytics/species/daily?date={d.isoformat()}") or []:
            hours = [int(n) for n in x.get("hourly_counts") or []][:24]
            if x.get("scientific_name") and any(hours):
                found[x["scientific_name"]] = (x.get("common_name") or x["scientific_name"], hours + [0] * (24 - len(hours)), str(x.get("latest_heard") or "")[-8:-3])
        with cls.lock:
            cls.kept[d] = (time.monotonic(), found)
        return found

    @classmethod
    def days(cls, start, end, today):
        """Les jours où l'on écoutait déjà, de start à end."""
        start, end = max(start, cls.first_day(today)), min(end, today)
        wanted = [start + timedelta(n) for n in range((end - start).days + 1)]
        with ThreadPoolExecutor(4) as pool:
            return dict(zip(wanted, pool.map(lambda d: cls.day(d, today), wanted)))


def small(name):
    """« Pie bavarde » -> « pie bavarde », sans toucher au reste (« faisan de Colchide »)"""
    return name[:1].lower() + name[1:]


def period(kind, back, today):
    """-> premier jour, dernier jour, titre"""
    if kind == "jour":
        d = today - timedelta(back)
        return d, d, "Aujourd'hui" if not back else "Hier" if back == 1 else f"{JOURS[d.weekday()].capitalize()} {said(d)}"
    if kind == "semaine":
        a = today - timedelta(today.weekday() + 7 * back)
        b = a + timedelta(6)
        return a, b, "Cette semaine" if not back else f"Du {said(a) if a.month != b.month else '1er' if a.day == 1 else a.day} au {said(b)}"
    if kind == "mois":
        n = today.year * 12 + today.month - 1 - back
        a = date(n // 12, n % 12 + 1, 1)
        return a, a.replace(day=monthrange(a.year, a.month)[1]), f"{MOIS[a.month - 1].capitalize()} {a.year}"
    y = today.year - back
    return date(y, 1, 1), date(y, 12, 31), f"Année {y}"


def overview(kind, back, today=None, hour=None):
    today = today or date.today()
    hour = time.localtime().tm_hour if hour is None else hour
    start, end, title = period(kind, back, today)
    first = Birds.first_day(today)
    size = {"jour": 24, "semaine": 7, "mois": end.day, "annee": 12}[kind]
    species = {}
    hours = [0] * 24
    for d, found in Birds.days(start, end, today).items():
        for name, (label, counts, _) in found.items():
            row = species.setdefault(name, [label, [0] * size])[1]
            for h, n in enumerate(counts):
                hours[h] += n
                row[h if kind == "jour" else d.weekday() if kind == "semaine" else d.day - 1 if kind == "mois" else d.month - 1] += n
    ranked = sorted(species.items(), key=lambda x: (-sum(x[1][1]), x[1][0]))
    total = [sum(row[i] for _, (_, row) in ranked) for i in range(size)]
    # les espèces entendues pour la première fois pendant cette période (sauf quand c'est le début de l'écoute)
    new = []
    if start > first and ranked:
        before = set().union(*Birds.days(first, start - timedelta(1), today).values())
        new = [name for name, _ in ranked if name not in before]
    facts = []
    if ranked:
        facts.append(f"La plus entendue : {small(ranked[0][1][0])}")
        best = max(range(24), key=lambda h: hours[h])
        if sum(hours) >= 5:
            facts.append(f"surtout entre {best} h et {(best + 1) % 24} h")
        if new:
            facts.append("première fois : " + (small(species[new[0]][0]) if len(new) == 1 else f"{len(new)} espèces"))
    elif end >= first:
        facts.append("Aucun oiseau reconnu pour l'instant.")
    # la colonne en cours, ou la dernière si la période est finie : après, rien n'est encore arrivé
    now = size - 1 if back else {"jour": hour, "semaine": today.weekday(), "mois": today.day - 1, "annee": today.month - 1}[kind]
    # avant le premier jour d'écoute, on ne sait rien non plus
    since = 0 if start >= first or kind == "jour" else (first - start).days if kind != "annee" else first.month - 1
    marks = {
        "jour": [[h, f"{h} h"] for h in range(0, 24, 3)],
        "semaine": [[i, f"{JOURS[i][:3]} {(start + timedelta(i)).day}"] for i in range(7)],
        "mois": [[n - 1, str(n)] for n in (1, 5, 10, 15, 20, 25, 30) if n <= size],
        "annee": [[i, m] for i, m in enumerate("JFMAMJJASOND")],
    }[kind]
    return {
        "t": title, "n": sum(total), "k": len(ranked), "now": now, "des": since, "avant": start > first, "f": ", ".join(facts),
        "depuis": said(first), "sum": total, "lab": marks,
        "sp": [{"n": label, "s": name, "c": sum(row), "v": row, "new": name in new} for name, (label, row) in ranked[:24]],
    }


def species_story(name, today=None):
    today = today or date.today()
    hours, total, label = [0] * 24, 0, name
    heard = []
    for d, found in Birds.days(date.min, today, today).items():
        if name in found:
            label, counts, last = found[name]
            hours = [a + b for a, b in zip(hours, counts)]
            total += sum(counts)
            heard.append((d, last))
    if not heard:
        return {"n": label, "c": 0}
    d, last = heard[-1]
    when = "aujourd'hui" if d == today else "hier" if d == today - timedelta(1) else f"le {said(d)}"
    hour = re.fullmatch(r"(\d\d):(\d\d)", last)
    out = {"n": label, "c": total, "j": len(heard), "d": f"le {said(heard[0][0])}", "h": hours, "id": 0,
           "l": when + (f" à {int(hour[1])} h {hour[2]}" if hour else "")}
    try:  # l'extrait à réécouter : le plus sûr parmi les derniers
        found = Birds.ask(f"detections?queryType=species&species={quote(name)}&numResults=25")
        found = [x for x in (found.get("data") if isinstance(found, dict) else found) or [] if x.get("scientificName") == name]
        if found:
            best = max(found, key=lambda x: x.get("confidence") or 0)
            out["id"], out["p"] = int(best["id"]), round(best["confidence"] * 100)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass  # sans extrait, la fiche reste utile
    return out


def clip_sound(clip):
    # le micro est loin de la mangeoire : on remonte le volume de l'extrait
    level = "highpass=f=250,loudnorm=I=-16:TP=-1.5"
    return ffmpeg(download(f"{BIRDNET}/audio/{clip}"), "-t", "20", "-af", level, "-ar", "44100", "-ac", "1", "-f", "wav")


def speaker():
    """Numéro, pour ffmpeg, des haut-parleurs du Mac."""
    listing = subprocess.run(
        [FFMPEG, "-hide_banner", "-f", "lavfi", "-i", "anullsrc", "-t", "0.01", "-f", "audiotoolbox", "-list_devices", "true", "-"],
        capture_output=True, timeout=10,
    ).stderr.decode("utf-8", "replace")
    for line in listing.splitlines():
        m = re.search(r"\[(\d+)\]\s+(.*)", line)
        if m and SPEAKER.lower() in m[2].lower():
            return m[1]
    raise OSError("haut-parleurs introuvables")


class Sound:
    """Un seul extrait à la fois : en demander un autre coupe le premier."""

    lock = threading.Lock()
    process = None
    file = None

    @classmethod
    def stop(cls):
        with cls.lock:
            cls._stop()

    @classmethod
    def _stop(cls):
        if cls.process:
            cls.process.terminate()
            cls.process.wait()
        if cls.file:
            cls.file.close()  # efface aussi le fichier temporaire
        cls.process = cls.file = None

    @classmethod
    def play(cls, clip):
        raw, output = clip_sound(clip), speaker()
        with cls.lock:
            cls._stop()
            cls.file = tempfile.NamedTemporaryFile(suffix=".wav")
            cls.file.write(raw)
            cls.file.flush()
            cls.process = subprocess.Popen(
                [FFMPEG, "-v", "error", "-i", cls.file.name, "-f", "audiotoolbox", "-audio_device_index", output, "-"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )


class Hub(BaseHTTPRequestHandler):
    timeout = 10

    def reply(self, code, body):
        self.send(code, "application/json; charset=utf-8", json.dumps(body, ensure_ascii=False).encode())

    def send(self, code, kind, raw):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def home(self):
        ip = ipaddress.ip_address(self.client_address[0])
        return ip.is_private or ip.is_loopback

    def do_GET(self):
        if not self.home():
            return self.reply(403, {"error": "maison"})
        if self.path == "/agenda.json":
            return self.reply(200, read())
        url = urlsplit(self.path)
        try:
            if url.path == "/oiseaux.json":
                q = parse_qs(url.query)
                kind, back = q.get("r", ["jour"])[0], q.get("o", ["0"])[0]
                if kind not in ("jour", "semaine", "mois", "annee") or not re.fullmatch(r"\d{1,3}", back):
                    return self.reply(400, {"error": "r"})
                return self.reply(200, overview(kind, int(back)))
            if url.path == "/oiseau/bilan.json":
                name = parse_qs(url.query).get("sp", [""])[0]
                if not SPECIES.fullmatch(name):
                    return self.reply(400, {"error": "sp"})
                return self.reply(200, species_story(name))
            if url.path == "/capteurs":
                return self.send(200, "text/plain", Sensors.read())
            if url.path == "/volet.json":
                return self.reply(200, Shutter.read())
            m = SCENE.fullmatch(url.path)
            if m:
                raw = scene(m[1])
                return self.send(200, "image/jpeg", raw) if raw else self.reply(404, {"error": "image"})
            if url.path == "/camera.jpg":
                return self.send(200, "image/jpeg", camera())
            if url.path == "/oiseau.wav":
                clip = parse_qs(url.query).get("id", [""])[0]
                if not CLIP.fullmatch(clip):
                    return self.reply(400, {"error": "id"})
                return self.send(200, "audio/wav", clip_sound(clip))
            if url.path in ("/oiseau.jpg", "/oiseau.json"):
                name = parse_qs(url.query).get("sp", [""])[0]
                if not SPECIES.fullmatch(name):
                    return self.reply(400, {"error": "sp"})
                if url.path == "/oiseau.json":
                    return self.send(200, "application/json; charset=utf-8", species_credit(name))
                return self.send(200, "image/jpeg", species_photo(name))
        except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
            return self.reply(502, {"error": "indisponible"})
        return self.reply(404, {"error": "?"})

    def do_POST(self):
        # une page web ouverte dans un navigateur ne peut pas écrire ici (elle envoie toujours « Origin »)
        if not self.home() or self.headers.get("Origin"):
            return self.reply(403, {"error": "maison"})
        url = urlsplit(self.path)
        if url.path == "/oiseau/taire":
            Sound.stop()
            return self.reply(200, {"ok": True})
        if url.path == "/oiseau/ecouter":
            clip = parse_qs(url.query).get("id", [""])[0]
            if not CLIP.fullmatch(clip):
                return self.reply(400, {"error": "id"})
            try:
                Sound.play(clip)
            except (OSError, subprocess.SubprocessError):
                return self.reply(502, {"error": "pas de son"})
            return self.reply(200, {"ok": True})
        if self.path != "/agenda":
            return self.reply(404, {"error": "?"})
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 <= size <= MAX:
            return self.reply(413, {"error": "trop long"})
        text = self.rfile.read(size).decode("utf-8", "replace")
        try:
            days = received(json.loads(text) if "json" in (self.headers.get("Content-Type") or "") else text)
        except (ValueError, TypeError, AttributeError):
            return self.reply(400, {"error": "json"})
        save(days)
        self.reply(200, {"ok": True, "n": sum(map(len, days.values())), "jours": len(days)})

    def log_message(self, *args):
        pass  # aucun rendez-vous ni aucune adresse dans un journal


if __name__ == "__main__":
    print(f"Hub de l'écran : port {PORT}", file=sys.stderr)
    threading.Thread(target=House.read, daemon=True).start()  # les trois derniers jours, avant la première visite
    ThreadingHTTPServer(("0.0.0.0", PORT), Hub).serve_forever()
