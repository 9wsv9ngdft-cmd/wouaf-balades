#!/usr/bin/env python3
"""Wouaf Balades à la maison : garde les balades sur le Mac (hub), en plus de ce que l'appli faisait déjà.

  http  8100 : page d'aide (certificat à installer, adresse à copier), aucune donnée
  https 8443 : GET  /             → l'appli entière (dossier appli/, fabriqué par fabriquer.py), gardée ensuite par le téléphone
               /api/…           → la partie serveur (maison.mjs, même code que le Worker), sur ce Mac seulement
               POST /wouaf/etat   { tel } → ce que le Mac a déjà pour ce téléphone (numéros seulement)
               POST /wouaf/garder { tel, walker, traces, carnet, jeu, jour } → enregistre, renvoie les totaux

`tel` = numéro secret tiré au hasard par chaque téléphone : sans lui, on ne peut rien lire, et aucun trajet ne ressort jamais d'ici.
Python seul (3.9 ou plus). Données : ~/.wouaf-maison/wouaf.db ; copie chaque jour dans copies/ (30 jours), et sur une clé USB si son
nom est écrit dans ~/.wouaf-maison/cle.txt (seulement si elle est vraiment branchée).
"""
import ipaddress
import json
import os
import re
import sqlite3
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DOSSIER = os.environ.get("WOUAF_DIR", os.path.expanduser("~/.wouaf-maison"))
ORIGINE = os.environ.get("WOUAF_ORIGINE", "https://9wsv9ngdft-cmd.github.io")
P_HTTP, P_HTTPS = int(os.environ.get("WOUAF_HTTP", 8100)), int(os.environ.get("WOUAF_HTTPS", 8443))
P_MAISON = int(os.environ.get("WOUAF_MAISON", 8444))
PAS_WOUAF = ("douches", "radio", "brief", "brief.json", "ecran", "ecran.json", "meteo", "meteo.json")   # restent chez Cloudflare
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
BASE = os.path.join(DOSSIER, "wouaf.db")
APPLI = os.path.join(DOSSIER, "appli")
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json",
         ".webmanifest": "application/manifest+json", ".png": "image/png", ".jpg": "image/jpeg", ".woff2": "font/woff2"}
VOLUMES = os.environ.get("WOUAF_VOLUMES", "/Volumes")
MAX = 3000000
VERROU = threading.Lock()

AIDE = """<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wouaf et le Mac</title><style>
:root{color-scheme:light dark}body{font:18px/1.5 -apple-system,system-ui,sans-serif;max-width:540px;margin:auto;padding:24px 18px 40px}
h1{font-size:27px;line-height:1.2;margin:0 0 16px}h2{font-size:20px;margin:28px 0 6px}p{margin:0 0 12px}
a.b{display:block;text-align:center;padding:17px;border-radius:16px;background:#2f5d3a;color:#fff;text-decoration:none;font-weight:600}
code{display:block;padding:14px;border-radius:12px;background:#8882;font-size:17px;overflow-wrap:anywhere;-webkit-user-select:all;user-select:all}
</style><h1>Wouaf Balades parle au Mac</h1>
<p>Si le certificat est déjà sur cet iPhone, passe à l'étape 4.</p>
<h2>1. Télécharger</h2><a class="b" href="/certificat.crt">Télécharger le certificat</a><p>Touche « Autoriser », puis « Fermer ».</p>
<h2>2. Installer</h2><p>Ouvre <b>Réglages</b>, touche <b>Profil téléchargé</b> tout en haut, puis <b>Installer</b>.</p>
<h2>3. Faire confiance</h2><p>Réglages › <b>Général</b> › <b>Informations</b> › tout en bas <b>Réglages des certificats</b> : allume <b>Essai Wouaf</b>.</p>
<h2>4. Copier l'adresse du Mac</h2><p>Garde le doigt dessus, puis « Copier » :</p><code>%s</code>
<p style="margin-top:12px">Colle-la dans Wouaf Balades : Moi › Superviseur › Mac de la maison.</p>
<h2>Essai : l'appli entière sur le Mac</h2><a class="b" href="https://%s/">Ouvrir Wouaf Mac</a>
<p style="margin-top:12px">Puis Partager › <b>Sur l'écran d'accueil</b>, et ouvre l'icône une fois ici, à la maison.</p></html>"""


