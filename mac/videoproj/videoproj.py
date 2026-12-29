#!/usr/bin/env python3
"""Télécommande du vidéoprojecteur : une page web, servie par le Mac, qui commande le Chromecast « Salon » branché dessus.

Le film se choisit dans l'appli du téléphone (bouton Cast) ; cette page fait la pause, le son, avancer, reculer, arrêter.
Python seul, rien à installer. On ne parle au Chromecast que quand quelqu'un regarde la page.
"""

import hashlib
import ipaddress
import json
import os
import select
import socket
import ssl
import struct
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

PORT = int(os.environ.get("PROJ_PORT", "8105"))
IP = os.environ.get("PROJ_CAST", "192.168.1.199")  # la box peut la changer : on le retrouve alors par son nom
NAME = os.environ.get("PROJ_NOM", "Salon")  # son nom dans Google Home
CAST_PORT = int(os.environ.get("PROJ_CAST_PORT", "8009"))
INFO_PORT = int(os.environ.get("PROJ_INFO_PORT", "8008"))
APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app")
FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/manifest.json": ("manifest.json", "application/manifest+json"),
         "/icone.png": ("icone.png", "image/png")}
ORDERS = ("pause", "lecture", "moins", "plus", "muet", "reculer", "avancer", "arreter")
IDLE = "E8C28D3C"  # l'écran de veille, avec ses photos
CAN_PAUSE, CAN_SEEK = 1, 2
LOOKING = 30  # secondes sans personne sur la page avant de raccrocher
STEP = 0.05


def number(n):
    out = b""
    while n > 127:
        out, n = out + bytes([n & 127 | 128]), n >> 7
    return out + bytes([n])


def pack(space, body, to):
    """Un message « Cast » : un petit protobuf précédé de sa longueur."""
    text = lambda n, s: bytes([n << 3 | 2]) + number(len(s.encode())) + s.encode()
    raw = b"\x08\x00" + text(2, "videoproj") + text(3, to) + text(4, "urn:x-cast:com.google.cast." + space) + b"\x28\x00" + text(6, json.dumps(body))
    return struct.pack(">I", len(raw)) + raw


def unpack(raw):
    """(expéditeur, contenu JSON) d'un message."""
    at, source, body = 0, "", {}

    def read():
        nonlocal at
        n = shift = 0
        while True:
            n, at, more = n | (raw[at] & 127) << shift, at + 1, raw[at] > 127
            shift += 7
            if not more:
                return n

    while at < len(raw):
        tag = read()
        value = read()
        if tag & 7 == 2:
            part = raw[at:at + value]
            at += value
            if tag >> 3 == 2:
                source = part.decode()
            elif tag >> 3 == 6:
                body = json.loads(part)
    return source, body if isinstance(body, dict) else {}


def name_of(ip):
    try:
        with urllib.request.urlopen(f"http://{ip}:{INFO_PORT}/setup/eureka_info", timeout=2) as r:
            return json.loads(r.read(100_000)).get("name")
    except (OSError, ValueError):
        return None


def find():
    """Demande au Wi-Fi « qui est un Chromecast ? » et rend l'adresse de celui qui porte le bon nom."""
    ask = b"\0\0\0\0\0\1\0\0\0\0\0\0\x0b_googlecast\x04_tcp\x05local\0\0\x0c\x80\x01"
    seen, end = set(), time.monotonic() + 3
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(0.5)
        s.sendto(ask, ("224.0.0.251", 5353))
        while time.monotonic() < end:
            try:
                ip = s.recvfrom(9000)[1][0]
            except OSError:
                continue
            if ip not in seen:
                seen.add(ip)
                if name_of(ip) == NAME:
                    return ip
    raise OSError("Chromecast introuvable")


