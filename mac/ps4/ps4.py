#!/usr/bin/env python3
"""Page « PS4 » de la maison : allumée depuis quand, quel jeu est ouvert.

La console répond d'elle-même à la question « tu es là ? » (UDP 987), sans mot de passe.
On garde seulement la session en cours, pour savoir depuis quand elle dure : pas d'historique.
Couper ou remettre son Wi-Fi : voir box.py. Python seul, rien à installer.
"""

import hashlib
import ipaddress
import json
import os
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import box

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PS4_PAGE_PORT", "8106"))
IP = os.environ.get("PS4_IP", "192.168.1.219")  # la box peut la changer : on la recherche alors sur tout le réseau
EVERYONE = os.environ.get("PS4_TOUS", "192.168.1.255")
UDP = int(os.environ.get("PS4_UDP", "987"))
EVERY = float(os.environ.get("PS4_CADENCE", "5"))
MISSES = 6  # questions sans réponse avant de la dire éteinte : le Wi-Fi en perd parfois une
SAVE = os.environ.get("PS4_SESSION", os.path.join(HERE, "session.json"))
KNOWN = os.environ.get("PS4_CONSOLE", os.path.join(HERE, "console.txt"))  # la première PS4 vue : ensuite, on n'écoute plus qu'elle
GAP = 120  # secondes d'arrêt du Mac au-delà desquelles on ne sait plus depuis quand
ASK = b"SRCH * HTTP/1.1\ndevice-discovery-protocol-version:00020020\n"
APP = os.path.join(HERE, "app")
FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/manifest.json": ("manifest.json", "application/manifest+json"),
         "/icone.png": ("icone.png", "image/png")}
STATES = {"200": "allumee", "620": "veille"}


def read(raw):
    """(état, nom du jeu ou None, console) si c'est une PS4 qui répond, sinon None."""
    lines = raw.decode("utf-8", "replace").splitlines()
    first = lines[0].split() if lines else []
    fields = dict(l.split(":", 1) for l in lines[1:] if ":" in l)
    if len(first) < 2 or fields.get("host-type", "").strip() != "PS4":
        return None
    state = STATES.get(first[1])
    game = " ".join(fields.get("running-app-name", "").split())[:80]
    return (state, game or None, fields.get("host-id", "").strip()) if state else None


def ask(ip, known, wait=2):
    """Pose la question à une adresse, ou à tout le réseau ; rend (état, jeu, console, adresse) ou None."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        end = time.monotonic() + wait
        try:
            s.sendto(ASK, (ip, UDP))
            while (left := end - time.monotonic()) > 0:
                s.settimeout(left)
                raw, who = s.recvfrom(4096)
                found = read(raw)
                if found and known in ("", found[2]):
                    return (*found, who[0])
        except OSError:
            pass
    return None


class Console:
    def __init__(self):
        self.lock = threading.Lock()
        self.ip = IP
        try:
            with open(KNOWN) as f:
                self.id = f.read().strip()
        except OSError:
            self.id = ""
        self.missed = 0
        self.state = None  # pas encore demandé
        self.game = None
        self.since = self.game_since = None  # None : c'était déjà le cas quand on a commencé à regarder
        self.first = time.time()
        self.seen = 0
        try:
            with open(SAVE) as f:
                old = json.load(f)
            if 0 <= time.time() - old["seen"] < GAP:
                for k in ("ip", "state", "game", "since", "game_since", "first", "seen"):
                    setattr(self, k, old[k])
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def note(self, state, game, now=None):
        now = now or time.time()
        with self.lock:
            known = self.state is not None
            if state != self.state:
                self.since = now if known else None
                self.game_since = now if known else None
            elif game != self.game:
                self.game_since = now
            self.state, self.game, self.seen = state, game, now
            data = {k: getattr(self, k) for k in ("ip", "state", "game", "since", "game_since", "first", "seen")}
        tmp = SAVE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f)
        os.replace(tmp, SAVE)

    def check(self):
        found = ask(self.ip, self.id)
        if not found and self.missed:
            found = ask(EVERYONE, self.id)
        if found:
            self.missed = 0
            self.ip = found[3]
            if not self.id:
                self.id = found[2]
                with open(KNOWN, "w") as f:
                    f.write(self.id)
            self.note(found[0], found[1] if found[0] == "allumee" else None)
        else:
            self.missed += 1
            if self.missed >= MISSES:
                self.note("absente", None)

    def run(self):
        while True:
            try:
                self.check()
            except OSError as e:
                print("PS4 :", e, file=sys.stderr)
            time.sleep(EVERY)

    def report(self):
        now = time.time()
        with self.lock:
            def ago(t):
                return round(now - (t or self.first))
            return {"v": VERSION, "etat": self.state, "depuis": ago(self.since), "sur": self.since is not None,
                    "jeu": self.game, "jeu_depuis": ago(self.game_since), "jeu_sur": self.game_since is not None, "wifi": wifi.report()}


class Site(BaseHTTPRequestHandler):
    timeout = 15

    def send(self, code, kind, raw):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def reply(self, code, body):
        self.send(code, "application/json; charset=utf-8", json.dumps(body, ensure_ascii=False).encode())

    def do_GET(self):
        ip = ipaddress.ip_address(self.client_address[0])
        if not (ip.is_private or ip.is_loopback):
            return self.reply(403, {"error": "maison"})
        path = urlsplit(self.path).path
        if path == "/etat.json":
            return self.reply(200, console.report())
        if path in FILES:
            name, kind = FILES[path]
            with open(os.path.join(APP, name), "rb") as f:
                return self.send(200, kind, f.read())
        return self.reply(404, {"error": "?"})

    def do_POST(self):
        ip = ipaddress.ip_address(self.client_address[0])
        # l'en-tête empêche un autre site ouvert sur le téléphone d'appuyer à notre place
        if not (ip.is_private or ip.is_loopback) or self.headers.get("X-PS4") != "1":
            return self.reply(403, {"error": "maison"})
        path = urlsplit(self.path).path
        if path not in ("/stop", "/remettre"):
            return self.reply(404, {"error": "?"})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(size)) if 0 < size < 500 else {}
            if not wifi.report():
                raise box.Souci("Le bouton n’est pas encore relié à la box.")
            if path == "/remettre":
                wifi.check_code(body.get("code", ""))
            wifi.turn(path == "/stop")
        except box.Souci as e:
            return self.reply(409, {"error": str(e)})
        except (ValueError, AttributeError):
            return self.reply(400, {"error": "Demande incomprise."})
        return self.reply(200, console.report())

    def log_message(self, *args):
        pass


with open(os.path.join(APP, "index.html"), "rb") as f:
    VERSION = hashlib.sha256(f.read()).hexdigest()[:10]

wifi = box.Box()

if __name__ == "__main__":
    console = Console()
    print(f"Page PS4 : port {PORT}", file=sys.stderr)
    threading.Thread(target=console.run, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", PORT), Site).serve_forever()
