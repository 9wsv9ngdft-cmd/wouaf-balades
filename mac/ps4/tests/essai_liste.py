"""Essai unique sur la vraie box, au moment choisi par Eric : filtre toujours allumé, on ajoute / retire la PS4 de la liste.

python3 essai_liste.py            lit la box, n'y change rien
python3 essai_liste.py --go IP…   fait l'essai (IP : la PS4 d'abord, puis d'autres appareils en Wi-Fi à surveiller)
Quoi qu'il arrive, remet tout comme avant : filtre éteint, PS4 dans la liste.
"""
import os, subprocess, sys, threading, time
sys.path.insert(0, os.environ.get("PS4_DOSSIER") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import box
RULE = "/fwmngt.cmd?request=mac-filtering-rule"
VITE = float(os.environ.get("PS4_BOX_ATTENTE", "1"))
vu, fini = {}, threading.Event()  # ip -> [(heure, répond)]

def repond(ip):
    cmd = ["ping", "-c1", "-W1000" if sys.platform == "darwin" else "-W1", ip]
    return subprocess.run(cmd, capture_output=True).returncode == 0

def guette(ip):
    while not fini.is_set():
        t = time.time(); vu.setdefault(ip, []).append((t, repond(ip)))
        fini.wait(max(0, 1 - (time.time() - t)))

def bilan(nom, debut):
    for i, (ip, l) in enumerate(vu.items()):
        l = [x for x in l if x[0] >= debut]
        print(f"  {nom} | {'PS4  ' if not i else 'autre'} {ip} : {sum(not ok for _, ok in l)} réponses manquées sur {len(l)}, à la fin {'répond' if l and l[-1][1] else 'ne répond pas'}", flush=True)

def ouvre():
    d = box.load()
    if d.get("refus"): raise SystemExit("Box à relier de nouveau : aucun essai.")
    return d["mac"], box.Session(d["user"], box.keychain_read(d["user"]))

def fait(nom, methode, chemin, corps, voulu, attente):
    """Un ordre, relu sur la box, puis on regarde les appareils pendant `attente` secondes."""
    print(f"{time.strftime('%H:%M:%S')} {nom}", flush=True); debut = time.time(); code = "coupé"
    try:
        mac, s = ouvre()
        with s:
            try: code = s.call(methode, chemin, corps)[0]
            except (OSError, box.http.client.HTTPException): pass
            for _ in range(8):
                time.sleep(2 * VITE)
                try: now = s.filter()
                except (box.Souci, OSError, box.http.client.HTTPException): continue
                if voulu(now): break
            else: raise box.Souci(f"pas confirmé par la box (réponse {code})")
    finally:
        fini.wait(max(0, attente * VITE - (time.time() - debut))); bilan(nom, debut)

def dedans(mac): return lambda n: any(x["mac"].upper() == mac for x in n["macFltList"])
def vide(n): return not n["macFltList"]
def mode(m): return lambda n: n["mode_2_4"] == m

def remet(mac):
    """Retour à l'état de départ ; réessaie, car c'est le plus important."""
    for essai in range(4):
        try:
            _, s = ouvre()
            with s: now = s.filter()
            if now["mode_2_4"] != box.OFF: fait("Remise en état : filtre éteint", "PUT", box.FILTER, {"mode_2_4": box.OFF}, mode(box.OFF), 60)
            if not dedans(mac)(now): fait("Remise en état : PS4 dans la liste", "POST", RULE, {"band": 3, "mac": mac}, dedans(mac), 15)
            _, s = ouvre()
            with s: now = s.filter()
            if mode(box.OFF)(now) and dedans(mac)(now): print("Tout est comme avant."); return True
        except box.Refus: break  # la box se bloquerait
        except (box.Souci, OSError, box.http.client.HTTPException) as e: print("  ", e)
        time.sleep(10 * VITE)
    print("ATTENTION : la box n'est pas revenue à l'état de départ."); return False

def main():
    mac, s = ouvre()
    with s: now = s.filter()
    seul = [x["mac"].upper() for x in now["macFltList"]] == [mac]
    print("Filtre :", now["mode_2_4"], "| seulement la PS4 dans la liste :", seul)
    if "--go" not in sys.argv: return
    if now["mode_2_4"] != box.OFF or not seul: raise SystemExit("La box n'est pas dans l'état prévu (filtre éteint, PS4 seule) : rien n'est fait.")
    ips = sys.argv[sys.argv.index("--go") + 1:]
    for ip in ips: threading.Thread(target=guette, args=(ip,), daemon=True).start()
    time.sleep(5 * VITE); bilan("Avant", 0)
    regle = {"band": 3, "mac": mac}
    try:
        fait("1. PS4 retirée de la liste (filtre éteint)", "DELETE", RULE, regle, vide, 30)
        fait("2. Filtre allumé, liste vide : ne doit bloquer personne", "PUT", box.FILTER, {"mode_2_4": box.DENY}, mode(box.DENY), 90)
        if ips and not any(ok for ip in ips for _, ok in vu.get(ip, [])[-3:]): raise box.Souci("Plus aucun appareil ne répond : j'arrête.")
        fait("3. STOP par la liste", "POST", RULE, regle, dedans(mac), 60)
        fait("4. REMETTRE par la liste", "DELETE", RULE, regle, vide, 60)
    except (box.Souci, OSError, box.http.client.HTTPException) as e: print("Essai arrêté :", e)
    finally:
        bon = remet(mac); fini.set()
    raise SystemExit(0 if bon else 1)

if __name__ == "__main__": main()
