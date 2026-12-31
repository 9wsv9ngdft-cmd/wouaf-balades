#!/usr/bin/env python3
"""Accès aux applis de la maison depuis l'extérieur, par Tailscale seulement.

Les applis n'acceptent que les adresses de la maison. Ce programme écoute sur l'adresse Tailscale du Mac, et
nulle part ailleurs, avec les mêmes ports, puis passe les demandes à l'appli comme si elles venaient du Mac.
Arrêté ou en panne, il ne change rien à la maison : les applis continuent sur le Wi-Fi.

  passerelle.py          lance le passage
  passerelle.py ports    montre les ports ouverts

~/.dehors/ports.json : { "8098": "", "8095": "/oiseau.wav" } ; un texte = seul ce chemin est ouvert. Relu toutes les 10 s.
"""
import ipaddress, json, os, re, socket, subprocess, sys, threading, time

ICI = os.path.dirname(os.path.abspath(__file__))
PORTS = os.path.join(ICI, "ports.json")
TAILNET = ipaddress.ip_network("100.64.0.0/10")
TETE_MAX = 64 * 1024
PLACES = threading.BoundedSemaphore(200)


def adresse():
    """L'adresse Tailscale du Mac : celle d'une interface VPN (utun), jamais celle de la box."""
    try:
        sortie = subprocess.run(["/sbin/ifconfig"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    interface = ""
    for ligne in sortie.splitlines():
        if ligne[:1].strip():
            interface = ligne.split(":")[0]
        m = re.match(r"\s+inet ([\d.]+)", ligne)
        if m and interface.startswith("utun") and ipaddress.ip_address(m[1]) in TAILNET:
            return m[1]
    return None


def lire_ports():
    with open(PORTS, encoding="utf-8") as f:
        return {int(p): chemin for p, chemin in json.load(f).items()}


def lire_tete(s):
    """La première ligne, les en-têtes et le début du corps déjà reçu."""
    d = b""
    while b"\r\n\r\n" not in d:
        bout = s.recv(65536)
        if not bout or len(d) > TETE_MAX:
            return None
        d += bout
    tete, reste = d.split(b"\r\n\r\n", 1)
    premiere, *lignes = tete.decode("latin-1").split("\r\n")
    champs = []
    for ligne in lignes:
        nom, deux, valeur = ligne.partition(":")
        if not deux or nom != nom.strip():
            return None
        champs.append((nom, valeur.strip()))
    return premiere, champs, reste


def ecrire_tete(premiere, champs):
    return ("\r\n".join([premiere, *("%s: %s" % c for c in champs)]) + "\r\n\r\n").encode("latin-1")


def nom_permis(hote, ip):
    """L'adresse Tailscale du Mac ou son nom dans Tailscale : un site piégé ne peut pas se faire passer pour lui."""
    nom = re.sub(r":\d+$", "", hote).lower().rstrip(".")
    return nom == ip or nom.endswith(".ts.net") or bool(re.fullmatch(r"[a-z0-9-]*[a-z][a-z0-9-]*", nom))


def refuser(s, code, texte):
    corps = texte.encode()
    s.sendall(ecrire_tete("HTTP/1.1 " + code, [("Content-Type", "text/plain; charset=utf-8"),
                                             ("Content-Length", len(corps)), ("Connection", "close")]) + corps)


def pomper(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    try:
        b.shutdown(socket.SHUT_WR)
    except OSError:
        pass


def servir(client, pair, ip, port, chemin, cible=None):
    appli = None
    try:
        if ipaddress.ip_address(pair[0]) not in TAILNET:
            return
        client.settimeout(20)
        lu = lire_tete(client)
        if not lu:
            return
        premiere, champs, reste = lu
        hotes = [v for n, v in champs if n.lower() == "host"]
        origines = [v for n, v in champs if n.lower() == "origin"]
        if len(hotes) != 1 or not nom_permis(hotes[0], ip):
            return refuser(client, "403 Forbidden", "Adresse refusée.")
        hote = hotes[0]
        if any(o.lower() != "http://" + hote.lower() for o in origines):
            return refuser(client, "403 Forbidden", "Demande d'un autre site refusée.")
        morceaux = premiere.split(" ")
        if len(morceaux) != 3 or not morceaux[1].startswith("/"):
            return refuser(client, "400 Bad Request", "Demande illisible.")
        if chemin and morceaux[1].split("?")[0] != chemin:
            return refuser(client, "404 Not Found", "Seulement à la maison.")
        try:
            appli = socket.create_connection(("127.0.0.1", cible or port), 5)
        except OSError:
            return refuser(client, "502 Bad Gateway", "Cette appli ne répond pas sur le Mac.")
        ici = "127.0.0.1:%d" % port
        monte = any(n.lower() == "upgrade" for n, _ in champs)
        neufs = []
        for n, v in champs:
            bas = n.lower()
            if bas == "host":
                v = ici
            elif bas == "origin":
                v = "http://" + ici
            elif bas == "referer":
                v = v.replace("http://" + hote, "http://" + ici, 1)
            elif bas in ("expect", "keep-alive", "proxy-connection") or (bas == "connection" and not monte):
                continue
            neufs.append((n, v))
        if not monte:
            neufs.append(("Connection", "close"))  # une seule demande par connexion : chacune est donc vérifiée
        appli.settimeout(None)
        appli.sendall(ecrire_tete(premiere, neufs) + reste)
        client.settimeout(None)
        for s in (client, appli):
            s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        threading.Thread(target=pomper, args=(client, appli), daemon=True).start()
        lu = lire_tete(appli)
        if not lu:
            return
        premiere, champs, reste = lu
        if premiere.split(" ")[1:2] != ["101"]:
            champs = [(n, v) for n, v in champs if n.lower() not in ("connection", "keep-alive")] + [("Connection", "close")]
        champs = [(n, v.replace("http://" + ici, "http://" + hote, 1) if n.lower() == "location" else v) for n, v in champs]
        client.sendall(ecrire_tete(premiere, champs) + reste)
        pomper(appli, client)
    except (OSError, ValueError):
        pass
    finally:
        for s in (client, appli):
            if s:
                try:
                    s.shutdown(socket.SHUT_RDWR)  # réveille l'autre sens, encore en attente
                except OSError:
                    pass
                s.close()
        PLACES.release()


def ouvrir(ip, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # l'appli écoute déjà ce port sur toutes les adresses ; celle-ci, plus précise, passe devant pour Tailscale seulement
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((ip, port))
        s.listen(64)
    except OSError:
        s.close()
        raise
    return s


def ecouter(s, ip, port, chemin, cible=None):
    while True:
        try:
            client, pair = s.accept()
        except OSError:
            return  # porte fermée
        if not PLACES.acquire(blocking=False):
            client.close()
            continue
        threading.Thread(target=servir, args=(client, pair, ip, port, chemin, cible), daemon=True).start()


def fermer(s):
    try:
        s.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    s.close()


def garder():
    ouverts, dit = {}, None  # port -> (ip, chemin, porte)
    while True:
        ip = adresse()
        try:
            ports = lire_ports()
        except (OSError, ValueError, AttributeError) as e:
            print("ports.json illisible", repr(e), file=sys.stderr, flush=True)
            ports = {}
        for port, (i, chemin, s) in list(ouverts.items()):
            if i != ip or ports.get(port) != chemin:
                fermer(s)
                del ouverts[port]
        rates = []
        for port, chemin in ports.items() if ip else ():
            if port not in ouverts:
                try:
                    s = ouvrir(ip, port)
                except OSError:
                    rates.append(port)
                    continue
                ouverts[port] = (ip, chemin, s)
                threading.Thread(target=ecouter, args=(s, ip, port, chemin), daemon=True).start()
        # jamais l'adresse dans le journal
        etat = "Tailscale éteint, rien d'ouvert" if not ip else "ouverts : %s ; refusés : %s" % (sorted(ouverts), rates)
        if etat != dit:
            print(etat, flush=True)
            dit = etat
        time.sleep(10)


if __name__ == "__main__":
    if sys.argv[1:] == ["ports"]:
        for p, c in sorted(lire_ports().items()):
            print(p, c or "tout")
    else:
        garder()
