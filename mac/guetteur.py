#!/usr/bin/env python3
"""Guetteur : regarde la caméra de dehors et note qui passe (personne, animal, objet déposé).

Tout se passe sur ce Mac : les images ne partent jamais sur Internet. Seule l'alerte sort de la maison, par ntfy, et c'est une phrase sans photo.
Les zones que l'on masque sur la page sont noircies avant l'analyse et avant l'enregistrement : rue et voisins ne sont ni regardés ni gardés.

  http://<mac>:8097/             page : passages en photos et petites vidéos (10 s avant, 10 s après), alertes, zones masquées
                                 et bouton « Enregistrer » : une vidéo avec le son, 2 minutes au plus, gardée jusqu'à ce qu'on l'efface
  http://<mac>:8097/ecran.json   dernier passage, pour l'écran 7 pouces (esphome/ecran-brief.yaml), sans photo

Deux images par seconde pour des petites vidéos fluides, moins si la caméra peine : elle sert d'abord à écouter les oiseaux.
La reconnaissance, plus lourde pour le Mac, n'en regarde qu'une par seconde.
Installation : sh installer-guetteur.sh. Tests : python3 tests/guetteur_test.py
"""

import io
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urljoin, urlsplit, urlunsplit

import numpy as np
from PIL import Image, ImageOps

