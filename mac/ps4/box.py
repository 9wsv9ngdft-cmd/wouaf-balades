"""Couper ou remettre le Wi-Fi de la PS4 sur la box SFR (Box 8, page WiFi › Filtrage MAC).

La box refuse les appareils de sa liste quand le filtre est allumé : on ne touche qu'à cet interrupteur,
jamais à la liste ni au reste du Wi-Fi. Le mot de passe reste dans le Trousseau du Mac.
"""

import base64
import getpass
import hashlib
import hmac
import http.client
import json
import os
import subprocess
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOST = os.environ.get("PS4_BOX", "192.168.1.1")
SAVE = os.environ.get("PS4_BOX_ETAT", os.path.join(HERE, "box.json"))
KEY = "fr.maison.ps4.box"  # nom dans le Trousseau
FILTER = "/fwmngt.cmd?request=mac-filtering"
OFF, ONLY, DENY = 0, 1, 2  # ONLY (« whitelist ») couperait tous les autres : jamais envoyé
TRIES, PAUSE = 5, 600  # codes ratés, puis attente en secondes


class Souci(Exception):
    """Un problème à expliquer tel quel à la personne."""


class Refus(Souci):
    pass


def h(text):
    return hashlib.sha256(text.encode()).hexdigest()


def token(nonce, user, password):
    def part(x):
        return hmac.new(nonce.encode(), h(x).encode(), hashlib.sha256).hexdigest()
    return h(part(user) + part(password))


