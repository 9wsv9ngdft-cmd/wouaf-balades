#!/usr/bin/env python3
"""Essai « l'iPhone parle au Mac » : reçoit de fausses balades sur le Wi-Fi de la maison. À part de Wouaf Balades.

  http  8100 : page d'aide avec le certificat à installer (sans secret)
  https 8443 : POST /balade, GET /etat (appelés par la page d'essai, en https)
Python seul. Données : ~/.essai-wouaf/balades.json. Tout enlever : sh installer.sh enlever
"""
import ipaddress
import json
import os
import ssl
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DOSSIER = os.environ.get("ESSAI_DIR", os.path.expanduser("~/.essai-wouaf"))
ORIGINE = os.environ.get("ESSAI_ORIGINE", "https://9wsv9ngdft-cmd.github.io")
P_HTTP, P_HTTPS = int(os.environ.get("ESSAI_HTTP", 8100)), int(os.environ.get("ESSAI_HTTPS", 8443))
FICHIER = os.path.join(DOSSIER, "balades.json")
VERROU = threading.Lock()

AIDE = """<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Essai du Mac</title><style>
:root{color-scheme:light dark}body{font:18px/1.5 -apple-system,system-ui,sans-serif;max-width:540px;margin:auto;padding:24px 18px 40px}
h1{font-size:27px;line-height:1.2;margin:0 0 16px}h2{font-size:20px;margin:28px 0 6px}p{margin:0 0 12px}
a.b{display:block;text-align:center;padding:17px;border-radius:16px;background:#2f5d3a;color:#fff;text-decoration:none;font-weight:600}
</style><h1>Essai : l'iPhone parle au Mac</h1>
<h2>1. Télécharger</h2><a class="b" href="/certificat.crt">Télécharger le certificat</a><p>Touche « Autoriser », puis « Fermer ».</p>
<h2>2. Installer</h2><p>Ouvre <b>Réglages</b>, touche <b>Profil téléchargé</b> tout en haut, puis <b>Installer</b>.</p>
<h2>3. Faire confiance</h2><p>Réglages › <b>Général</b> › <b>Informations</b> › tout en bas <b>Réglages des certificats</b> : allume <b>Essai Wouaf</b>.</p>
<h2>4. Essayer</h2><a class="b" href="%s">Faire l'essai</a>
<p style="margin-top:16px">Ce certificat ne sert qu'à ce Mac. Pour l'enlever : Réglages › Général › VPN et gestion de l'appareil.</p></html>"""


def lire():
    try:
        with open(FICHIER, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def ajouter(b):
    with VERROU:
        l = lire()
        if not any(x["id"] == b["id"] for x in l):  # renvoyée après une coupure : comptée une seule fois
            l = (l + [b])[-200:]
            with open(FICHIER + ".tmp", "w", encoding="utf-8") as f:
                json.dump(l, f)
            os.replace(FICHIER + ".tmp", FICHIER)
        return len(l)


class Base(BaseHTTPRequestHandler):
    timeout = 20
    nom = ""

    def log_message(self, *a):
        pass

    def maison(self):
        ip = ipaddress.ip_address(self.client_address[0].split("%")[0])
        ip = getattr(ip, "ipv4_mapped", None) or ip
        return ip.is_private or ip.is_loopback or ip.is_link_local

    def rendre(self, code, corps, typ, plus=()):
        self.send_response(code)
        for k, v in (("Content-Type", typ), ("Content-Length", str(len(corps))), ("Cache-Control", "no-store"), *plus):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corps)


class Aide(Base):
    def do_GET(self):
        if not self.maison():
            return self.rendre(403, b"", "text/plain")
        if self.path == "/certificat.crt":
            with open(os.path.join(DOSSIER, "ca.crt"), "rb") as f:
                return self.rendre(200, f.read(), "application/x-x509-ca-cert")
        if self.path == "/":
            lien = "%s/wouaf-balades/essai-mac/#mac=%s:%d" % (ORIGINE, self.nom, P_HTTPS)
            return self.rendre(200, (AIDE % lien).encode(), "text/html; charset=utf-8")
        self.rendre(404, b"", "text/plain")


class Balades(Base):
    def json(self, code, o):
        self.rendre(code, json.dumps(o).encode(), "application/json", (
            ("Access-Control-Allow-Origin", ORIGINE), ("Vary", "Origin"), ("Access-Control-Allow-Headers", "Content-Type"),
            ("Access-Control-Allow-Methods", "GET, POST"), ("Access-Control-Allow-Private-Network", "true")))

    def permis(self):
        ok = self.maison() and self.headers.get("Origin") == ORIGINE
        if not ok:
            self.close_connection = True
            self.json(403, {"error": "refus"})
        return ok

    def do_OPTIONS(self):
        if self.permis():
            self.json(200, {})

    def do_GET(self):
        if self.permis():
            self.json(200, {"recues": len(lire())}) if self.path == "/etat" else self.json(404, {})

    def do_POST(self):
        if not self.permis():
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            if self.path != "/balade" or not 0 < n <= 200000:
                raise ValueError
            b = json.loads(self.rfile.read(n))
            propre = {"id": str(b["id"])[:40], "debut": int(b["debut"]), "fin": int(b["fin"]), "m": int(b["m"]),
                      "points": len(b["line"]), "internet": bool(b.get("internet")), "recu": int(time.time() * 1000)}
        except (ValueError, KeyError, TypeError):
            self.close_connection = True
            return self.json(400, {"error": "format"})
        self.json(200, {"recues": ajouter(propre)})


def main():
    Base.nom = sys.argv[1]
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(os.path.join(DOSSIER, "mac.crt"), os.path.join(DOSSIER, "mac.key"))
    s = ThreadingHTTPServer(("", P_HTTPS), Balades)
    # poignée de main faite dans le fil de chaque visiteur : un téléphone lent ne bloque pas les autres
    s.socket = ctx.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    ThreadingHTTPServer(("", P_HTTP), Aide).serve_forever()


if __name__ == "__main__":
    main()
