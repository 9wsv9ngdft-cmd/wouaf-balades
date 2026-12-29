"""Essaie la page avec une fausse PS4 : python3 tests/essai.py"""
import json, os, socket, subprocess, sys, tempfile, threading, time, urllib.request
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
now = {"code": "200 Ok", "jeu": "Fortnite", "id": "AABBCCDDEEFF", "parle": True}
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("127.0.0.1", 9987))
def ps4():
    while True:
        raw, who = s.recvfrom(2000)
        assert raw.startswith(b"SRCH")
        if now["parle"]:
            s.sendto((f"HTTP/1.1 {now['code']}\nhost-id:{now['id']}\nhost-type:PS4\n" + (f"running-app-name:{now['jeu']}\n" if now["jeu"] else "")).encode(), who)
threading.Thread(target=ps4, daemon=True).start()
env = {**os.environ, "PS4_PAGE_PORT": "8906", "PS4_IP": "127.0.0.1", "PS4_TOUS": "127.0.0.1", "PS4_UDP": "9987", "PS4_CADENCE": "0.1", "PS4_SESSION": tempfile.mktemp(), "PS4_CONSOLE": tempfile.mktemp()}
def lance():
    p = subprocess.Popen([sys.executable, ICI + "/ps4.py"], env=env, stderr=subprocess.DEVNULL); time.sleep(1); return p
def etat(): return json.load(urllib.request.urlopen("http://127.0.0.1:8906/etat.json"))
def attend(test, t=40):
    end = time.time() + t
    while time.time() < end:
        e = etat()
        if test(e): return e
        time.sleep(.2)
    raise SystemExit(f"raté : {e}")
p = lance()
try:
    e = attend(lambda e: e["etat"] == "allumee"); assert e["jeu"] == "Fortnite" and not e["sur"], e
    now["jeu"] = "Rocket League"; e = attend(lambda e: e["jeu"] == "Rocket League"); assert e["jeu_sur"] and not e["sur"], e
    p.terminate(); p.wait(); p = lance()
    e = etat(); assert e["jeu"] == "Rocket League" and e["jeu_sur"], ("redémarrage", e)
    now.update(code="620 Server Standby", jeu=None); e = attend(lambda e: e["etat"] == "veille"); assert e["sur"] and e["jeu"] is None
    now.update(code="200 Ok"); e = attend(lambda e: e["etat"] == "allumee"); assert e["sur"] and e["depuis"] < 5 and e["jeu"] is None
    now["id"] = "AUTRECONSOLE"; attend(lambda e: e["etat"] == "absente")
    now["id"] = "AABBCCDDEEFF"; attend(lambda e: e["etat"] == "allumee")
    now["parle"] = False; attend(lambda e: e["etat"] == "absente")
    print("tout est bon")
    if "--garde" in sys.argv: now.update(parle=True, jeu="Fortnite"); time.sleep(600)
finally:
    p.terminate()
