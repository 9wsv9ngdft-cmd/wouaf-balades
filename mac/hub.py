#!/usr/bin/env python3
"""Hub de la maison : garde l'agenda du jour sur le Mac, pour l'écran du brief (esphome/ecran-brief.yaml).

Le raccourci de l'iPhone envoie l'agenda (POST /agenda), l'écran le lit (GET /agenda.json), le tout sur le Wi-Fi de la maison :
rien ne part sur Internet. Python seul, sans rien à installer. Pour changer d'ordinateur : copier ce fichier et installer-hub.sh.

Format accepté : du texte, un rendez-vous par ligne ou séparés par « || », l'heure au début si elle existe (« 09:00 Dentiste »).
Un envoi remplace le précédent. Le lendemain, l'ancien agenda n'est plus montré.
"""

import ipaddress
import json
import os
import re
import sys
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("HUB_PORT", "8095"))
FILE = os.path.expanduser(os.environ.get("HUB_FILE", "~/.ecran-hub/agenda.json"))
MAX = 8000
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


class Hub(BaseHTTPRequestHandler):
    timeout = 10

    def reply(self, code, body):
        raw = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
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
        return self.reply(404, {"error": "?"})

    def do_POST(self):
        # une page web ouverte dans un navigateur ne peut pas écrire ici (elle envoie toujours « Origin »)
        if not self.home() or self.headers.get("Origin"):
            return self.reply(403, {"error": "maison"})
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