class Caster:
    """Un seul fil parle au Chromecast ; la page lui laisse ses ordres dans une file."""

    def __init__(self):
        self.ip = IP
        self.lock = threading.Condition()
        self.orders = []
        self.looked = 0
        self.tried = False
        self.bell, self.ear = socket.socketpair()
        self.ear.setblocking(False)
        self.clear()

    def clear(self):
        self.on = False
        self.app = None
        self.media = None
        self.media_at = 0
        self.volume = {}

    # --- côté page

    def look(self):
        """Quelqu'un regarde : on se relie si besoin, et on attend un peu la première réponse."""
        with self.lock:
            if time.monotonic() - self.looked > LOOKING:
                self.tried = False
            self.looked = time.monotonic()
            self.lock.notify_all()
            self.lock.wait_for(lambda: self.on or self.tried, 8)

    def order(self, what):
        self.look()
        with self.lock:
            if not self.on:
                return False
            self.orders.append(what)
        self.bell.send(b"!")
        return True

    def where(self):
        m = self.media
        at = m.get("currentTime") or 0
        if m.get("playerState") == "PLAYING":
            at += (time.monotonic() - self.media_at) * (m.get("playbackRate") or 1)
        length = self.length()
        return min(at, length) if length else at

    def length(self):
        n = ((self.media or {}).get("media") or {}).get("duration")
        return n if isinstance(n, (int, float)) and n > 0 else None

    def state(self):
        with self.lock:
            out = {"v": VERSION, "relie": self.on, "appli": None, "lecture": None}
            if not self.on:
                return out
            out["son"] = round((self.volume.get("level") or 0) * 100)
            out["muet"] = bool(self.volume.get("muted"))
            out["reglable"] = self.volume.get("controlType") != "fixed"
            if self.app:
                out["appli"] = self.app.get("displayName") or "Une appli"
            if self.media:
                about = (self.media.get("media") or {}).get("metadata") or {}
                can = self.media.get("supportedMediaCommands") or 0
                pictures = [i.get("url", "") for i in about.get("images") or [] if isinstance(i, dict)]
                out.update(lecture={"PLAYING": "lecture", "PAUSED": "pause"}.get(self.media.get("playerState"), "charge"),
                           titre=about.get("title") or "", sous=about.get("seriesTitle") or about.get("subtitle") or about.get("artist") or "",
                           image=next((u for u in reversed(pictures) if u.startswith("https://")), ""),
                           temps=round(self.where()), duree=round(self.length() or 0),
                           pause=bool(can & CAN_PAUSE), sauter=bool(can & CAN_SEEK))
            return out

    # --- côté Chromecast

    def run(self):
        while True:
            with self.lock:
                self.lock.wait_for(lambda: time.monotonic() - self.looked < LOOKING)
            try:
                self.talk()
            except (OSError, ValueError, IndexError, KeyError, TypeError, AttributeError) as e:
                print("Chromecast :", e, file=sys.stderr)
            with self.lock:
                self.clear()
                self.orders.clear()
                self.tried = True
                self.lock.notify_all()
            time.sleep(2)

    def connect(self):
        lock = ssl.create_default_context()
        lock.check_hostname, lock.verify_mode = False, ssl.CERT_NONE  # son certificat est fait maison
        # une autre adresse, ou un autre Chromecast à cette adresse : on le cherche par son nom
        if name_of(self.ip) != NAME:
            self.ip = find()
        return lock.wrap_socket(socket.create_connection((self.ip, CAST_PORT), timeout=5))

    def say(self, space, body, to="receiver-0"):
        self.count += 1
        if space in ("receiver", "media"):
            body = {"requestId": self.count, **body}
        self.link.sendall(pack(space, body, to))

    def talk(self):
        self.count, self.joined = 0, None
        self.link = self.connect()
        try:
            self.say("tp.connection", {"type": "CONNECT"})
            self.say("receiver", {"type": "GET_STATUS"})
            pending, heard, beat = b"", time.monotonic(), time.monotonic()
            while time.monotonic() - self.looked < LOOKING:
                if not self.link.pending():
                    ready = select.select([self.link, self.ear], [], [], 1)[0]
                    if self.ear in ready:
                        self.ear.recv(4096)
                    self.obey()
                    if self.link not in ready:
                        if time.monotonic() - heard > 12:
                            raise OSError("plus de nouvelles")
                        if time.monotonic() - beat > 4:
                            beat = time.monotonic()
                            self.say("tp.heartbeat", {"type": "PING"})
                        continue
                part = self.link.recv(65536)
                if not part:
                    raise OSError("il a raccroché")
                heard, pending = time.monotonic(), pending + part
                while len(pending) >= 4:
                    size = struct.unpack(">I", pending[:4])[0]
                    if size > 1_000_000:
                        raise ValueError("message trop long")
                    if len(pending) < 4 + size:
                        break
                    message, pending = pending[4:4 + size], pending[4 + size:]
                    self.hear(*unpack(message))
        finally:
            self.link.close()

    def hear(self, source, body):
        kind = body.get("type")
        if kind == "PING":
            self.say("tp.heartbeat", {"type": "PONG"}, source)
        elif kind == "CLOSE" and source == self.joined:
            self.joined = None  # l'appli a fermé la conversation : on la redemande
            self.say("receiver", {"type": "GET_STATUS"})
        elif kind == "RECEIVER_STATUS":
            status = body["status"]
            app = next((a for a in status.get("applications") or [] if a.get("appId") != IDLE and not a.get("isIdleScreen")), None)
            with self.lock:
                self.volume = status.get("volume") or {}
                self.app, self.on, self.tried = app, True, True
                if not app or app.get("transportId") != self.joined:
                    self.media = None
                self.lock.notify_all()
            to = app and app.get("transportId")
            if to != self.joined:
                self.joined = to
                if to:
                    self.say("tp.connection", {"type": "CONNECT"}, to)
                    self.say("media", {"type": "GET_STATUS"}, to)
        elif kind == "MEDIA_STATUS" and source == self.joined:
            now = next(iter(body.get("status") or []), None)
            with self.lock:
                if not now or now.get("playerState") == "IDLE":
                    self.media = None
                else:
                    # un état envoyé en cours de route ne répète pas toujours le titre
                    if "media" not in now and self.media and self.media.get("mediaSessionId") == now.get("mediaSessionId"):
                        now["media"] = self.media.get("media")
                    self.media, self.media_at = now, time.monotonic()

    def obey(self):
        with self.lock:
            orders, self.orders = self.orders, []
        for what in orders:
            if what in ("moins", "plus"):
                level = (self.volume.get("level") or 0) + (STEP if what == "plus" else -STEP)
                level = round(min(1, max(0, level)), 2)
                self.volume["level"] = level
                if what == "plus" and self.volume.get("muted"):
                    self.volume["muted"] = False
                    self.say("receiver", {"type": "SET_VOLUME", "volume": {"muted": False}})
                self.say("receiver", {"type": "SET_VOLUME", "volume": {"level": level}})
            elif what == "muet":
                self.volume["muted"] = not self.volume.get("muted")
                self.say("receiver", {"type": "SET_VOLUME", "volume": {"muted": self.volume["muted"]}})
            elif what == "arreter" and self.app:
                self.say("receiver", {"type": "STOP", "sessionId": self.app["sessionId"]})
            elif self.media and self.joined and "mediaSessionId" in self.media:
                base = {"mediaSessionId": self.media["mediaSessionId"]}
                if what in ("pause", "lecture"):
                    self.say("media", {"type": "PAUSE" if what == "pause" else "PLAY", **base}, self.joined)
                elif what in ("reculer", "avancer"):
                    at = max(0, self.where() + (30 if what == "avancer" else -10))
                    if self.length():
                        at = min(at, self.length() - 1)
                    self.media["currentTime"], self.media_at = at, time.monotonic()  # deux appuis de suite s'ajoutent
                    self.say("media", {"type": "SEEK", "currentTime": at, **base}, self.joined)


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

    def home(self):
        ip = ipaddress.ip_address(self.client_address[0])
        return ip.is_private or ip.is_loopback

    def do_GET(self):
        path = urlsplit(self.path).path
        if not self.home():
            return self.reply(403, {"error": "maison"})
        if path == "/etat.json":
            caster.look()
            return self.reply(200, caster.state())
        if path in FILES:
            name, kind = FILES[path]
            with open(os.path.join(APP, name), "rb") as f:
                return self.send(200, kind, f.read())
        return self.reply(404, {"error": "?"})

    def do_POST(self):
        if not self.home():
            return self.reply(403, {"error": "maison"})
        # exiger du JSON empêche un site ouvert sur un téléphone de commander à son insu
        if self.path != "/ordre" or self.headers.get_content_type() != "application/json":
            return self.reply(404, {"error": "?"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 200:
                raise ValueError
            what = json.loads(self.rfile.read(size))["ordre"]
            if what not in ORDERS:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"error": "ordre"})
        if not caster.order(what):
            return self.reply(502, {"error": "chromecast"})
        return self.reply(200, {"ok": True})

    def log_message(self, *args):
        pass


with open(os.path.join(APP, "index.html"), "rb") as f:
    VERSION = hashlib.sha256(f.read()).hexdigest()[:10]
caster = Caster()

if __name__ == "__main__":
    print(f"Télécommande du vidéoprojecteur : port {PORT}", file=sys.stderr)
    threading.Thread(target=caster.run, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", PORT), Site).serve_forever()
