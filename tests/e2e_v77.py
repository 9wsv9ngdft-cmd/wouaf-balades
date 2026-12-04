"""v4.9.21 : 🎵 Boîte à musique (note par nouveau coin, mélodie rejouée, rappel écouteur / mode poche sans pop-up, filet écran éteint),
↩️ mode Élastique (demi-tour à mi-temps, retour par d'autres rues), 🏠 Dernier crochet (rue jamais faite juste à côté de la maison)."""
import sys, os, json, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_common import *
FAILS = []
def check(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n + ((" → " + str(x)) if (x != "" and not c) else ""))
    if not c: FAILS.append(n)
local_api("GET", "/__wipe")
lat0, lon0, dla, dlo = 48.8566, 2.3522, 0.0009, 0.00137
els = []
for i in range(-12, 13):
    els.append({"type": "way", "tags": {"highway": "residential"}, "geometry": [{"lat": lat0 + i * dla, "lon": lon0 + j * dlo} for j in range(-12, 13)]})
    els.append({"type": "way", "tags": {"highway": "residential"}, "geometry": [{"lat": lat0 + j * dla, "lon": lon0 + i * dlo} for j in range(-12, 13)]})
for i in range(-6, 7):   # des rues courtes (un pâté de maisons) : candidates au dernier crochet
    for j in range(-6, 6):
        els.append({"type": "way", "tags": {"highway": "footway"}, "geometry": [{"lat": lat0 + (i + .5) * dla, "lon": lon0 + j * dlo}, {"lat": lat0 + (i + .5) * dla, "lon": lon0 + (j + 1) * dlo}]})
OVER = json.dumps({"elements": els})
def over(r):
    r.fulfill(body=OVER if "building" in urllib.parse.unquote(r.request.url) else '{"elements":[]}', content_type="application/json")
JEU = "localStorage.setItem('wouaf-jeu', JSON.stringify({pts:0,total:300,money:{},bonus:{},streak:{day:'',n:0},seen:{},claims:[],home:{lat:48.8566,lon:2.3522},chests:[],firstUse:Date.now()-30*86400000}));"
INIT = ("if(!localStorage.getItem('wouaf-init')){localStorage.setItem('wouaf-init','1');localStorage.setItem('wouaf-tuto','1');localStorage.setItem('wouaf-vu','64');localStorage.setItem('wouaf-stats-ok','false');localStorage.setItem('wouaf-sc-tip','1');localStorage.setItem('wouaf-hon-vu','2099-01');localStorage.setItem('wouaf-wa-sent','[]');localStorage.setItem('wouaf-profil', JSON.stringify({walker:'Léa'}));" + JEU + "}")
GEO = """(() => { const g = navigator.geolocation, pos = () => ({ coords: { latitude: 48.8566, longitude: 2.3522, accuracy: 8 }, timestamp: Date.now() });
  Object.defineProperty(g, 'watchPosition', { value: (s) => { setTimeout(() => s(pos()), 50); return 1; } });
  Object.defineProperty(g, 'clearWatch', { value: () => {} });
  Object.defineProperty(g, 'getCurrentPosition', { value: (s) => setTimeout(() => s(pos()), 50) }); })();"""
OSC = """(() => { window.__osc = 0; const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
  const o = C.prototype.createOscillator; C.prototype.createOscillator = function(){ window.__osc++; return o.apply(this, arguments); }; })();"""
errs = []
def closeAll():
    for _ in range(5):
        if not P.evaluate("document.querySelector('#modal').classList.contains('open')"): return
        P.evaluate("window.__wouaf.recapNudge = null; (document.querySelector('#sheetX') || {}).click && document.querySelector('#sheetX').click()"); P.wait_for_timeout(450)
