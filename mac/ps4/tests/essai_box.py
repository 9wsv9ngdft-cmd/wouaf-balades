"""Essaie Stop / Remettre avec une fausse box : python3 tests/essai_box.py"""
import json, os, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ICI)
MAC = "AA:BB:CC:00:11:22"
b = {"mode": 2, "liste": [{"mac": MAC, "band": 3}], "mdp": "secret", "connexions": 0, "ouvertes": 0, "ordres": [], "sourde": False}
class FausseBox(BaseHTTPRequestHandler):
    def rend(s, code, body="<html>", **h):
        raw = (json.dumps(body) if not isinstance(body, str) else body).encode()
        s.send_response(code); s.send_header("Content-Length", str(len(raw)))
        for k, v in h.items(): s.send_header(k.replace("_", "-"), v)
        s.end_headers(); s.wfile.write(raw)
    def ok(s): return "SESSIONID=s1" in (s.headers.get("Cookie") or "") and s.headers.get("X-XSRF-TOKEN") == "x1"
    def do_GET(s):
        import box
        if s.path == "/": return s.rend(401, Set_Cookie="SESSIONID=s1; Max-Age=600; HttpOnly")
        if s.path == "/ss-json/fgw.nonce.json":
            return s.rend(200, {"nonce": "n" * 32, "pad": None}) if "SESSIONID=s1" in (s.headers.get("Cookie") or "") else s.rend(403)
        if s.path == "/index.html":
            b["connexions"] += 1
            if s.headers.get("Authorization") != "Digest " + box.token("n" * 32, "admin", b["mdp"]): return s.rend(401)
            b["ouvertes"] += 1; return s.rend(200, X_XSRF_TOKEN="x1")
        if s.path == "/logout.cmd": b["ouvertes"] -= 1; return s.rend(200)
        if not s.ok(): return s.rend(200)  # comme la vraie : 200 et la page de connexion
        return s.rend(200, {"mode_2_4": b["mode"], "mode_5": b["mode"], "macFltList": b["liste"]})
    def do_PUT(s):
        body = json.loads(s.rfile.read(int(s.headers["Content-Length"])))
        if not s.ok(): return s.rend(200)
        b["ordres"].append(body)
        if not b["sourde"]: b["mode"] = body["mode_2_4"]
        s.rend(200, {})
    def log_message(s, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), FausseBox); threading.Thread(target=srv.serve_forever, daemon=True).start()
d = tempfile.mkdtemp()
env = {"PS4_BOX": f"127.0.0.1:{srv.server_port}", "PS4_BOX_ETAT": d + "/box.json", "PS4_BOX_MDP": "secret", "PS4_BOX_ATTENTE": "0.05",
       "PS4_PAGE_PORT": "8907", "PS4_IP": "127.0.0.1", "PS4_TOUS": "127.0.0.1", "PS4_UDP": "9988", "PS4_CADENCE": "0.2", "PS4_SESSION": d + "/s", "PS4_CONSOLE": d + "/c"}
os.environ.update(env)
import box
def va(chemin, corps=None, tete={"X-PS4": "1"}):
    try:
        r = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8907" + chemin, None if corps is None else json.dumps(corps).encode(), tete))
        return r.status, json.load(r)
    except urllib.error.HTTPError as e: return e.code, json.load(e)
p = subprocess.Popen([sys.executable, ICI + "/ps4.py"], stderr=subprocess.DEVNULL); time.sleep(1)
try:
    assert va("/etat.json")[1]["wifi"] is None
    assert va("/stop", {})[0] == 409 and not b["connexions"]
    # relier : un seul essai de connexion, mot de passe jamais écrit dans le fichier
    rep = iter(["secret", "12", "4321", "1111", "4321", "4321"])
    box.input = lambda q: ""; box.getpass.getpass = lambda q: next(rep); box.keychain_write = lambda *a: None
    box.relier()
    assert b["connexions"] == 1 and "secret" not in open(d + "/box.json").read() and "4321" not in open(d + "/box.json").read()
    assert os.stat(d + "/box.json").st_mode & 0o77 == 0
    assert va("/etat.json")[1]["wifi"] == {"coupe": True, "depuis": None}
    # sans l'en-tête de la page, ou avec un mauvais code : rien
    assert va("/remettre", {"code": "4321"}, {})[0] == 403
    assert va("/remettre", {"code": "0000"})[0] == 409 and va("/remettre", {})[0] == 409 and not b["ordres"]
    c, e = va("/remettre", {"code": "4321"}); assert c == 200 and e["wifi"]["coupe"] is False and b["mode"] == 0, e
    c, e = va("/stop", {}); assert c == 200 and e["wifi"]["coupe"] is True and e["wifi"]["depuis"] is not None and b["mode"] == 2, e
    assert va("/stop", {})[0] == 200 and b["ordres"] == [{"mode_2_4": 0}, {"mode_2_4": 2}]  # déjà coupé : aucun ordre
    # la box ne confirme pas
    b["sourde"] = True; c, e = va("/remettre", {"code": "4321"}); assert c == 409 and "confirmé" in e["error"] and va("/etat.json")[1]["wifi"]["coupe"]; b["sourde"] = False
    n = len(b["ordres"])
    b["mode"] = 1; assert "whitelist" in va("/remettre", {"code": "4321"})[1]["error"]; b["mode"] = 2
    b["liste"].append({"mac": "AA:AA:AA:AA:AA:AA", "band": 3}); assert "autre appareil" in va("/remettre", {"code": "4321"})[1]["error"]
    b["liste"] = []; assert "plus dans la liste" in va("/stop", {})[1]["error"]; b["liste"] = [{"mac": MAC, "band": 1}]
    assert "plus dans la liste" in va("/stop", {})[1]["error"]; b["liste"] = [{"mac": MAC, "band": 3}]
    assert len(b["ordres"]) == n and b["ouvertes"] == 0, "session laissée ouverte"
    # mot de passe changé : un seul essai, puis plus aucun
    b["mdp"] = "autre"; n = b["connexions"]
    assert "refuse" in va("/stop", {})[1]["error"] and "relier" in va("/stop", {})[1]["error"] and b["connexions"] == n + 1
    b["mdp"] = "secret"
    for _ in range(5): va("/remettre", {"code": "9"})
    assert "Attends" in va("/remettre", {"code": "4321"})[1]["error"]
    print("tout est bon")
finally: p.terminate()
