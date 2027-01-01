"""Un faux Chromecast : il parle le même langage et garde les ordres reçus. Rien ne sort de l'ordinateur."""
import json, os, socket, ssl, struct, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.update(PROJ_CAST="127.0.0.1", PROJ_CAST_PORT="18009", PROJ_INFO_PORT="18008", PROJ_PORT="18105")
import videoproj as v

class Faux:
    def __init__(self, dossier):
        self.name, self.got, self.link, self.play = "Salon", [], None, "PLAYING"
        self.volume, self.app, self.at = {"level": .4, "muted": False, "controlType": "attenuation"}, None, 600
        cert = os.path.join(dossier, "c.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", cert + "k", "-out", cert, "-subj", "/CN=faux"], check=True, capture_output=True)
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); self.tls.load_cert_chain(cert, cert + "k")
        self.door = socket.create_server(("127.0.0.1", 18009))
        faux = self
        class Info(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({"name": faux.name}).encode())
            def log_message(self, *a): pass
        threading.Thread(target=HTTPServer(("127.0.0.1", 18008), Info).serve_forever, daemon=True).start()
        threading.Thread(target=self.serve, daemon=True).start()
    def film(self, on=True):
        self.app = {"appId": "CA5E8412", "displayName": "Netflix", "sessionId": "s1", "transportId": "t1"} if on else None
        self.receiver()
        if on: self.media()
    def send(self, space, body, src):
        raw = v.pack(space, body, "videoproj")[4:].replace(b"\x12\x09videoproj", b"\x12" + v.number(len(src)) + src.encode(), 1)
        try: self.link.sendall(struct.pack(">I", len(raw)) + raw)
        except (OSError, AttributeError): pass
    def receiver(self):
        apps = [self.app] if self.app else [{"appId": v.IDLE, "displayName": "Backdrop", "isIdleScreen": True, "sessionId": "s0", "transportId": "t0"}]
        self.send("receiver", {"type": "RECEIVER_STATUS", "requestId": 0, "status": {"applications": apps, "volume": self.volume}}, "receiver-0")
    def media(self, short=False):
        s = {"mediaSessionId": 7, "playerState": self.play, "currentTime": self.at, "playbackRate": 1, "supportedMediaCommands": 15}
        if not short: s["media"] = {"duration": 5400, "metadata": {"title": "Le Grand Bleu des Montagnes", "subtitle": "Film", "images": []}}
        self.send("media", {"type": "MEDIA_STATUS", "requestId": 0, "status": [s]}, "t1")
    def exactly(self, n):
        out = b""
        while len(out) < n:
            p = self.link.recv(n - len(out))
            if not p: raise OSError
            out += p
        return out
    def serve(self):
        while True:
            raw = self.door.accept()[0]
            try:
                self.link = self.tls.wrap_socket(raw, server_side=True)
                while True:
                    _, m = v.unpack(self.exactly(struct.unpack(">I", self.exactly(4))[0]))
                    self.hear(m)
            except OSError: pass
    def hear(self, m):
        t = m["type"]
        if t == "PING": return self.send("tp.heartbeat", {"type": "PONG"}, "receiver-0")
        if t == "CONNECT": return
        if t != "GET_STATUS": self.got.append(m)
        if t == "SET_VOLUME": self.volume.update(m["volume"])
        if t == "STOP": self.app = None
        if t in ("GET_STATUS", "SET_VOLUME", "STOP"):
            self.receiver()
            if t == "GET_STATUS" and self.app: self.media()
        if t in ("PAUSE", "PLAY", "SEEK"):
            self.play = {"PAUSE": "PAUSED", "PLAY": "PLAYING"}.get(t, self.play); self.at = m.get("currentTime", self.at); self.media(True)