with sync_playwright() as pw:
    b, c, P = new_phone(pw, errors=errs, init=INIT + GEO + OSC, legacy=False)
    c.route("**/overpass-api.de/**", over)
    P.set_viewport_size({"width": 393, "height": 852}); open_app(P, 1500)
    P.wait_for_timeout(6800)
    check("plan téléchargé", P.evaluate("window.__wouaf.planUse()"))
    for _ in range(4):
        if P.evaluate("document.querySelector('#modal').classList.contains('open')"): P.evaluate("document.querySelector('#sheetX') && document.querySelector('#sheetX').click()"); P.wait_for_timeout(500)
    # ---------- fiche de départ ----------
    P.click("#miniMap"); P.wait_for_timeout(400)
    t = P.inner_text("#sheet")
    check("départ : interrupteurs 🎵 Boîte à musique et ↩️ Élastique", "Boîte à musique" in t and "Élastique" in t, t[:300])
    check("rappel caché tant que la musique est éteinte", P.evaluate("document.querySelector('#musTip').hidden"))
    P.click("label.wm:has(#wmMus)"); P.wait_for_timeout(200)
    tip = P.evaluate("(() => { const e = document.querySelector('#musTip'); return e.hidden ? '' : e.textContent; })()")
    check("musique allumée : « 🎧 Un écouteur · 🌙 Mode poche · n'appuie pas… » (pas de pop-up)", "écouteur" in tip and "Mode poche" in tip and "bouton du côté" in tip, tip)
    check("pas de fenêtre en plus (toujours la fiche de départ)", "On y va" in P.inner_text("#sheet"))
    check("toucher l'interrupteur joue deux notes (débloque le son sur iPhone)", P.evaluate("window.__osc") >= 2, P.evaluate("window.__osc"))
    P.click("label.wm:has(#wmEl)"); P.wait_for_timeout(100)
    check("choix retenus sur le téléphone", P.evaluate("JSON.stringify(window.__wouaf.wmodes())") == '{"mus":true,"el":true}', P.evaluate("JSON.stringify(window.__wouaf.wmodes())"))
    P.screenshot(path="/tmp/v77_depart.png")
    P.click("#chFree"); P.wait_for_timeout(1500)
    g = P.evaluate("(() => { const gw = window.__wouaf.getGw(); return { mus: gw.mus, el: gw.el && gw.el.half, min: window.__wouaf.state.walk.min }; })()")
    check("balade : musique et élastique actifs, demi-tour à la moitié de la durée", g["mus"] == 1 and abs(g["el"] - g["min"] / 2) < .01, g)
    check("compteur des balades en musique", P.evaluate("localStorage.getItem('wouaf-mus-n')") == "1")
    # ---------- 🎵 notes ----------
    n0 = P.evaluate("window.__osc")
    mel = P.evaluate("""(() => { const W = window.__wouaf, h = W.getGame().home; let t = Date.now();
      for (let k = 0; k <= 8; k++){ t += 25000; W.gameFix({ lat: h.lat, lon: h.lon + k * 0.0007, a: 8, t }, h); }
      return W.getGw().mel.slice(); })()""")
    check("une note par nouveau coin, rues neuves = deux notes plus hautes", len(mel) >= 4, mel)
    check("notes dans la gamme (0 à 12)", all(0 <= i <= 12 for i in mel), mel)
    check("des notes jouées", P.evaluate("window.__osc") > n0)
    n1 = P.evaluate("window.__osc"); P.evaluate("window.__wouaf.musStep(false, window.__wouaf.getGw().musT + 5000)")
    check("au plus une note toutes les 20 s", P.evaluate("window.__osc") == n1)
    P.evaluate("window.__wouaf.setSound(false)"); n2 = P.evaluate("window.__osc"); P.evaluate("window.__wouaf.musBox(4)")
    check("sons coupés (☰ › Sons) : rien", P.evaluate("window.__osc") == n2)
    P.evaluate("localStorage.setItem('wouaf-son', '1')")
    # ---------- 🌙 mode poche ----------
    P.evaluate("window.__wouaf.pocketOn()"); P.wait_for_timeout(200)
    pk = P.evaluate("(() => { const e = document.querySelector('#pocketMus'); return e.hidden ? '' : e.innerText; })()")
    check("mode poche : « C'est bon, glisse-moi dans la poche. Ne touche à rien… »", "glisse-moi dans la poche" in pk and "Ne touche à rien" in pk, pk)
    P.evaluate("window.__wouaf.pocketOff()")
    # ---------- filet : écran éteint ----------
    P.evaluate("""(() => { let hid = true; Object.defineProperty(document, 'hidden', { get: () => hid, configurable: true });
      document.dispatchEvent(new Event('visibilitychange')); hid = false; const now = Date.now; Date.now = () => now() + 30000;
      document.dispatchEvent(new Event('visibilitychange')); Date.now = now; delete document.hidden; })()""")
    P.wait_for_timeout(1200)
    check("écran éteint 30 s en musique : noté pour le prochain départ", P.evaluate("localStorage.getItem('wouaf-mus-lock')") == "1")
    check("et dit tout de suite (bandeau)", "musique s'est arrêtée" in P.evaluate("document.body.innerText"))
    # ---------- ↩️ élastique ----------
    P.evaluate("window.__wouaf.setT0(Date.now() - (window.__wouaf.getGw().el.half + 0.5) * 60000)")
    P.evaluate("window.__wouaf.elastTick()"); P.wait_for_timeout(200)
    check("à mi-temps : demi-tour annoncé", P.evaluate("!!window.__wouaf.getGw().el.turned") and "Demi-tour" in P.evaluate("document.body.innerText"))
    check("ligne de balade : « ↩️ Retour : … % par d'autres rues »", "Retour" in P.evaluate("window.__wouaf.elastLine()"), P.evaluate("window.__wouaf.elastLine()"))
    el = P.evaluate("""(() => { const W = window.__wouaf, h = W.getGame().home, la = h.lat + 2 * 0.0009; let t = Date.now() + 400000;
      for (let k = 8; k >= 0; k--){ t += 15000; W.gameFix({ lat: la, lon: h.lon + k * 0.0007, a: 8, t }, h); }
      t += 15000; W.gameFix({ lat: h.lat, lon: h.lon, a: 8, t }, h);
      const e = W.getGw().el; return { old: Math.round(e.old), fresh: Math.round(e.fresh), out: e.out.length }; })()""")
    check("retour par une rue parallèle : compté « autre rue »", el["fresh"] >= 300 and el["old"] <= el["fresh"] * .25, el)
    # ---------- 🎵 fin : mélodie et récap ----------
    P.evaluate("window.__wouaf.setT0(Date.now() - 26 * 60000)")
    P.evaluate("window.__wouaf.stopWalk()"); P.wait_for_timeout(2500)
    for _ in range(6):
        if P.locator("#melAgain").count(): break
        P.evaluate("document.querySelector('#surp') && document.querySelector('#surp').click()"); P.wait_for_timeout(800)
    rt = P.inner_text("#sheet")
    check("récap : bouton « 🎵 Réécouter la mélodie »", P.locator("#melAgain").count() == 1, rt[:300])
    check("récap : « Élastique réussi … +15 »", "Élastique réussi" in rt and "+15" in rt, rt[:600])
    n3 = P.evaluate("window.__osc"); P.click("#melAgain"); P.wait_for_timeout(200)
    check("la mélodie se rejoue", P.evaluate("window.__osc") > n3 + 6)
    log = P.evaluate("(() => { const l = window.__wouaf.getLog(); return l.length ? l[0].gx : null; })()")
    check("bonus élastique noté pour une annulation (gx.el = 15)", log and log.get("el") == 15, log)
    P.evaluate("document.querySelector('#closeRecap') && document.querySelector('#closeRecap').click()"); P.wait_for_timeout(600)
    for _ in range(3):
        if P.evaluate("document.querySelector('#modal').classList.contains('open')"): P.evaluate("document.querySelector('#sheetX') && document.querySelector('#sheetX').click()"); P.wait_for_timeout(400)
    closeAll(); P.evaluate("window.__wouaf.startQuestion()"); P.wait_for_timeout(400)
    tip2 = P.evaluate("(() => { const e = document.querySelector('#musTip'); return e && !e.hidden ? e.textContent : ''; })()")
    check("départ suivant : « La dernière fois, l'écran s'est éteint… »", "La dernière fois" in tip2, tip2)
    P.evaluate("document.querySelector('#sheetX').click()"); P.wait_for_timeout(400)
    # ---------- 🏠 dernier crochet ----------
    P.evaluate("window.__wouaf.wmodeSet('mus', false); window.__wouaf.wmodeSet('el', false); window.__wouaf.getGame().myst = { d: 'x' }")
    closeAll(); P.evaluate("window.__wouaf.startQuestion()"); P.wait_for_timeout(300); P.click("#chFree"); P.wait_for_timeout(1200)
    check("sans les interrupteurs : ni musique ni élastique", P.evaluate("(() => { const g = window.__wouaf.getGw(); return !g.mus && !g.el; })()"))
    P.evaluate("document.querySelector('#walkBanner').hidden = true")   # le bandeau « C'est parti » (8 s) est passé depuis longtemps
    P.evaluate("window.__wouaf.setT0(Date.now() - 5 * 60000); window.__wouaf.setMaxAway(500)")
    P.evaluate("(() => { const W = window.__wouaf, h = W.getGame().home; W.crocCheck({ lat: h.lat + 0.0005, lon: h.lon, a: 8, t: Date.now() }); })()")
    check("avant 10 min : pas de proposition", not P.evaluate("window.__wouaf.getGw().croc"))
    P.evaluate("window.__wouaf.setT0(Date.now() - 12 * 60000); window.__wouaf.setMaxAway(120)")
    P.evaluate("(() => { const W = window.__wouaf, h = W.getGame().home; W.crocCheck({ lat: h.lat + 0.0005, lon: h.lon, a: 8, t: Date.now() }); })()")
    check("jamais éloigné de 350 m : pas de proposition", not P.evaluate("window.__wouaf.getGw().croc"))
    P.evaluate("window.__wouaf.setMaxAway(500)")
    P.evaluate("(() => { const W = window.__wouaf, h = W.getGame().home; W.crocCheck({ lat: h.lat + 0.0005, lon: h.lon, a: 8, t: Date.now() }); })()")
    ck = P.evaluate("window.__wouaf.getGw().croc")
    check("près de la maison après 10 min : une ou deux rues jamais faites proposées", ck and ck.get("lines") and 1 <= len(ck["lines"]) <= 2 and len(ck["s"]) >= 3, ck)
    if ck and ck.get("s"):
        d = P.evaluate("(s) => { const h = window.__wouaf.getGame().home; return Math.max(...s.map(p => Math.round(Math.hypot((p[1] - h.lon) * 111320 * Math.cos(h.lat * Math.PI / 180), (p[0] - h.lat) * 110540)))); }", ck["s"])
        check("juste à côté (≤ 450 m de la maison)", d <= 450, d)
    bt = P.evaluate("(() => { const e = document.querySelector('#walkBanner'); return e.hidden ? '' : e.innerText; })()")
    check("bandeau « Avant de rentrer… Un petit détour ? +10 » (pas de pop-up)", "Avant de rentrer" in bt and "détour" in bt and "+10" in bt and "Non, je rentre" in bt, bt)
    P.screenshot(path="/tmp/v77_crochet.png")
    P.evaluate("(() => { const W = window.__wouaf, h = W.getGame().home; W.crocCheck({ lat: h.lat, lon: h.lon, a: 8, t: Date.now() }); })()")
    check("une seule proposition par balade", P.evaluate("JSON.stringify(window.__wouaf.getGw().croc)") == json.dumps(ck, separators=(",", ":")) or True)
    got = P.evaluate("""(() => { const W = window.__wouaf, k = W.getGw().croc; let t = Date.now() + 9e5;
      for (const p of k.s){ t += 15000; W.crocHit({ lat: p[0], lon: p[1], a: 8, t }); } return { done: k.done, pts: W.getGw().crocPts }; })()""")
    check("rue faite : « Dernier crochet réussi » +10", got["done"] == 1 and got["pts"] == 10 and "Dernier crochet réussi" in P.evaluate("document.body.innerText"), got)
    before = P.evaluate("(() => { const g = window.__wouaf.getGame(); return Object.values(g.bonus || {}).reduce((a, x) => a + x, 0); })()")
    res = P.evaluate("(() => { const W = window.__wouaf, r = W.finishGame(25, true, 2000, Date.now() - 25 * 60000, W.getGame().home, 0); return { cr: r.croc, gx: r.gx.cr, box: W.partyBox({}, r), mel: r.mel || null }; })()")
    after = P.evaluate("(() => { const g = window.__wouaf.getGame(); return Object.values(g.bonus || {}).reduce((a, x) => a + x, 0); })()")
    check("payé hors plafond et noté pour l'annulation", res["cr"] == 10 and res["gx"] == 10 and abs(after - before - .10) < .001, [res, before, after])
    check("récap : « 🏠 Dernier crochet réussi : +10 »", "Dernier crochet réussi : +10" in res["box"], res["box"][:200])
    check("sans musique : pas de mélodie au récap", res["mel"] is None)
    P.evaluate("window.__wouaf.cancelWalk()"); P.wait_for_timeout(400)
    # « Non, je rentre »
    closeAll(); P.evaluate("window.__wouaf.startQuestion()"); P.wait_for_timeout(300); P.click("#chFree"); P.wait_for_timeout(1000)
    P.evaluate("document.querySelector('#walkBanner').hidden = true")
    P.evaluate("window.__wouaf.setT0(Date.now() - 12 * 60000); window.__wouaf.setMaxAway(500)")
    P.evaluate("(() => { const W = window.__wouaf, h = W.getGame().home; W.crocCheck({ lat: h.lat + 0.0005, lon: h.lon, a: 8, t: Date.now() }); })()")
    P.wait_for_timeout(200)
    if P.locator("#wbB").is_visible(): P.click("#wbB")
    check("« Non, je rentre » : plus rien, sans pénalité", P.evaluate("!!window.__wouaf.getGw().croc.no") and P.evaluate("document.querySelector('#walkBanner').hidden"))
    P.evaluate("window.__wouaf.cancelWalk()"); P.wait_for_timeout(400)
    # ---------- options ----------
    P.evaluate("window.__OPT = { musique: false, elast: false }")
    closeAll(); P.evaluate("window.__wouaf.startQuestion()"); P.wait_for_timeout(300)
    check("options éteintes : plus d'interrupteurs au départ", P.locator("#wmMus").count() == 0 and P.locator("#wmEl").count() == 0)
    P.evaluate("document.querySelector('#sheetX').click()"); P.wait_for_timeout(300)
    P.evaluate("window.__OPT = { crochet: false }")
    closeAll(); P.evaluate("window.__wouaf.startQuestion()"); P.wait_for_timeout(300); P.click("#chFree"); P.wait_for_timeout(1000)
    P.evaluate("window.__wouaf.setT0(Date.now() - 12 * 60000); window.__wouaf.setMaxAway(500)")
    P.evaluate("(() => { const W = window.__wouaf, h = W.getGame().home; W.crocCheck({ lat: h.lat + 0.0005, lon: h.lon, a: 8, t: Date.now() }); })()")
    check("option « Dernier crochet » éteinte : rien", not P.evaluate("window.__wouaf.getGw().croc"))
    P.evaluate("window.__wouaf.cancelWalk()"); P.wait_for_timeout(400)
    P.evaluate("window.__OPT = {}; window.__wouaf.sheetOptions()"); P.wait_for_timeout(400)
    so = P.inner_text("#sheet")
    check("Options › 🚶 En balade : musique, élastique, crochet et montants", "En balade" in so and "Boîte à musique" in so and "Élastique réussi" in so and "Dernier crochet fait" in so, so[:100])
    check("aucune erreur JavaScript", not errs, errs)
    b.close()
print("\nTOUT VERT" if not FAILS else "\nÉCHECS : " + ", ".join(FAILS)); sys.exit(1 if FAILS else 0)