class Session:
    """Une connexion à la box, toujours refermée à la fin."""

    def __init__(self, user, password):
        self.cookies, self.xsrf = {}, None
        self.call("GET", "/")  # sans cette première page, la box refuse la suite
        nonce = self.json("/ss-json/fgw.nonce.json")["nonce"]
        self.xsrf = None
        code, _ = self.call("GET", "/index.html", auth="Digest " + token(nonce, user, password))
        if code in (401, 403):
            raise Refus("La box refuse l’identifiant ou le mot de passe." if code == 401 else "La box refuse la connexion (403) : trop d’essais, ou quelqu’un y est déjà connecté.")
        if code != 200 or not self.xsrf:
            raise Souci("La box n’a pas répondu comme prévu.")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            self.call("GET", "/logout.cmd")
        except (OSError, http.client.HTTPException):
            pass

    def call(self, method, path, body=None, auth=None):
        head = {"Accept": "application/json, text/plain, */*"}
        if self.cookies:
            head["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        if self.xsrf:
            head["X-XSRF-TOKEN"] = self.xsrf
        if auth:
            head["Authorization"] = auth
        if body is not None:
            body = json.dumps(body, separators=(",", ":"))
            head["Content-Type"] = "application/json;charset=utf-8"
        c = http.client.HTTPConnection(HOST, timeout=10)
        try:
            c.request(method, path, body, head)
            r = c.getresponse()
            raw = r.read()
        finally:
            c.close()
        for line in r.headers.get_all("Set-Cookie") or []:
            k, _, v = line.split(";")[0].partition("=")
            self.cookies[k.strip()] = v.strip()
        self.xsrf = r.headers.get("X-XSRF-TOKEN") or self.xsrf
        return r.status, raw

    def json(self, path):
        code, raw = self.call("GET", path)
        try:
            found = json.loads(raw)
            if code == 200 and isinstance(found, dict):
                return found
        except ValueError:
            pass
        raise Souci("La box n’a pas répondu comme prévu.")

    def filter(self):
        found = self.json(FILTER)
        if not isinstance(found.get("mode_2_4"), int) or not isinstance(found.get("macFltList"), list):
            raise Souci("La box n’a pas répondu comme prévu.")
        return found


def keychain_read(user):
    if "PS4_BOX_MDP" in os.environ:  # essais seulement
        return os.environ["PS4_BOX_MDP"]
    r = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", KEY, "-a", user, "-w"], capture_output=True, text=True, timeout=10)
    if r.returncode:
        raise Souci("Le Mac ne retrouve plus le mot de passe de la box.")
    return base64.b64decode(r.stdout.strip()).decode()


def keychain_write(user, password):
    # par l'entrée de la commande : le mot de passe n'apparaît pas dans la liste des programmes
    line = f'add-generic-password -U -s {KEY} -a "{user}" -T /usr/bin/security -w {base64.b64encode(password.encode()).decode()}\n'
    subprocess.run(["/usr/bin/security", "-i"], input=line, text=True, capture_output=True, timeout=10)
    if keychain_read(user) != password:
        raise Souci("Le Trousseau n’a pas gardé le mot de passe.")


def load():
    try:
        with open(SAVE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def store(data):
    tmp = SAVE + ".tmp"
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(data, f)
    os.replace(tmp, SAVE)


def scramble(code, salt):
    return hashlib.pbkdf2_hmac("sha256", code.encode(), bytes.fromhex(salt), 200000).hex()


class Box:
    def __init__(self):
        self.busy = threading.Lock()
        self.guard = threading.Lock()
        self.wrong, self.until = 0, 0

    def report(self):
        d = load()
        if not d.get("mac") or not d.get("code"):
            return None
        return {"coupe": d["coupe"], "depuis": round(time.time() - d["at"]) if d.get("at") else None}

    def check_code(self, code):
        d = load()
        with self.guard:  # un code à la fois, sinon on pourrait en essayer beaucoup d'un coup
            if time.monotonic() < self.until:
                raise Souci("Trop de codes ratés. Attends 10 minutes.")
            if hmac.compare_digest(scramble(str(code), d["sel"]), d["code"]):
                self.wrong = 0
                return
            self.wrong += 1
            if self.wrong >= TRIES:
                self.wrong, self.until = 0, time.monotonic() + PAUSE
        raise Souci("Ce n’est pas le bon code.")

    def turn(self, cut):
        """Allume (cut) ou éteint le filtre, puis relit la box pour être sûr."""
        if not self.busy.acquire(blocking=False):
            raise Souci("Je suis déjà en train de le faire.")
        try:
            d = load()
            if not d.get("mac"):
                raise Souci("Le bouton n’est pas encore relié à la box.")
            if d.get("refus"):
                raise Souci("Le mot de passe de la box a changé. Il faut relier la box de nouveau sur le Mac.")
            want = DENY if cut else OFF
            try:
                with Session(d["user"], keychain_read(d["user"])) as s:
                    now = s.filter()
                    lines = {str(x.get("mac", "")).upper(): x.get("band") for x in now["macFltList"]}
                    if now["mode_2_4"] == ONLY:
                        raise Souci("Le filtre de la box est sur « whitelist ». Je n’y touche pas.")
                    if cut and lines.get(d["mac"]) not in (3, 7):
                        raise Souci("La PS4 n’est plus dans la liste de la box, en 2,4 et 5 GHz.")
                    if set(lines) - {d["mac"]}:
                        raise Souci("Il y a un autre appareil dans la liste de la box. Je n’y touche pas.")
                    if now["mode_2_4"] != want:
                        try:
                            s.call("PUT", FILTER, {"mode_2_4": want})
                        except (OSError, http.client.HTTPException):
                            pass  # la relecture dira si l'ordre est passé
                        for wait in (1, 3, 6):
                            time.sleep(wait * WAIT)
                            try:
                                now = s.filter()
                            except (Souci, OSError, http.client.HTTPException):
                                continue
                            if now["mode_2_4"] == want and now.get("mode_5", want) == want:
                                break
                        else:
                            raise Souci("La box n’a pas confirmé. Regarde sur sa page, WiFi › Filtrage MAC.")
            except Refus:
                store({**load(), "refus": True})  # aucun nouvel essai tout seul : la box se bloquerait
                raise
            except (OSError, http.client.HTTPException, KeyError, subprocess.SubprocessError):
                raise Souci("La box ne répond pas.")
            if d["coupe"] != cut or not d.get("at"):
                store({**load(), "coupe": cut, "at": time.time()})
        finally:
            self.busy.release()


WAIT = float(os.environ.get("PS4_BOX_ATTENTE", "1"))


def relier():
    """Sur le Mac, une seule fois : mot de passe de la box, puis code pour « Remettre »."""
    print("\nRelier le bouton PS4 à la box. Rien ne s’affiche quand tu tapes, c’est normal.\n")
    user = input("Identifiant de la box (Entrée pour « admin ») : ").strip() or "admin"
    if any(c in user for c in '"\\') or not user.isprintable():
        raise Souci("Cet identifiant n’est pas possible.")
    password = getpass.getpass("Mot de passe de la box : ")
    if not password or not (user + password).isascii():
        raise Souci("Mot de passe vide ou avec un accent : je ne sais pas l’envoyer à la box.")
    with Session(user, password) as s:
        now = s.filter()
    lines = now["macFltList"]
    if len(lines) != 1 or lines[0].get("band") not in (3, 7) or now["mode_2_4"] == ONLY:
        raise Souci("Dans la box, la liste doit contenir seulement la PS4, en 2,4 et 5 GHz, en « blacklist ».")
    print("La box a accepté.\n")
    while True:
        code = getpass.getpass("Choisis un code de 4 à 8 chiffres pour « Remettre le Wi-Fi » : ")
        if not (code.isascii() and code.isdigit() and 4 <= len(code) <= 8):
            print("Il faut 4 à 8 chiffres.")
        elif getpass.getpass("Encore une fois : ") != code:
            print("Les deux codes sont différents.")
        else:
            break
    keychain_write(user, password)
    salt = os.urandom(16).hex()
    store({"user": user, "mac": lines[0]["mac"].upper(), "coupe": now["mode_2_4"] == DENY, "at": None, "sel": salt, "code": scramble(code, salt)})
    print("\nC’est relié. Tu peux fermer cette fenêtre.")


if __name__ == "__main__":
    try:
        relier()
    except Souci as e:
        raise SystemExit(f"\n{e}\nRien n’a été enregistré.")
    except (OSError, http.client.HTTPException, KeyError):
        raise SystemExit("\nLa box ne répond pas. Rien n’a été enregistré.")
