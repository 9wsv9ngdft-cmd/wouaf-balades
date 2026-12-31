"""Passage Tailscale : qui passe, qui est refusé, ce que l'appli reçoit. python3 tests/dehors_test.py"""
import http.client, ipaddress, os, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mac", "dehors"))
import passerelle as p

vu = []


class Appli(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        vu.append((self.command, self.path, dict(self.headers)))
        n = int(self.headers.get("Content-Length") or 0)
        corps = self.rfile.read(n) if n else b"bonjour"
        if self.path == "/va":
            self.send_response(302)
            self.send_header("Location", "http://%s/tele/" % self.headers["Host"])
        else:
            self.send_response(200)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)
    do_POST = do_GET

    def log_message(self, *a):
        pass


appli = ThreadingHTTPServer(("0.0.0.0", 0), Appli)
PORT = appli.server_address[1]
threading.Thread(target=appli.serve_forever, daemon=True).start()
porte = socket.create_server(("127.0.0.1", 0))
P = porte.getsockname()[1]
IP = "100.101.102.103"
threading.Thread(target=p.ecouter, args=(porte, IP, PORT, ""), daemon=True).start()


def va(chemin="/", hote=IP + ":%d" % PORT, methode="GET", corps=None, **h):
    c = http.client.HTTPConnection("127.0.0.1", P, timeout=5)
    c.request(methode, chemin, corps, {"Host": hote, **h})
    r = c.getresponse()
    return r.status, r.read(), dict(r.getheaders())


def rien(**k):
    try:
        va(**k)
        return False
    except (http.client.HTTPException, OSError):
        return True


assert rien() and not vu, "une visite qui ne vient pas de Tailscale est coupée sans réponse"
p.TAILNET = ipaddress.ip_network("127.0.0.0/8")  # pour le test, ce poste joue le téléphone
assert va()[:2] == (200, b"bonjour")
assert vu[-1][2]["Host"] == "127.0.0.1:%d" % PORT and vu[-1][2]["Connection"] == "close"
for nom in ("mac-mini", "mac-mini.exemple.ts.net:8098"):
    assert va(hote=nom)[0] == 200, nom
n = len(vu)
for nom in ("piege.com", "192.168.1.101", "100.101.102.104", "exemple.ts.net.piege.com"):
    assert va(hote=nom)[0] == 403, nom
assert va(Origin="http://piege.com")[0] == 403 and va(Origin="null")[0] == 403 and len(vu) == n
gros = b"x" * 300000
s, corps, _ = va("/envoi", methode="POST", corps=gros, Origin="http://%s:%d" % (IP, PORT))
assert s == 200 and corps == gros and vu[-1][2]["Origin"] == "http://127.0.0.1:%d" % PORT
assert va("/va")[2]["Location"] == "http://%s:%d/tele/" % (IP, PORT)
# deux demandes collées dans la même connexion : la seconde ne passe pas sans contrôle
n = len(vu)
with socket.create_connection(("127.0.0.1", P)) as c:
    c.settimeout(5)
    c.sendall(("GET /un HTTP/1.1\r\nHost: %s\r\n\r\nGET /deux HTTP/1.1\r\nHost: piege.com\r\n\r\n" % IP).encode())
    try:
        while c.recv(65536):
            pass
    except OSError:
        pass
assert [v[1] for v in vu[n:]] == ["/un"]
# un seul chemin ouvert
seul = socket.create_server(("127.0.0.1", 0))
threading.Thread(target=p.ecouter, args=(seul, IP, PORT, "/oiseau.wav"), daemon=True).start()
P = seul.getsockname()[1]
assert va("/agenda")[0] == 404 and va("/oiseau.wav?id=3")[0] == 200
# appli arrêtée
appli.shutdown(); appli.server_close()
assert va("/oiseau.wav")[0] == 502
time.sleep(.3)
assert all(p.PLACES.acquire(blocking=False) for _ in range(200)), "toutes les places sont rendues"
assert all(isinstance(k, int) for k in p.lire_ports())
print("ok")
