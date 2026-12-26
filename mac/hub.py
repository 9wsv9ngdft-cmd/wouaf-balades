#!/usr/bin/env python3
"""Hub de la maison : sert l'agenda du jour et les oiseaux à l'écran du brief (esphome/ecran-brief.yaml).

Le raccourci de l'iPhone envoie l'agenda (POST /agenda), l'écran le lit (GET /agenda.json), le tout sur le Wi-Fi de la maison :
rien ne part sur Internet. Python seul, sans rien à installer. Pour changer d'ordinateur : copier ce fichier et installer-hub.sh.

Format accepté : du texte, un rendez-vous par ligne ou séparés par « || », l'heure au début si elle existe (« 09:00 Dentiste »).
Un envoi remplace le précédent. Le lendemain, l'ancien agenda n'est plus montré.

Oiseaux (BirdNET-Go, sur ce même Mac ; ffmpeg, déjà installé pour lui) :
  GET  /oiseau.jpg?sp=Turdus%20merula   photo de l'espèce, à la taille de l'écran (gardée dans ~/.ecran-hub/photos)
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
import urllib.request
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlsplit, urlunsplit

PORT = int(os.environ.get("HUB_PORT", "8095"))
FILE = os.path.expanduser(os.environ.get("HUB_FILE", "~/.ecran-hub/agenda.json"))
MAX = 8000
BIRDNET = os.environ.get("HUB_BIRDNET", "http://127.0.0.1:8080/api/v2")
CAMERA = os.environ.get("HUB_CAMERA", "http://oiseaux.local/photo.jpg")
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


def read():
    try:
        with open(FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if data.get("day") != date.today().isoformat():
        return {"old": True, "l": []}
    return {"old": False, "l": data["l"]}


def save(items):
    os.makedirs(os.path.dirname(FILE), mode=0o700, exist_ok=True)
    tmp = FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump({"day": date.today().isoformat(), "l": items}, f, ensure_ascii=False)
    os.replace(tmp, FILE)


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


def frame(raw, size):
    """Remplit le cadre de l'écran sans déformer ; coupe plutôt le bas (la tête de l'oiseau est en haut)."""
    crop = f"scale={size}:force_original_aspect_ratio=increase,crop={size}:(iw-ow)/2:(ih-oh)/3"
    return ffmpeg(raw, "-frames:v", "1", "-vf", crop, "-pix_fmt", "yuvj420p", "-q:v", "4", "-f", "mjpeg")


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
            if url.path == "/camera.jpg":
                return self.send(200, "image/jpeg", frame(download(ipv4(CAMERA)), CAMERA_SIZE))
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
        except (OSError, ValueError, subprocess.SubprocessError):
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
        if "json" in (self.headers.get("Content-Type") or ""):
            try:
                value = json.loads(text)
                value = value.get("agenda", "") if isinstance(value, dict) else value
                text = "\n".join(map(str, value)) if isinstance(value, list) else str(value or "")
            except ValueError:
                return self.reply(400, {"error": "json"})
        items = parse(text)
        save(items)
        self.reply(200, {"ok": True, "n": len(items)})

    def log_message(self, *args):
        pass  # aucun rendez-vous ni aucune adresse dans un journal


if __name__ == "__main__":
    print(f"Hub de l'écran : port {PORT}", file=sys.stderr)
    ThreadingHTTPServer(("0.0.0.0", PORT), Hub).serve_forever()