PORT = int(os.environ.get("GUETTEUR_PORT", "8097"))
HOME = os.path.expanduser(os.environ.get("GUETTEUR_DIR", "~/.guetteur"))
CAMERA = os.environ.get("GUETTEUR_CAMERA", "http://oiseaux.local/photo.jpg")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yolox_tiny.onnx")
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guetteur.html")
EVERY = float(os.environ.get("GUETTEUR_CADENCE", "0.5"))  # secondes entre deux images
LOOK = 1  # secondes entre deux images analysées
SLOW = 0.8  # image reçue en plus de temps que ça : la caméra ou le Wi-Fi peine
KEEP_DAYS, KEEP_MAX = 7, 500
ALERT_GAP = 600  # une alerte par sorte de passage toutes les 10 minutes
HOT, COOL = 80, 72  # puce de la caméra, en °C : trop chaude, puis de nouveau normale (62 à 66 d'habitude, 113 le 27/12)
BLIND = 300  # température inconnue depuis tant de secondes : on ne regarde plus l'image
WEAK, FAIR = -85, -80  # Wi-Fi de la caméra, en dBm : trop faible pour le son et l'image à la fois, puis de nouveau correct
QUIET = 180  # sans réponse depuis tant de secondes : elle est vraiment débranchée
FILM_MAX = 120  # une vidéo s'arrête toute seule après tant de secondes : la caméra ne doit pas chauffer
FFMPEG = shutil.which("ffmpeg", path=os.environ.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin") or "ffmpeg"
BEFORE, AFTER = 10, 10  # la petite vidéo d'un passage commence et finit tant de secondes avant et après
CLIP_MAX = 90  # quelqu'un qui reste longtemps : la petite vidéo s'arrête là
GONE = 20  # plus vu depuis tant de secondes : le passage est fini
COLS, ROWS = 8, 6  # zones à masquer

# classes de COCO utiles -> nos noms ; un hérisson ou un renard n'y est pas : il sort en « animal », « chat » ou « chien »
KINDS = {0: "personne", 14: "oiseau", 15: "chat", 16: "chien", **{i: "animal" for i in range(17, 24)}}
NAMES = {
    "personne": "Quelqu'un est passé",
    "depot": "Quelque chose a été déposé",
    "repris": "Ce qui était posé a été repris",
    "chat": "Un chat",
    "chien": "Un chien",
    "oiseau": "Un oiseau",
    "animal": "Un animal",
}
TAGS = {"personne": "bust_in_silhouette", "depot": "package", "repris": "package", "chat": "cat", "chien": "dog", "oiseau": "bird", "animal": "paw_prints"}
# Roxy sort plusieurs fois par jour, et les oiseaux ont déjà leurs alertes au chant : notés, mais sans alerte au départ
DEFAULT = {"alertes": {k: k in ("personne", "depot", "chat", "animal") for k in NAMES}, "masque": [], "pause": 0, "ntfy": "", "miroir": True, "arret": False, "debranchee": 0}


class Detector:
    """YOLOX-tiny (Megvii, licence Apache 2.0)."""

    SIZE = 416

    def __init__(self, path=MODEL):
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2  # le Mac fait déjà tourner les oiseaux et Home Assistant
        self.net = ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])
        self.input = self.net.get_inputs()[0].name
        cells, strides = [], []
        for s in (8, 16, 32):
            n = self.SIZE // s
            y, x = np.mgrid[:n, :n]
            cells.append(np.stack([x, y], -1).reshape(-1, 2))
            strides.append(np.full((n * n, 1), s))
        self.cells, self.strides = np.concatenate(cells), np.concatenate(strides)

    def __call__(self, image, low=0.4):
        """Image PIL -> [(sorte, note, (x0, y0, x1, y1))], boîtes en fractions de l'image."""
        scale = self.SIZE / max(image.size)
        w, h = round(image.width * scale), round(image.height * scale)
        canvas = np.full((self.SIZE, self.SIZE, 3), 114, np.uint8)
        canvas[:h, :w] = np.asarray(image.resize((w, h), Image.BILINEAR))[..., ::-1]
        out = self.net.run(None, {self.input: canvas.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
        kinds = np.array(list(KINDS))
        scores = out[:, 4:5] * out[:, 5:][:, kinds]
        best = scores.argmax(1)
        note = scores[np.arange(len(out)), best]
        # la classe utile doit être la plus probable de toutes : une chaise n'est pas une personne
        ok = (note > low) & (out[:, 5:].argmax(1) == kinds[best])
        centre = (out[ok, :2] + self.cells[ok]) * self.strides[ok]
        half = np.exp(out[ok, 2:4]) * self.strides[ok] / 2
        boxes = np.clip(np.concatenate([centre - half, centre + half], 1) / (w, h, w, h), 0, 1)
        found = []
        for i in note[ok].argsort()[::-1]:
            box = tuple(float(v) for v in boxes[i])
            if all(overlap(box, b) < 0.5 for _, _, b in found):
                found.append((KINDS[int(kinds[best[ok][i]])], float(note[ok][i]), box))
        return found


def area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def common(a, b):
    return area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def overlap(a, b):
    c = common(a, b)
    return c / (area(a) + area(b) - c or 1)


def small(image):
    """Version grise 160 × 120, assez pour voir ce qui a bougé."""
    return np.asarray(image.convert("L").resize((160, 120), Image.BOX), np.float32)


def changed(a, b, limit=22):
    """Ce qui diffère entre deux images grises, sans compter la lumière qui monte ou baisse partout."""
    d = a - b
    return np.abs(d - np.median(d)) > limit


def blobs(mask):
    """Taches d'un masque : [(nombre de points, boîte en fractions)]."""
    left, out = {(int(y), int(x)) for y, x in np.argwhere(mask)}, []
    h, w = mask.shape
    while left:
        todo, ys, xs = [left.pop()], [], []
        while todo:
            y, x = todo.pop()
            ys.append(y)
            xs.append(x)
            for p in ((y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                if p in left:
                    left.remove(p)
                    todo.append(p)
        out.append((len(ys), (min(xs) / w, min(ys) / h, (max(xs) + 1) / w, (max(ys) + 1) / h)))
    return out


def mirror(cells):
    """Les mêmes zones, dans l'image retournée."""
    return sorted(c - c % COLS + COLS - 1 - c % COLS for c in cells)


def masked(image, cells):
    """Noircit les zones choisies sur la page."""
    if cells:
        image = image.copy()
        w, h = image.width / COLS, image.height / ROWS
        for c in cells:
            x, y = c % COLS, c // COLS
            image.paste((0, 0, 0), (round(x * w), round(y * h), round((x + 1) * w), round((y + 1) * h)))
    return image


class Watcher:
    """Suit les passages d'une image à l'autre. Ne connaît ni la caméra ni le réseau : tout arrive par see()."""

    def __init__(self, detect, on_start, on_end=lambda e: None):
        self.detect, self.on_start, self.on_end = detect, on_start, on_end
        self.reset()

    def reset(self):
        self.calm = deque(maxlen=15)  # images grises sans personne, une toutes les 10 s : le décor habituel
        self.last = None  # image grise d'avant
        self.now = {}  # sorte -> passage en cours
        self.hint = {}  # sorte -> heure d'une première apparition pas encore sûre
        self.after = None  # vérification d'un objet déposé, après une personne
        self.left = None  # boîte d'un objet posé, encore là

    def background(self):
        return np.median(np.stack(self.calm), 0) if self.calm else None

    def see(self, image, t):
        grey = small(image)
        moving = self.last is None or changed(grey, self.last).mean() > 0.002
        self.last = grey
        back = self.background()
        found = self.detect(image) if moving or self.now or self.after else []
        if back is not None:
            # une statue ou un buisson pris pour quelqu'un fait partie du décor : là, rien n'a changé
            diff = changed(grey, back)
            found = [f for f in found if self.moved(diff, f[2])]
        for kind in {f[0] for f in found}:
            self.spot(kind, [f for f in found if f[0] == kind], image, t)
        for kind, e in list(self.now.items()):
            if t - e["fin"] > GONE:
                del self.now[kind]
                self.on_end(e)
                if kind == "personne" and e["decor"] is not None:
                    self.after = {"avant": e["decor"], "zone": e["zone"], "t": t, "vu": None}
        if not found and not self.now:
            if self.after:
                self.check_left(image, grey, t)
            elif not self.calm or t - self.calm_at >= 10:
                self.calm.append(grey)
                self.calm_at = t

    @staticmethod
    def moved(diff, box):
        h, w = diff.shape
        part = diff[int(box[1] * h) : int(box[3] * h) + 1, int(box[0] * w) : int(box[2] * w) + 1]
        return part.size and part.mean() > 0.15

    def spot(self, kind, found, image, t):
        note = max(f[1] for f in found)
        size = max(area(f[2]) * f[1] for f in found)
        e = self.now.get(kind)
        if not e:
            seen = self.hint.get(kind)
            self.hint[kind] = t
            # une seule image ne suffit que si elle est nette
            if note < 0.7 and (seen is None or t - seen > 6):
                return
            e = self.now[kind] = {"sorte": kind, "debut": t, "fin": t, "n": 0, "note": 0, "taille": 0, "decor": self.background(), "zone": found[0][2]}
        e["fin"], e["n"], e["note"] = t, max(e["n"], len(found)), max(e["note"], note)
        for f in found:
            e["zone"] = tuple(fn(a, b) for fn, a, b in zip((min, min, max, max), e["zone"], f[2]))
        if size > e["taille"]:  # la photo gardée est celle où on voit le mieux
            e["taille"], e["image"] = size, image
        if "id" not in e:
            self.on_start(e)

    def check_left(self, image, grey, t):
        """Après une personne : un objet qui n'était pas là avant, et qui ne bouge pas, a été déposé."""
        a = self.after
        x0, y0, x1, y1 = a["zone"]
        reach = (x0 - 0.12, y0, x1 + 0.12, y1 + 0.12)
        spots = [
            (n, b)
            for n, b in blobs(changed(grey, a["avant"], 28))
            if n >= 40 and area(b) < 0.12 and n > 0.4 * area(b) * grey.size and common(b, reach) > 0.6 * area(b)
        ]
        best = max(spots, default=None)
        if best and a["vu"] is None:
            a["vu"] = (best[1], t)
            return
        if best and overlap(best[1], a["vu"][0]) > 0.5:
            if t - a["vu"][1] < 12:  # une ombre ou une branche ne reste pas en place
                return
            taken = self.left and overlap(best[1], self.left) > 0.4
            self.left = None if taken else best[1]
            e = {"sorte": "repris" if taken else "depot", "debut": t, "fin": t, "n": 1, "note": 1, "image": image, "zone": best[1]}
            self.on_start(e)
            self.on_end(e)
        elif t - a["t"] < 30 and best:
            a["vu"] = (best[1], t)
            return
        elif t - a["t"] < 10:
            return
        # le décor a peut-être changé : on le réapprend
        self.after = None
        self.calm.clear()
        self.calm.append(grey)
        self.calm_at = t


class Store:
    """Passages et réglages, dans ~/.guetteur, lisibles par ce compte seulement."""

    def __init__(self, folder=HOME):
        self.folder, self.lock = folder, threading.RLock()
        self.photos, self.clips = (os.path.join(folder, n) for n in ("photos", "clips"))
        for d in (self.photos, self.clips):
            os.makedirs(d, mode=0o700, exist_ok=True)
        for name in os.listdir(self.clips):
            if name.endswith(".part.mp4"):  # coupée net par un redémarrage : illisible
                os.remove(os.path.join(self.clips, name))
        os.chmod(folder, 0o700)
        self.events = self.load("passages.json", [])
        saved = self.load("reglages.json", {})
        self.set = {**DEFAULT, **saved, "alertes": {**DEFAULT["alertes"], **saved.get("alertes", {})}}
        if saved and "miroir" not in saved:  # zones choisies avant que l'image soit retournée
            self.set["masque"] = mirror(self.set["masque"])
            self.write("reglages.json", self.set)

    def load(self, name, default):
        try:
            with open(os.path.join(self.folder, name), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return default

    def write(self, name, value):
        path = os.path.join(self.folder, name)
        with open(os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False)
        os.replace(path + ".tmp", path)

    def photo(self, id):
        return os.path.join(self.photos, f"{id}.jpg")

    def clip(self, id):
        return os.path.join(self.clips, f"{id}.mp4")

    def clipped(self, id, part):
        """La petite vidéo d'un passage est prête ; elle s'efface avec lui."""
        with self.lock:
            row = next((r for r in self.events if r["id"] == id), None)
            if row is None:  # effacé entre-temps
                return os.remove(part)
            os.replace(part, self.clip(id))
            row["v"] = 1
            self.write("passages.json", self.events)

    def keep(self, e):
        with self.lock:
            if "id" not in e:
                e["id"] = max(int(e["debut"] * 1000), self.events[-1]["id"] + 1 if self.events else 0)
                self.events.append({"id": e["id"], "s": e["sorte"], "t": int(e["debut"]), "fin": int(e["fin"])})
            row = next((r for r in self.events if r["id"] == e["id"]), None)
            if row is None:  # effacé pendant le passage
                return
            row.update(fin=int(e["fin"]), n=e["n"])
            e["image"].save(self.photo(e["id"]), quality=85)
            old = time.time() - KEEP_DAYS * 86400
            for r in [r for i, r in enumerate(self.events) if r["t"] < old or i < len(self.events) - KEEP_MAX]:
                self.drop(r["id"], save=False)
            self.write("passages.json", self.events)

    def drop(self, id=None, save=True):
        with self.lock:
            for r in [r for r in self.events if id is None or r["id"] == id]:
                self.events.remove(r)
                for path in (self.photo(r["id"]), self.clip(r["id"])):
                    try:
                        os.remove(path)
                    except OSError:
                        pass
            if save:
                self.write("passages.json", self.events)

    def change(self, new):
        """Réglages venus de la page ; l'adresse des alertes ne se lit ni ne se change ici."""
        with self.lock:
            if isinstance(new.get("alertes"), dict):
                self.set["alertes"].update({k: bool(v) for k, v in new["alertes"].items() if k in NAMES})
            if isinstance(new.get("masque"), list):
                self.set["masque"] = sorted({c for c in new["masque"] if type(c) is int and 0 <= c < COLS * ROWS})
            if isinstance(new.get("miroir"), bool) and new["miroir"] != self.set["miroir"]:
                self.set["miroir"] = new["miroir"]
                self.set["masque"] = mirror(self.set["masque"])  # la rue cachée le reste
            if type(new.get("pause")) in (int, float):
                self.set["pause"] = time.time() + min(max(new["pause"], 0), 7 * 86400)
                if new["pause"] <= 0:
                    self.set["arret"] = False
            if isinstance(new.get("debranchee"), bool):
                self.set["debranchee"] = time.time() if new["debranchee"] else 0
            self.write("reglages.json", self.set)

    def back(self):
        """La caméra débranchée exprès est revenue."""
        with self.lock:
            self.set["debranchee"] = 0
            self.write("reglages.json", self.set)

    def stop(self):
        """Arrêt jusqu'à ce que quelqu'un touche « Reprendre » ; retenu si le Mac redémarre."""
        with self.lock:
            self.set["arret"] = True
            self.write("reglages.json", self.set)

    def public(self):
        return {"alertes": self.set["alertes"], "miroir": self.set["miroir"], "masque": self.set["masque"], "pause": max(0, int(self.set["pause"] - time.time())), "ntfy": bool(self.set["ntfy"]), "arret": self.set["arret"], "debranchee": bool(self.set["debranchee"])}


class Clips:
    """Petite vidéo de chaque passage, faite avec les images déjà reçues pour la surveillance : rien de plus n'est demandé à la caméra.
    Les dernières secondes restent en mémoire, jamais sur le disque tant que personne ne passe. Sans le son."""

    RATE = 10  # images par seconde du fichier : chacune est répétée le temps qu'il faut pour garder la vraie vitesse

    def __init__(self, store):
        self.store = store
        self.ring, self.jobs = deque(), []

    def start(self, e):
        # un objet posé ou repris est vu après coup : le geste est dans la vidéo de la personne
        if e["sorte"] not in ("depot", "repris"):
            self.jobs.append((e, list(self.ring)))

    def add(self, jpeg, t):
        self.ring.append((t, jpeg))
        while self.ring[0][0] < t - BEFORE:
            self.ring.popleft()
        for _, frames in self.jobs:
            frames.append((t, jpeg))

    def tick(self, t):
        for job in [j for j in self.jobs if t > j[0]["fin"] + GONE or t > j[0]["debut"] + CLIP_MAX]:
            self.finish(job)

    def finish(self, job):
        self.jobs.remove(job)
        e, frames = job
        frames = [f for f in frames if f[0] <= e["fin"] + AFTER]
        if len(frames) > 1:
            threading.Thread(target=self.make, args=(e["id"], frames), daemon=True).start()

    def reset(self):
        """Surveillance arrêtée, ou zones masquées changées : on oublie les images en mémoire."""
        for job in list(self.jobs):
            self.finish(job)
        self.ring.clear()

    def command(self, out):
        return [FFMPEG, "-nostats", "-loglevel", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(self.RATE), "-i", "-",
                "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-threads", "1", "-movflags", "+faststart", out]

    def make(self, id, frames):
        part = os.path.join(self.store.clips, f"{id}.part.mp4")
        try:
            if shutil.disk_usage(self.store.clips).free < 2e9:
                raise OSError("plus de place")
            p = subprocess.Popen(self.command(part), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            done, first = 0, frames[0][0]
            with p.stdin:
                for (t, jpeg), after in zip(frames, [f[0] for f in frames[1:]] + [frames[-1][0] + 1]):
                    until = max(round((after - first) * self.RATE), done + 1)
                    p.stdin.write(jpeg * (until - done))
                    done = until
            if p.wait(timeout=60) == 0 and os.path.getsize(part) > 1000:
                return self.store.clipped(id, part)
        except (OSError, subprocess.TimeoutExpired) as x:
            print("petite vidéo :", type(x).__name__, file=sys.stderr)
        if os.path.exists(part):
            os.remove(part)


class Relay:
    """Passe à ffmpeg un flux de la caméra par une adresse du Mac lui-même : macOS interdit à ffmpeg d'aller sur le réseau de la maison."""

    def __init__(self, host, port):
        self.to = (host, port)
        self.door = socket.create_server(("127.0.0.1", 0))  # joignable depuis ce Mac seulement
        self.door.settimeout(1)  # pour voir qu'on a fini
        self.on = True
        self.url = f"http://127.0.0.1:{self.door.getsockname()[1]}"
        threading.Thread(target=self.wait, daemon=True).start()

    def wait(self):
        with self.door:
            while self.on:
                try:
                    near, _ = self.door.accept()
                except OSError:  # personne depuis une seconde
                    continue
                threading.Thread(target=self.serve, args=(near,), daemon=True).start()

    def serve(self, near):
        with near:
            try:
                with socket.create_connection(self.to, timeout=8) as far:
                    near.settimeout(8)
                    far.sendall(near.recv(8192))  # la demande de ffmpeg, courte
                    while data := far.recv(65536):
                        near.sendall(data)
            except OSError:  # caméra muette, ou ffmpeg a fini
                pass

    def close(self):
        self.on = False


class Film:
    """Enregistre la caméra (image et son) quand on le demande. Les zones masquées sont noircies, l'image est retournée comme sur la page."""

    def __init__(self, store):
        self.store = store
        self.dir = os.path.join(store.folder, "videos")
        os.makedirs(self.dir, mode=0o700, exist_ok=True)
        for name in os.listdir(self.dir):
            if name.endswith(".part.mp4"):  # coupée net par un redémarrage : illisible
                os.remove(os.path.join(self.dir, name))
        self.lock = threading.Lock()
        self.job, self.since, self.error = None, 0, ""

    def path(self, id):
        return os.path.join(self.dir, f"{int(id)}.mp4")

    def list(self):
        ids = sorted((int(n[:-4]) for n in os.listdir(self.dir) if re.fullmatch(r"\d+\.mp4", n)), reverse=True)
        return [{"id": i, "t": i // 1000, "mo": round(os.path.getsize(self.path(i)) / 1e6, 1)} for i in ids]

    def start(self):
        with self.lock:
            if self.job:
                return
            self.error = ""
            if shutil.disk_usage(self.dir).free < 2e9:
                self.error = "Il n'y a plus assez de place sur le Mac."
                return
            self.since = time.time()
            self.job = {"id": int(self.since * 1000), "stop": threading.Event()}
            threading.Thread(target=self.film, args=(self.job,), daemon=True).start()

    def stop(self):
        with self.lock:
            if self.job:
                self.job["stop"].set()

    def command(self, image, sound, out):
        with self.store.lock:
            flip, mask = self.store.set["miroir"], list(self.store.set["masque"])
        look = ["setpts=(RTCTIME-RTCSTART)/(TB*1000000)"]  # la caméra n'envoie pas d'heure, et son rythme varie avec le Wi-Fi
        look += (["hflip"] if flip else []) + [f"drawbox=x=iw*{c % COLS}/{COLS}:y=ih*{c // COLS}/{ROWS}:w=iw/{COLS}+1:h=ih/{ROWS}+1:color=black:t=fill" for c in mask]
        look.append("scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p")
        cut = ["-rw_timeout", "8000000", "-probesize", "200000", "-analyzeduration", "1", "-fpsprobesize", "0"]  # commence tout de suite, au lieu d'examiner 5 s de flux
        args = [FFMPEG, "-nostats", "-loglevel", "error", "-y"]
        if sound:  # avant l'image : le son commence avec l'enregistrement
            args += [*cut, "-i", f"{sound}/son.wav"]
        args += [*cut, "-threads", "1", "-f", "mpjpeg", "-i", f"{image}/"]
        if sound:
            args += ["-map", "1:v", "-map", "0:a", "-af", "aresample=async=1", "-c:a", "aac", "-b:a", "96k"]
        return args + ["-vf", ",".join(look), "-r", "10", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-t", str(FILM_MAX), "-movflags", "+faststart", out]

    def film(self, job):
        part = os.path.join(self.dir, f"{job['id']}.part.mp4")
        good, relays = False, []
        try:
            host = urlsplit(ipv4(CAMERA)).hostname
            for port in (81, 82):
                relays.append(Relay(host, port))
            image, micro = (r.url for r in relays)
            for sound in (micro, None):  # micro déjà pris par trop d'écoutes : l'image seule vaut mieux que rien
                p = subprocess.Popen(self.command(image, sound, part), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                end = time.monotonic() + FILM_MAX + 20
                while p.poll() is None and not job["stop"].is_set() and time.monotonic() < end:
                    time.sleep(0.2)
                if p.poll() is None:
                    try:
                        p.communicate(b"q", timeout=15)  # « q » : ffmpeg termine le fichier proprement
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait()
                good = p.returncode == 0 and os.path.getsize(part) > 1000
                if good or job["stop"].is_set():
                    break
            if good:
                os.replace(part, self.path(job["id"]))
        except (OSError, ValueError) as x:
            print("vidéo :", type(x).__name__, file=sys.stderr)
            good = False
        for r in relays:
            r.close()
        if not good and os.path.exists(part):
            os.remove(part)
        with self.lock:
            self.job = None
            self.error = "" if good else "La vidéo n'a pas marché : la caméra n'a pas répondu."

    def drop(self, id):
        try:
            os.remove(self.path(id))
        except OSError:
            pass

    def public(self):
        on = bool(self.job) and not self.job["stop"].is_set()
        return {"on": on, "depuis": int(time.time() - self.since) if on else 0, "max": FILM_MAX, "erreur": self.error}


def ipv4(url):
    """Adresse en chiffres : un nom en .local cherché aussi en IPv6 fait attendre 5 secondes."""
    u = urlsplit(url)
    ip = socket.getaddrinfo(u.hostname, u.port or 80, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    return urlunsplit(u._replace(netloc=f"{ip}:{u.port or 80}"))


def hour(t):
    d = datetime.fromtimestamp(t)
    return f"{d.hour} h {d.minute:02d}"


class Guard:
    def __init__(self, store, detect):
        self.store = store
        self.alerted = {}
        self.watcher = Watcher(detect, self.start, store.keep)
        self.last_ok, self.jpeg, self.url = 0, b"", None
        self.temp, self.temp_at, self.hot = None, 0, False
        self.weak = False
        self.blind = False
        self.since = time.time()
        self.film, self.clips = Film(store), Clips(store)

    def start(self, e):
        self.store.keep(e)
        self.clips.start(e)
        kind = e["sorte"]
        s = self.store.set
        if s["ntfy"] and s["alertes"].get(kind) and e["debut"] - self.alerted.get(kind, 0) >= ALERT_GAP:
            self.alerted[kind] = e["debut"]
            threading.Thread(target=self.alert, args=(s["ntfy"], kind, e["debut"]), daemon=True).start()

    @staticmethod
    def alert(url, kind, t):
        Guard.push(url, NAMES[kind], f"Devant la caméra, à {hour(t)}. Touche pour voir la photo, puis la vidéo (à la maison).", TAGS[kind])

    @staticmethod
    def push(url, title, message, tag, **more):
        base, topic = url.rstrip("/").rsplit("/", 1)
        body = {"topic": topic, "title": title, "message": message, "tags": [tag], "click": f"http://{lan_ip()}:{PORT}/", **more}
        try:
            urllib.request.urlopen(urllib.request.Request(base, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=10).close()
        except OSError as x:
            print("alerte pas partie :", type(x).__name__, file=sys.stderr)  # jamais l'adresse

    def heat(self, temp, now):
        """Nouvelle température de la puce. Trop chaude : on arrête de regarder, et une seule alerte, même si on ne regardait pas."""
        off = self.store.set["debranchee"]
        # revenue après un silence, ou jamais débranchée finalement : une vraie panne doit se voir de nouveau
        if off and (now - self.temp_at > QUIET or now - off > 900):
            self.store.back()
        self.temp, self.temp_at = temp, now
        if temp >= HOT:
            self.store.stop()
            self.film.stop()
            if not self.hot and self.store.set["ntfy"]:
                text = f"Sa puce est à {temp:.0f} °C, à {hour(now)}. J'ai arrêté de regarder l'image. Si elle reste chaude, débranche-la et laisse-la refroidir."
                threading.Thread(target=self.push, args=(self.store.set["ntfy"], "La caméra de dehors chauffe trop", text, "thermometer"), kwargs={"priority": 5}, daemon=True).start()
            self.hot = True
        elif temp <= COOL:
            self.hot = False

    def signal(self, dbm):
        """Wi-Fi trop faible : on laisse toute la place au son, et on reprend tout seul quand il remonte."""
        self.weak = dbm < (FAIR if self.weak else WEAK)

    def thermometer(self):
        """Relit la température et le Wi-Fi chaque minute, même quand l'image n'est pas regardée."""
        while True:
            try:
                with urllib.request.urlopen(ipv4(urljoin(CAMERA, "/etat")), timeout=8) as r:
                    state = json.loads(r.read(5000))
                self.heat(float(state["puce_c"]), time.time())
                self.signal(float(state["wifi_dbm"]))
                # la caméra peut répondre et donner le son sans plus envoyer d'image (28/12) ; champ absent = ancien programme
                self.blind = state.get("image_ok") is False
            except (OSError, ValueError, KeyError, TypeError):
                pass
            time.sleep(15 if self.film.job else 60)

    def resting(self, now):
        s = self.store.set
        return s["arret"] or s["pause"] > now or now - self.temp_at > BLIND or self.weak

    def unplugged(self, now):
        """Débranchée exprès (bouton de la page) : son silence n'est pas une panne."""
        return bool(self.store.set["debranchee"]) and now - self.temp_at > QUIET

    def camera(self, now):
        """Comment va la caméra, pour l'écran de la maison. « pb » : il faut s'en occuper ; un arrêt demandé n'est pas un problème."""
        if self.unplugged(now):
            return {"pb": False, "oeil": False, "t": "Tu l'as débranchée.\nJe l'attends."}
        if now - max(self.temp_at, self.since) > BLIND:
            text = (f"Plus de nouvelles depuis {hour(self.temp_at)}." if self.temp_at else "Elle ne répond pas.") + "\nBatterie vide, ou Wi-Fi trop loin ?"
            return {"pb": True, "oeil": False, "t": text}
        if self.temp is None:
            return {"pb": False, "oeil": False, "t": "Je l'appelle…"}
        if self.hot:
            return {"pb": True, "oeil": False, "t": f"Elle chauffe trop : {self.temp:.0f} °C.\nDébranche-la un moment."}
        if self.weak:
            return {"pb": True, "oeil": False, "t": "Son Wi-Fi est trop faible.\nRapproche-la de la box."}
        if self.blind:
            return {"pb": True, "oeil": False, "t": "Elle n'envoie plus d'image.\nDébranche-la 10 secondes."}
        off = self.resting(now)
        return {"pb": False, "oeil": not off, "t": f"Tout va bien, puce à {self.temp:.0f} °C.\n" + ("Elle ne surveille pas." if off else "Elle surveille l'entrée.")}

    def shoot(self, on):
        """Bouton « Enregistrer » : rend une phrase pour l'écran."""
        if not on:
            self.film.stop()
            return "C'est arrêté. La vidéo est\nsur la page Dehors."
        if self.unplugged(time.time()):
            return "Elle est débranchée."
        if self.hot:
            return "Elle est trop chaude.\nAttends qu'elle refroidisse."
        if self.film.job and not self.film.public()["on"]:
            return "Un instant, je finis\nla vidéo d'avant."
        self.film.start()
        return self.film.error or f"J'enregistre,\n{FILM_MAX // 60} minutes au plus."

    def grab(self):
        if not self.url:
            self.url = ipv4(CAMERA)
        with urllib.request.urlopen(self.url, timeout=8) as r:
            return Image.open(io.BytesIO(r.read(4_000_000))).convert("RGB")

    def run(self):
        errors, looked = 0, 0
        view = None
        while True:
            if self.resting(time.time()):  # en pause ou trop chaud, on ne regarde pas du tout
                self.watcher.reset()
                self.clips.reset()
                self.jpeg = b""
                time.sleep(2)
                continue
            start = time.monotonic()
            try:
                image = self.grab()
                errors = 0
            except (OSError, ValueError):
                errors += 1
                self.url = None  # son adresse a peut-être changé
                self.clips.tick(time.time())
                time.sleep(min(5 * errors, 60))
                continue
            took = time.monotonic() - start
            with self.store.lock:
                now = (self.store.set["miroir"], list(self.store.set["masque"]))
            if view != now:
                view = now
                self.watcher.reset()
                self.clips.reset()
            image = masked(ImageOps.mirror(image) if view[0] else image, view[1])
            out = io.BytesIO()
            image.save(out, "JPEG", quality=80)
            self.jpeg, self.last_ok = out.getvalue(), time.time()
            self.clips.add(self.jpeg, self.last_ok)
            if start - looked >= LOOK - EVERY / 2:
                looked = start
                self.watcher.see(image, self.last_ok)
            self.clips.tick(self.last_ok)
            # caméra lente = Wi-Fi faible : on lui laisse deux fois le temps qu'elle a pris, le son passe avant
            time.sleep(max(EVERY - (time.monotonic() - start), 2 * took if took > SLOW else 0, 0.05))


def lan_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))  # rien n'est envoyé : donne seulement l'adresse de ce Mac sur le Wi-Fi
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def screen(store, now):
    """Pour l'écran de la maison : le dernier passage de chaque sorte, et un objet posé aujourd'hui et pas repris."""
    rows, today = store.events, datetime.fromtimestamp(now).date()
    # « miroir » : le hub et la web app Oiseaux retournent aussi l'image, avec ce seul réglage
    out = {"miroir": store.set["miroir"], "n": sum(r["s"] == "personne" and datetime.fromtimestamp(r["t"]).date() == today for r in rows)}
    for kind in ("personne", "chat", "animal"):
        last = next((r for r in reversed(rows) if r["s"] == kind), None)
        out[kind] = {"age": int(now - last["fin"]), "h": hour(last["t"])} if last else None  # âge en secondes
    left = next((r for r in reversed(rows) if r["s"] in ("depot", "repris")), None)
    out["colis"] = hour(left["t"]) if left and left["s"] == "depot" and datetime.fromtimestamp(left["t"]).date() == today else ""
    return out


class Web(BaseHTTPRequestHandler):
    guard = None

    def send(self, code, kind, raw):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def reply(self, code, value):
        self.send(code, "application/json; charset=utf-8", json.dumps(value, ensure_ascii=False).encode())

    def allowed(self):
        ip = ipaddress.ip_address(self.client_address[0])
        # un site ouvert dans un navigateur de la maison ne doit pas pouvoir lire ces photos en se faisant passer pour ce Mac
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        own = host == "localhost" or host.endswith(".local") or re.fullmatch(r"[\d.]+", host)
        origin = self.headers.get("Origin")
        same = not origin or urlsplit(origin).netloc == self.headers.get("Host")
        return (ip.is_private or ip.is_loopback) and own and same

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "maison"})
        g, path = self.guard, urlsplit(self.path).path
        if path == "/":
            with open(PAGE, "rb") as f:
                return self.send(200, "text/html; charset=utf-8", f.read())
        if path == "/ecran.json":
            return self.reply(200, {**screen(g.store, time.time()), "camera": g.camera(time.time()), "film": g.film.public()["on"]})
        if path == "/etat.json":
            rows = [{**r, "nom": NAMES[r["s"]]} for r in reversed(g.store.events)]
            seen = int(time.time() - g.last_ok) if g.last_ok else -1
            return self.reply(200, {"l": rows, "camera": seen, "puce": round(g.temp) if g.temp is not None and time.time() - g.temp_at < BLIND else None, "reglages": g.store.public(), "faible": g.weak, "film": g.film.public(), "videos": g.film.list(), "noms": NAMES, "zones": [COLS, ROWS]})
        if path == "/camera.jpg":
            return self.send(200, "image/jpeg", g.jpeg) if g.jpeg else self.reply(503, {"error": "caméra"})
        m = re.fullmatch(r"/video/(\d{1,16})\.mp4", path)
        if m:
            return self.video(g.film.path(m[1]), m[1])
        m = re.fullmatch(r"/passage/(\d{1,16})\.mp4", path)
        if m:
            return self.video(g.store.clip(m[1]), m[1])
        m = re.fullmatch(r"/photo/(\d{1,16})\.jpg", path)
        if m:
            try:
                with open(g.store.photo(m[1]), "rb") as f:
                    return self.send(200, "image/jpeg", f.read())
            except OSError:
                pass
        return self.reply(404, {"error": "?"})

    def video(self, path, id):
        """Par morceaux : l'iPhone ne lit pas une vidéo sans « Range »."""
        try:
            f = open(path, "rb")
        except OSError:
            return self.reply(404, {"error": "?"})
        with f:
            size = os.fstat(f.fileno()).st_size
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            a, b = 0, size - 1
            if m and m[1]:
                a, b = int(m[1]), min(int(m[2] or b), b)
            elif m and m[2]:
                a = max(size - int(m[2]), 0)
            if a > b:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                return self.end_headers()
            self.send_response(206 if m else 200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(b - a + 1))
            self.send_header("Cache-Control", "no-store")
            if m:
                self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
            if urlsplit(self.path).query == "garder":
                name = datetime.fromtimestamp(int(id) / 1000).strftime("dehors-%Y-%m-%d-%Hh%M.mp4")
                self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.end_headers()
            f.seek(a)
            left = b - a + 1
            try:
                while left > 0 and (part := f.read(min(left, 65536))):
                    self.wfile.write(part)
                    left -= len(part)
            except OSError:
                pass  # l'iPhone coupe souvent pour redemander un autre morceau

    def do_POST(self):
        # « application/json » oblige un autre site à demander la permission, qu'il n'aura pas
        if not self.allowed() or "json" not in (self.headers.get("Content-Type") or ""):
            return self.reply(403, {"error": "maison"})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            value = json.loads(self.rfile.read(size)) if 0 < size <= 5000 else None
        except ValueError:
            value = None
        if not isinstance(value, dict):
            return self.reply(400, {"error": "json"})
        g = self.guard
        if self.path == "/reglages":
            g.store.change(value)
            return self.reply(200, g.store.public())
        if self.path == "/filmer":
            return self.reply(200, {"t": g.shoot(value.get("on") is True), "on": g.film.public()["on"]})
        if self.path == "/effacer":
            if type(value.get("video")) is int:
                g.film.drop(value["video"])
            elif value.get("tout") is True:
                g.store.drop()
            elif type(value.get("id")) is int:
                g.store.drop(value["id"])
            else:
                return self.reply(400, {"error": "id"})
            return self.reply(200, {"ok": True})
        return self.reply(404, {"error": "?"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    Web.guard = Guard(Store(), Detector())
    threading.Thread(target=ThreadingHTTPServer(("0.0.0.0", PORT), Web).serve_forever, daemon=True).start()
    threading.Thread(target=Web.guard.thermometer, daemon=True).start()
    print(f"Guetteur : port {PORT}", file=sys.stderr)
    Web.guard.run()  # s'il s'arrête sur une erreur, le Mac relance tout le programme
