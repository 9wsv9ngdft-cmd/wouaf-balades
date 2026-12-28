#!/usr/bin/env python3
"""Page d'accueil « Maison » : un bouton par appli de la maison, port 8103.

La liste vit dans ~/.accueil/applis.json, relue à chaque visite : rien à relancer.
  accueil.py                 lance la page
  accueil.py liste           montre les boutons
  accueil.py ajouter --id plantes --nom Plantes --emoji 🪴 --url 'http://{mac}:8104/' --note Arrosage [--avant oiseaux] [--internet]
  accueil.py retirer --id plantes
Dans une adresse, {mac} = le Mac tel que le téléphone l'a ouvert, {nom} = son nom en .local (pour le https).
Ajouter un id déjà présent met son bouton à jour, à la même place.
"""
import argparse, hashlib, json, os, re, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ICI = os.path.dirname(os.path.abspath(__file__))
LISTE = os.environ.get("ACCUEIL_LISTE", os.path.join(ICI, "applis.json"))
PORT = int(os.environ.get("ACCUEIL_PORT", "8103"))
FICHIERS = {"/": ("index.html", "text/html; charset=utf-8"), "/icone.png": ("icone.png", "image/png"),
            "/manifest.json": ("manifest.json", "application/manifest+json")}
FRAIS = 10  # secondes : un appareil n'est pas interrogé plus souvent


def lire():
    with open(LISTE, encoding="utf-8") as f:
        return json.load(f)


def ecrire(applis):
    tmp = LISTE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(a, ensure_ascii=False) for a in applis) + "\n]\n")
    os.replace(tmp, LISTE)


def nom_mac():
    try:
        n = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        n = ""
    return (n or socket.gethostname().split(".")[0]).lower() + ".local"


NOM = nom_mac()


def version():
    h = hashlib.sha256()
    for f, _ in FICHIERS.values():
        with open(os.path.join(ICI, "app", f), "rb") as d:
            h.update(d.read())
    return h.hexdigest()[:10]


class Etats:
    """Sait quelles applis répondent. On ouvre seulement la porte (TCP), sans charger la page : la caméra a un Wi-Fi fragile."""

    def __init__(self):
        self.verrou = threading.Lock()
        self.vus = {}       # url -> (répond, heure)
        self.en_cours = {}  # url -> fil

    def _essai(self, url):
        u = urlsplit(url.replace("{mac}", "127.0.0.1").replace("{nom}", "127.0.0.1"))
        try:
            # IPv4 seulement : pour un appareil en .local, le Mac attend 5 s une adresse IPv6 qui n'existe pas
            port = u.port or (443 if u.scheme == "https" else 80)
            adresse = socket.getaddrinfo(u.hostname, port, socket.AF_INET, socket.SOCK_STREAM)[0][4]
            socket.create_connection(adresse, 3).close()
            ok = True
        except (OSError, ValueError):
            ok = False
        with self.verrou:
            self.vus[url] = (ok, time.monotonic())
            self.en_cours.pop(url, None)

    def lire(self, urls):
        fils = []
        with self.verrou:
            for url in urls:
                vu = self.vus.get(url)
                if vu and time.monotonic() - vu[1] < FRAIS:
                    continue
                if url not in self.en_cours:
                    self.en_cours[url] = threading.Thread(target=self._essai, args=(url,), daemon=True)
                    self.en_cours[url].start()
                fils.append(self.en_cours[url])
        fin = time.monotonic() + 4
        for f in fils:
            f.join(max(0, fin - time.monotonic()))
        with self.verrou:
            # pas encore de réponse au bout de 4 s = ne répond pas
            return {u: False if u in self.en_cours else self.vus[u][0] for u in urls}


ETATS = Etats()


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        chemin = self.path.split("?")[0]
        try:
            if chemin == "/applis.json":
                return self.json({"version": version(), "applis": [{**a, "url": a["url"].replace("{nom}", NOM)} for a in lire()]})
            if chemin == "/etat.json":
                applis = lire()
                vus = ETATS.lire([a["url"] for a in applis])
                return self.json({a["id"]: vus[a["url"]] for a in applis})
            if chemin not in FICHIERS:
                return self.envoyer(404, "text/plain; charset=utf-8", "Rien ici.".encode())
            f, genre = FICHIERS[chemin]
            with open(os.path.join(ICI, "app", f), "rb") as d:
                self.envoyer(200, genre, d.read())
        except (OSError, ValueError, KeyError) as e:
            print("erreur", chemin, repr(e), file=sys.stderr, flush=True)
            self.envoyer(500, "text/plain; charset=utf-8", "La liste des applis est illisible.".encode())

    def json(self, d):
        self.envoyer(200, "application/json; charset=utf-8", json.dumps(d, ensure_ascii=False).encode())

    def envoyer(self, code, genre, corps):
        try:
            self.send_response(code)
            self.send_header("Content-Type", genre)
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(corps)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *a):
        pass


def commande():
    p = argparse.ArgumentParser(description="Boutons de la page d'accueil Maison")
    s = p.add_subparsers(dest="quoi", required=True)
    s.add_parser("liste")
    r = s.add_parser("retirer")
    r.add_argument("--id", required=True)
    a = s.add_parser("ajouter")
    for n in ("id", "nom", "emoji", "url"):
        a.add_argument("--" + n, required=True)
    a.add_argument("--note", default="")
    a.add_argument("--avant", help="id du bouton devant lequel le placer")
    a.add_argument("--internet", action="store_true", help="ne marche qu'avec Internet")
    o = p.parse_args()
    applis = lire()
    if o.quoi == "retirer":
        reste = [x for x in applis if x["id"] != o.id]
        if len(reste) == len(applis):
            sys.exit("Aucun bouton « %s »." % o.id)
        ecrire(reste)
    elif o.quoi == "ajouter":
        if not re.match(r"https?://[^/]", o.url):
            sys.exit("L'adresse doit commencer par http:// ou https://")
        neuf = {"id": o.id, "nom": o.nom, "emoji": o.emoji, "url": o.url}
        if o.note:
            neuf["note"] = o.note
        if o.internet:
            neuf["internet"] = True
        ids = [x["id"] for x in applis]
        if o.avant and (o.avant not in ids or o.avant == o.id):
            sys.exit("Aucun autre bouton « %s »." % o.avant)
        if o.id in ids and not o.avant:
            applis[ids.index(o.id)] = neuf
        else:
            applis = [x for x in applis if x["id"] != o.id]
            place = [x["id"] for x in applis].index(o.avant) if o.avant else len(applis)
            applis.insert(place, neuf)
        ecrire(applis)
    for x in lire():
        print(x["id"].ljust(12), x["emoji"], x["nom"], "·", x["url"], "(Internet)" if x.get("internet") else "")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        commande()
    else:
        print("Maison : http://%s:%d/" % (NOM, PORT), flush=True)
        ThreadingHTTPServer(("", PORT), Page).serve_forever()
