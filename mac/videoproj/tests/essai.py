"""python3 tests/essai.py [dossier des images] : la page et le serveur, avec un faux Chromecast."""
import json, os, sys, tempfile, threading, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from faux import Faux, v
from http.server import ThreadingHTTPServer
out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
f = Faux(tempfile.mkdtemp())
threading.Thread(target=v.caster.run, daemon=True).start()
threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", 18105), v.Site).serve_forever, daemon=True).start()
U = "http://127.0.0.1:18105/"
def get(): return json.load(urllib.request.urlopen(U + "etat.json"))
def post(o, kind="application/json"):
    try: return urllib.request.urlopen(urllib.request.Request(U + "ordre", json.dumps({"ordre": o}).encode(), {"Content-Type": kind})).status
    except urllib.error.HTTPError as e: return e.code
def wait(ok, why, limit=8):
    end = time.time() + limit
    while time.time() < end:
        if ok(): print("ok ", why); return
        time.sleep(.05)
    sys.exit(f"RATÉ : {why}\n{get()}\n{f.got}")
def last(t): return next((m for m in reversed(f.got) if m["type"] == t), None)

s = get(); wait(lambda: s["relie"] and s["appli"] is None and s["son"] == 40, "l'écran de veille n'est pas une appli")
f.film(); wait(lambda: get().get("titre") == "Le Grand Bleu des Montagnes", "le titre du film arrive tout seul")
post("pause"); wait(lambda: get()["lecture"] == "pause" and get()["titre"], "pause, titre gardé")
post("lecture"); wait(lambda: get()["lecture"] == "lecture", "lecture")
f.at = 600; f.media(); time.sleep(.3)
wait(lambda: abs(get()["temps"] - 600) < 2, "le temps")
post("avancer"); post("avancer"); wait(lambda: last("SEEK") and abs(last("SEEK")["currentTime"] - 660) < 3, "avancer deux fois = 1 minute")
post("reculer"); wait(lambda: abs(last("SEEK")["currentTime"] - 650) < 3, "reculer de 10 s")
post("plus"); post("plus"); wait(lambda: f.volume["level"] == .5, "son plus, deux fois")
post("muet"); wait(lambda: f.volume["muted"], "son coupé")
post("plus"); wait(lambda: not f.volume["muted"], "son plus remet le son")
assert post("exploser") == 400 and post("pause", "text/plain") == 404; print("ok  ordres inconnus et étrangers refusés")
old = f.link; old.close(); wait(lambda: get() and f.link is not old, "liaison coupée vue", 12); wait(lambda: get()["relie"] and get().get("titre"), "liaison coupée : il se relie tout seul", 12)
post("arreter"); wait(lambda: get()["appli"] is None, "arrêter")

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
    page = b.new_page(viewport={"width": 393, "height": 760}, device_scale_factor=2)
    errors = []; page.set_default_timeout(6000); page.on("console", lambda m: print("   page :", m.text)); page.on("pageerror", lambda e: (errors.append(str(e)), print("   erreur :", e)))
    page.goto(U); page.wait_for_timeout(1500); print("   ", repr(page.inner_text("#titre"))); page.wait_for_function("document.querySelector('#titre').textContent.startsWith('Prêt')")
    page.screenshot(path=out + "/1-pret.png")
    page.click("#plus"); page.click("#choix >> text=Netflix"); page.click("#choix >> text=Molotov"); page.click("#choix >> text=YouTube"); page.screenshot(path=out + "/2-plus.png")
    page.click("#dplus [data-ferme]"); page.reload(); assert page.locator("#applis button").count() == 4; print("ok  mes applis sont retenues")
    f.play = "PLAYING"; f.at = 1500; f.film(); page.wait_for_function("document.querySelector('#titre').textContent.startsWith('Le Grand')")
    page.wait_for_timeout(900); page.screenshot(path=out + "/3-film.png")
    page.click("#pause"); wait(lambda: f.play == "PAUSED", "toucher Pause met en pause"); assert page.inner_text("#pausemot") == "Lecture"
    page.wait_for_timeout(900); page.screenshot(path=out + "/4-pause.png")
    page.click("#pause"); wait(lambda: f.play == "PLAYING", "toucher Lecture relance")
    page.click("#options"); page.wait_for_timeout(200); page.screenshot(path=out + "/5-options.png"); page.click("#doptions [data-ferme]")
    for w, h in ((375, 647), (320, 548), (393, 760), (430, 860)):
        page.set_viewport_size({"width": w, "height": h}); page.wait_for_timeout(100)
        o = page.evaluate("[app.scrollHeight-app.clientHeight, document.documentElement.scrollWidth-innerWidth]"); print("   écran", w, h, "dépasse de", o)
        if w == 320: page.screenshot(path=out + "/6-petit.png")
    assert not errors, errors
    b.close()
f.name = "Autre"; f.link.close(); wait(lambda: not get()["relie"], "un autre Chromecast à la même adresse n'est pas commandé", 20)
assert post("pause") == 502
print("tout est bon")