def ouvrir():
    c = sqlite3.connect(BASE, timeout=15)
    c.executescript("""
      CREATE TABLE IF NOT EXISTS tels(tel TEXT PRIMARY KEY, walker TEXT, vu INTEGER);
      CREATE TABLE IF NOT EXISTS traces(tel TEXT, t INTEGER, walker TEXT, data TEXT, PRIMARY KEY(tel, t));
      CREATE TABLE IF NOT EXISTS carnet(tel TEXT, id INTEGER, h TEXT, walker TEXT, data TEXT, PRIMARY KEY(tel, id));
      CREATE TABLE IF NOT EXISTS jeu(tel TEXT, jour TEXT, h TEXT, walker TEXT, data TEXT, PRIMARY KEY(tel, jour));""")
    return c


def etat(c, tel):
    j = c.execute("SELECT h FROM jeu WHERE tel=? ORDER BY jour DESC LIMIT 1", (tel,)).fetchone()
    return {"ok": True,
            "traces": [r[0] for r in c.execute("SELECT t FROM traces WHERE tel=?", (tel,))],
            "carnet": {str(i): h for i, h in c.execute("SELECT id, h FROM carnet WHERE tel=?", (tel,))},
            "jeu": j[0] if j else ""}


def texte(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))


def garder(b):
    tel, qui = b["tel"], str(b.get("walker") or "")[:30]
    traces = [(tel, int(x["t"]), str(x.get("w") or qui)[:30], texte(x)) for x in b.get("traces") or []]
    carnet = [(tel, int(x["e"]["id"]), str(x["h"])[:40], str(x["e"].get("walker") or qui)[:30], texte(x["e"])) for x in b.get("carnet") or []]
    jeu = b.get("jeu")
    if jeu and not (re.fullmatch(r"\d{4}-\d\d-\d\d", str(b.get("jour"))) and isinstance(jeu.get("v"), dict)):
        raise ValueError("jeu")
    with VERROU, closing(ouvrir()) as c, c:
        c.execute("INSERT OR REPLACE INTO tels VALUES(?,?,?)", (tel, qui, int(time.time())))
        # un trajet ne change jamais ; une balade du carnet peut changer (annulée par le superviseur) : la dernière version gagne
        c.executemany("INSERT OR IGNORE INTO traces VALUES(?,?,?,?)", traces)
        c.executemany("INSERT OR REPLACE INTO carnet VALUES(?,?,?,?,?)", carnet)
        if jeu:
            c.execute("INSERT OR REPLACE INTO jeu VALUES(?,?,?,?,?)", (tel, b["jour"], str(jeu["h"])[:40], qui, texte(jeu["v"])))
            c.execute("DELETE FROM jeu WHERE tel=? AND jour NOT IN (SELECT jour FROM jeu WHERE tel=? ORDER BY jour DESC LIMIT 60)", (tel, tel))
        return etat(c, tel)


def copier(vers, jour):
    """Copie complète et cohérente de la base, écrite à côté puis renommée ; 30 copies gardées."""
    os.makedirs(vers, mode=0o700, exist_ok=True)
    but = os.path.join(vers, "wouaf-%s.db" % jour)
    if os.path.exists(but):
        return False
    with closing(sqlite3.connect(BASE)) as a, closing(sqlite3.connect(but + ".tmp")) as z:
        a.backup(z)
    os.replace(but + ".tmp", but)
    for f in sorted(f for f in os.listdir(vers) if re.fullmatch(r"wouaf-\d{4}-\d\d-\d\d\.db", f))[:-30]:
        os.remove(os.path.join(vers, f))
    return True


def cle():
    try:
        with open(os.path.join(DOSSIER, "cle.txt"), encoding="utf-8") as f:
            nom = f.read().strip()
    except OSError:
        return None
    d = os.path.join(VOLUMES, nom)
    # ismount : un vieux dossier resté dans /Volumes n'est pas une clé, la copie irait sur le disque du Mac
    return os.path.join(d, "Wouaf-Balades") if nom and "/" not in nom and os.path.ismount(d) else None


def sauvegarder():
    jour = time.strftime("%Y-%m-%d")
    for vers in (os.path.join(DOSSIER, "copies"), cle()):
        try:
            if vers and os.path.exists(BASE):
                copier(vers, jour)
        except (OSError, sqlite3.Error) as e:
            print("copie ratée :", vers, e, file=sys.stderr, flush=True)


