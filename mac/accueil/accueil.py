#!/usr/bin/env python3
"""Page d'accueil « Maison » : un bouton par appli de la maison, port 8103.

La liste vit dans ~/.accueil/applis.json, relue à chaque visite : rien à relancer.
  accueil.py                 lance la page
  accueil.py liste           montre les boutons
  accueil.py ajouter --id plantes --nom Plantes --emoji 🪴 --url 'http://{mac}:8104/' --note Arrosage [--avant oiseaux] [--internet]
  accueil.py retirer --id plantes
Dans une adresse, {mac} = le Mac tel que le téléphone l'a ouvert, {nom} = son nom en .local (pour le https).
Ajouter un id déjà présent met son bouton à jour, à la même place.

La lavante-séchante (/machine.json) se regarde seulement : ses infos viennent du hub, qui les tient de l'écran du salon.
Cette page ne connaît ni la prise ni Home Assistant, donc rien ici ne peut éteindre la machine (voulu par Eric, 30/12).
"""
import argparse, hashlib, json, math, os, re, socket, subprocess, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ICI = os.path.dirname(os.path.abspath(__file__))
LISTE = os.environ.get("ACCUEIL_LISTE", os.path.join(ICI, "applis.json"))
PORT = int(os.environ.get("ACCUEIL_PORT", "8103"))
FICHIERS = {"/": ("index.html", "text/html; charset=utf-8"), "/icone.png": ("icone.png", "image/png"),
            "/manifest.json": ("manifest.json", "application/manifest+json")}
CAPTEURS = os.environ.get("ACCUEIL_CAPTEURS", "http://127.0.0.1:8095/capteurs")
FRAIS = 30  # secondes : un appareil n'est pas interrogé plus souvent, quel que soit le nombre de téléphones (la caméra chauffe)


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
        self.verrou = threading.Condition()
        self.vus = {}       # url -> (répond, heure)
        self.en_cours = set()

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
            self.en_cours.discard(url)
            self.verrou.notify_all()

    def lire(self, groupes):
        """Pour chaque appli (une ou plusieurs adresses possibles) : la première adresse qui répond, sinon False."""
        with self.verrou:
            for url in {u for g in groupes for u in g}:
                vu = self.vus.get(url)
                if url not in self.en_cours and not (vu and time.monotonic() - vu[1] < FRAIS):
                    self.en_cours.add(url)
                    threading.Thread(target=self._essai, args=(url,), daemon=True).start()

            def bonne(g):
                return next((u for u in g if u not in self.en_cours and self.vus[u][0]), False)

            # une adresse qui répond suffit ; au bout de 4 s sans réponse = ne répond pas
            self.verrou.wait_for(lambda: all(bonne(g) or not self.en_cours.intersection(g) for g in groupes), 4)
            return [bonne(g) for g in groupes]


ETATS = Etats()


def machine():
    """La lavante-séchante. L'écran décide (3 min au-dessus de 10 W = elle tourne, 10 min en dessous = finie), on répète.

    La ligne de l'écran : température, âge, humidité, watts, kWh, Home Assistant répond, état, départ, fin, compteur au départ et à la fin.
    """
    try:
        with urllib.request.urlopen(CAPTEURS, timeout=5) as r:
            v = r.read(400).decode().split()
        w, relie, etat, debut, fin = float(v[3]), v[5] == "1", int(v[6]), int(v[7]), int(v[8])
    except (OSError, ValueError, IndexError):
        return {"etat": "inconnu"}
    if not relie or not math.isfinite(w):
        return {"etat": "inconnu"}
    if etat == 1:
        # sous 10 W, elle fait une pause ou elle a fini : l'écran le saura au bout de 10 min
        return {"etat": "tourne" if w > 10 else "verifie", "watts": round(w), "debut": debut}
    if w > 10:
        return {"etat": "demarre", "watts": round(w)}
    return {"etat": "finie" if etat == 2 else "repos", "watts": round(w), "fin": fin}


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        chemin = self.path.split("?")[0]
        try:
            if chemin == "/applis.json":
                return self.json({"version": version(), "applis": [{**a, "url": a["url"].replace("{nom}", NOM)} for a in lire()]})
            if chemin == "/etat.json":
                applis = lire()
                vus = ETATS.lire([[a["url"], *a.get("sinon", [])] for a in applis])
                return self.json({a["id"]: v and v.replace("{nom}", NOM) for a, v in zip(applis, vus)})
            if chemin == "/machine.json":
                return self.json(machine())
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
    a.add_argument("--sinon", action="append", default=[], help="autre adresse à essayer si la première ne répond pas")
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
        if not all(re.match(r"https?://[^/]", u) for u in [o.url, *o.sinon]):
            sys.exit("L'adresse doit commencer par http:// ou https://")
        neuf = {"id": o.id, "nom": o.nom, "emoji": o.emoji, "url": o.url}
        if o.sinon:
            neuf["sinon"] = o.sinon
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
