"""v4.9.25 (vraie carte Leaflet : lancer d'abord tests/build-leaflet.sh) : cachettes du superviseur.
Éric pose des cachettes dorées / argentées sur sa carte, en retire une, tire le trésor et le cadeau argenté maintenant ;
la liste reste sur le serveur (jamais dans /pause)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2e_common as E
# même téléphone que la v44 (vraie carte, Overpass simulé) : on reprend le début de son fichier (téléphone, check, prénoms), sans lancer ses tests
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "e2e_v44.py"), encoding="utf-8").read()
exec(_src.split('E.local_api("GET", "/__wipe")')[0])

E.local_api("GET", "/__wipe")
errs = []
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b, e = phone(pw, ERIC, errs)
    e.goto(E.SITE); e.wait_for_function("window.__wouaf !== undefined", timeout=15000); e.wait_for_timeout(6000)
    check("Éric superviseur (jeton)", bool(e.evaluate("__wouaf.supToken()")))
    # maison de la famille d'abord (le trésor en a besoin)
    E.local_api("POST", "/home-set", json.dumps({"token": e.evaluate("__wouaf.supToken()"), "lat": 48.8566, "lon": 2.3522}).encode())
    e.evaluate("__wouaf.openHuntAdmin()"); e.wait_for_timeout(2500)
    t = e.inner_text("#sheet")
    check("pas encore de cachettes : explication", "Pas encore de cachettes" in t, t[:400])
    check("« Tirer maintenant » caché sans cachette", not e.locator("#tmDg").is_visible() and not e.locator("#tmDs").is_visible())
    e.evaluate("document.querySelector('#tmap').scrollIntoView()")
    e.click("#tmMg"); e.wait_for_timeout(200)
    check("mode « poser » : bouton Arrêter", "Arrêter" in e.inner_text("#tmMg") and e.get_attribute("#tmMg", "aria-pressed") == "true")
    for x, y in [(120, 90), (220, 120), (160, 200)]:
        e.locator("#tmap").click(position={"x": x, "y": y}); e.wait_for_timeout(1200)
    e.click("#tmMs"); e.wait_for_timeout(200)
    check("passer aux argentées arrête les dorées", e.get_attribute("#tmMg", "aria-pressed") == "false" and e.get_attribute("#tmMs", "aria-pressed") == "true")
    e.locator("#tmap").click(position={"x": 90, "y": 160}); e.wait_for_timeout(1200)
    e.click("#tmMs"); e.wait_for_timeout(200)
    t = e.inner_text("#sheet")
    check("3 dorées · 1 argentée, sans recharger la fiche", "3 dorées" in t and "1 argentée" in t, t[:500])
    check("pas d'épingle 📍 posée en mode cachettes", "📍" not in e.inner_text("#tmap"))
    check("4 ronds sur la carte", e.locator("#tmap path.leaflet-interactive").count() == 4, e.locator("#tmap path.leaflet-interactive").count())
    check("boutons « Tirer maintenant »", e.locator("#tmDg").count() == 1 and e.locator("#tmDs").count() == 1)
    # toucher une cachette → « Retirer cette cachette »
    e.locator("#tmap path.leaflet-interactive").nth(1).click(force=True); e.wait_for_timeout(300)
    check("cachette choisie : bouton Retirer visible", e.locator("#tmCx").is_visible(), e.inner_text("#tmS"))
    check("texte : cachette dorée, sortie 0 fois", "Cachette dorée" in e.inner_text("#tmS") and "0 fois" in e.inner_text("#tmS"), e.inner_text("#tmS"))
    e.click("#tmCx"); e.wait_for_timeout(1500)
    check("retirée : 2 dorées, 3 ronds", "2 dorées" in e.inner_text("#sheet") and e.locator("#tmap path.leaflet-interactive").count() == 3)
    # tirer le trésor maintenant : deux touchers
    e.click("#tmDg"); e.wait_for_timeout(300)
    check("1er toucher : demande de confirmer", "Touche encore" in e.inner_text("#tmS"))
    e.click("#tmDg"); e.wait_for_timeout(2500)
    hp = e.evaluate("JSON.parse(localStorage.getItem('wouaf-hpos'))")
    check("trésor tiré dans les cachettes", bool(hp and hp.get("stash")), hp)
    check("texte : tiré dans tes cachettes", "tiré dans tes cachettes" in e.inner_text("#sheet"))
    e.click("#tmDs"); e.wait_for_timeout(2500)   # pas de cadeau argenté en cours : un seul toucher
    sv = e.evaluate("JSON.parse(localStorage.getItem('wouaf-silver'))")
    check("cadeau argenté tiré dans les cachettes", bool(sv and sv.get("stash")), sv)
    check("rond de la cachette tirée plus gros", e.evaluate("[...document.querySelectorAll('#tmap path.leaflet-interactive')].filter(p => p.getAttribute('stroke') === '#2b2b2b').length") == 2)
    # la liste ne sort jamais du serveur
    st, body = E.local_api("GET", "/pause"); body = body.decode()
    p = json.loads(body)
    check("/pause : trésor et cadeau, mais pas la liste", p["hpos"]["stash"] == hp["stash"] and "list" not in body and "stash\":[" not in body)
    st, body = E.local_api("POST", "/stash", json.dumps({"walker": "Léa"}).encode())
    check("un promeneur ne peut pas lire les cachettes", st == 403, st)
    b.close()

real = [x for x in errs if "Failed to load resource" not in x and "ERR_FAILED" not in x]
check("aucune erreur JavaScript", not real, real[:5])
print("\n" + ("OK" if not FAILS else "ÉCHECS : " + ", ".join(FAILS)))
sys.exit(1 if FAILS else 0)