def chaque_heure():
    while True:
        sauvegarder()
        time.sleep(3600)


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
            return self.rendre(200, (AIDE % (("%s:%d" % (self.nom, P_HTTPS),) * 2)).encode(), "text/html; charset=utf-8")
        self.rendre(404, b"", "text/plain")


class Wouaf(Base):
    def json(self, code, o):
        self.rendre(code, json.dumps(o).encode(), "application/json", (
            ("Access-Control-Allow-Origin", self.origine()), ("Vary", "Origin"), ("Access-Control-Allow-Headers", "Content-Type"),
            ("Access-Control-Allow-Methods", "POST"), ("Access-Control-Allow-Private-Network", "true")))

    def origine(self):
        """L'appli de GitHub, ou celle que le Mac sert lui-même."""
        ici = "https://%s:%d" % (self.nom, P_HTTPS)
        return ici if self.headers.get("Origin") == ici else ORIGINE

    def api(self, corps=None):
        """Demande passée telle quelle à maison.mjs."""
        code, typ, r = 503, "application/json", b'{"error":"maison"}'
        chemin = self.path[4:]
        if chemin.split("?")[0].split("/")[1] in PAS_WOUAF:
            return self.rendre(404, b'{"error":"not found"}', typ)
        try:
            with DIRECT.open(urllib.request.Request("http://127.0.0.1:%d%s" % (P_MAISON, chemin), corps), timeout=15) as x:
                code, typ, r = x.status, x.headers.get("Content-Type", typ), x.read()
        except urllib.error.HTTPError as e:
            code, typ, r = e.code, e.headers.get("Content-Type", typ), e.read()
        except (OSError, ValueError) as e:
            print("maison :", e, file=sys.stderr, flush=True)
        self.rendre(code, r, typ)

    def do_GET(self):
        if self.path.startswith("/api/"):
            # une autre page web n'a rien à lire ici
            if not self.maison() or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
                return self.rendre(403, b"{}", "application/json")
            return self.api()
        nom = self.path.split("?")[0][1:] or "index.html"
        typ = TYPES.get(os.path.splitext(nom)[1])
        if not self.maison() or not typ or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", nom):
            return self.rendre(404, b"", "text/plain")
        try:
            with open(os.path.join(APPLI, nom), "rb") as f:
                corps = f.read()
        except OSError:
            return self.rendre(404, b"", "text/plain")
        self.rendre(200, corps, typ)

    def permis(self):
        ok = self.maison() and self.headers.get("Origin") == self.origine()
        if not ok:
            self.close_connection = True
            self.json(403, {"error": "refus"})
        return ok

    def do_OPTIONS(self):
        if self.permis():
            self.json(200, {})

    def do_POST(self):
        if not self.permis():
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            if self.path.startswith("/api/") and 0 <= n <= MAX:
                return self.api(self.rfile.read(n))
            if self.path not in ("/wouaf/etat", "/wouaf/garder") or not 0 < n <= MAX:
                raise ValueError("demande")
            b = json.loads(self.rfile.read(n))
            if not re.fullmatch(r"[0-9a-f]{32}", str(b["tel"])):
                raise ValueError("tel")
            if self.path == "/wouaf/garder":
                r = garder(b)
            else:
                with closing(ouvrir()) as c:
                    r = etat(c, b["tel"])
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            self.close_connection = True
            return self.json(400, {"error": "format"})
        except (sqlite3.Error, OSError) as e:   # disque plein… : le téléphone garde tout et réessaie
            print("base :", e, file=sys.stderr, flush=True)
            self.close_connection = True
            return self.json(500, {"error": "base"})
        self.json(200, r)


def main():
    os.umask(0o077)
    Base.nom = sys.argv[1]
    ouvrir().close()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(os.path.join(DOSSIER, "mac.crt"), os.path.join(DOSSIER, "mac.key"))
    s = ThreadingHTTPServer(("", P_HTTPS), Wouaf)
    # poignée de main faite dans le fil de chaque visiteur : un téléphone lent ne bloque pas les autres
    s.socket = ctx.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=chaque_heure, daemon=True).start()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    ThreadingHTTPServer(("", P_HTTP), Aide).serve_forever()


if __name__ == "__main__":
    main()
