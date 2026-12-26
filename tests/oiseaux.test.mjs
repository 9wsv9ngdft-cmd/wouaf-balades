// Web app Oiseaux (mac/oiseaux) servie par le vrai mac/hub.py, avec un faux BirdNET-Go et une fausse caméra.
// node --test tests/oiseaux.test.mjs        (captures d'écran : CAPTURES=/un/dossier)
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { spawn, execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { createRequire } from "node:module";
const { chromium, devices } = createRequire(import.meta.url)("playwright");

const RACINE = new URL("..", import.meta.url).pathname, HUB = "http://127.0.0.1:18095", dossier = mkdtempSync(tmpdir() + "/hub-");
const jour = (n) => new Intl.DateTimeFormat("sv-SE").format(new Date(Date.now() - n * 864e5));
const ESPECES = [["Tourterelle turque", "Streptopelia decaocto"], ["Rougegorge familier", "Erithacus rubecula"], ["Pie bavarde", "Pica pica"], ["Mésange bleue", "Cyanistes caeruleus"]];
const PASSAGES = [[0, 0, "15:51", 0.94], [2, 0, "14:54", 0.98], [1, 0, "13:47", 0.91], [3, 1, "08:52", 0.77]];
let birdnetOk = true, spectateurs = 0, auditeurs = 0, hub, faux, nav, extrait, image;

function heures(o) { return Array.from({ length: 24 }, (_, h) => o[h] || 0); }
function birdnet(req, res) {
  const u = new URL(req.url, "http://x"), json = (o) => res.setHeader("Content-Type", "application/json").end(JSON.stringify(o));
  if (!birdnetOk) return res.writeHead(500).end();
  const p = u.pathname.replace("/api/v2/", "");
  if (p === "detections/recent") return json(PASSAGES.map(([e, j, time, confidence], i) => ({ id: 9 - i, date: jour(j), time: time + ":07", commonName: ESPECES[e][0], scientificName: ESPECES[e][1], confidence })));
  if (p === "analytics/species/daily") return json(u.searchParams.get("date") !== jour(0) ? null : [
    { common_name: "Pie bavarde", scientific_name: "Pica pica", count: 5, hourly_counts: heures({ 9: 1, 14: 4 }), first_heard: "09:12:00", latest_heard: "14:54:07", is_new_species: true },
    { common_name: "Tourterelle turque", scientific_name: "Streptopelia decaocto", count: 1, hourly_counts: heures({ 15: 1 }), first_heard: "15:51:07", latest_heard: "15:51:07" }]);
  if (p === "analytics/time/daily") return json({ data: [{ date: jour(2), count: 3 }, { date: jour(0), count: 6 }].filter((d) => d.date <= u.searchParams.get("end_date")), total: 9 });
  if (p === "media/species-image") return res.setHeader("Content-Type", "image/jpeg").end(image);
  if (p === "media/species-image/info") return json({ authorName: "Une photographe", licenseName: "CC BY-SA 4.0" });
  if (p.startsWith("audio/")) return p === "audio/9" ? res.end(extrait) : res.writeHead(404).end();
  res.writeHead(404).end();
}
function camera(req, res) {
  if (req.url === "/photo.jpg") return res.setHeader("Content-Type", "image/jpeg").end(image);
  if (req.url === "/image") {
    spectateurs++;
    res.writeHead(200, { "Content-Type": "multipart/x-mixed-replace; boundary=img" });
    const t = setInterval(() => { res.write(`--img\r\nContent-Type: image/jpeg\r\nContent-Length: ${image.length}\r\n\r\n`); res.write(image); res.write("\r\n"); }, 100);
    return res.on("close", () => { clearInterval(t); spectateurs--; });
  }
  auditeurs++;
  res.writeHead(200, { "Content-Type": "audio/wav" });
  const tete = Buffer.alloc(44, 0); tete.write("RIFF"); tete.writeUInt32LE(32000, 24); res.write(tete);
  const t = setInterval(() => res.write(Buffer.alloc(3201, 7)), 50); // nombre impair d'octets : un échantillon coupé en deux
  res.on("close", () => { clearInterval(t); auditeurs--; });
}
async function attendre(quoi, vrai) {
  for (let i = 0; i < 100; i++) { if (await vrai()) return; await new Promise((r) => setTimeout(r, 100)); }
  assert.fail("jamais arrivé : " + quoi);
}

before(async () => {
  const ff = (...a) => execFileSync("ffmpeg", ["-v", "error", "-f", "lavfi", "-i", ...a, "pipe:1"], { maxBuffer: 1e8 });
  extrait = ff("sine=frequency=3000:duration=3", "-f", "wav");
  image = ff("testsrc=size=800x600", "-frames:v", "1", "-f", "mjpeg");
  faux = [[18080, birdnet], [18081, camera]].map(([port, f]) => http.createServer(f).listen(port, "127.0.0.1"));
  hub = spawn("python3", ["-B", RACINE + "mac/hub.py"], { env: { ...process.env, HUB_PORT: "18095", HUB_FILE: dossier + "/agenda.json", HUB_BIRDNET: "http://127.0.0.1:18080/api/v2",
    HUB_CAMERA: "http://127.0.0.1:18081/photo.jpg", HUB_CAMERA_IMAGE: "http://127.0.0.1:18081/image", HUB_CAMERA_SON: "http://127.0.0.1:18081/son", no_proxy: "127.0.0.1" }, stdio: "ignore" });
  await attendre("hub", () => fetch(HUB + "/agenda.json").then((r) => r.ok, () => false));
  nav = await chromium.launch({ args: ["--autoplay-policy=user-gesture-required"] });
});
after(async () => { await nav?.close(); hub?.kill(); faux?.forEach((s) => { s.closeAllConnections(); s.close(); }); rmSync(dossier, { recursive: true }); });

test("hub : page, fichiers, adresses refusées", async () => {
  const r = await fetch(HUB + "/");
  assert.equal(r.url, HUB + "/oiseaux/");
  assert.match(await r.text(), /<title>Oiseaux/);
  assert.equal((await fetch(HUB + "/oiseaux/icone.png")).headers.get("content-type"), "image/png");
  assert.equal((await fetch(HUB + "/oiseaux/manifest.json")).status, 200);
  assert.equal((await fetch(HUB + "/oiseaux/..%2fhub.py")).status, 404);
  for (const j of ["hier", "2026-13-45", "0001-01-01"]) assert.ok((await fetch(HUB + "/oiseaux/donnees.json?jour=" + j)).status >= 400, j);
  assert.equal((await fetch(HUB + "/camera.jpg")).status, 200); // l'écran 7 pouces s'en sert toujours
});

test("extrait : longueurs justes, et par morceaux comme le demande Safari", async () => {
  const tout = Buffer.from(await (await fetch(HUB + "/oiseau.wav?id=9")).arrayBuffer());
  assert.equal(tout.readUInt32LE(4), tout.length - 8);
  assert.equal(tout.readUInt32LE(tout.indexOf("data") + 4), tout.length - tout.indexOf("data") - 8);
  const part = async (range) => { const r = await fetch(HUB + "/oiseau.wav?id=9", { headers: { Range: range } }); return [r.status, r.headers.get("content-range"), Buffer.from(await r.arrayBuffer())]; };
  assert.deepEqual(await part("bytes=0-1"), [206, `bytes 0-1/${tout.length}`, tout.subarray(0, 2)]);
  assert.deepEqual(await part("bytes=1000-"), [206, `bytes 1000-${tout.length - 1}/${tout.length}`, tout.subarray(1000)]);
  assert.deepEqual((await part("bytes=-10"))[2], tout.subarray(-10));
  assert.equal((await part("bytes=99999999-"))[0], 416);
  assert.equal((await fetch(HUB + "/oiseau.wav?id=5")).status, 502);
});

for (const [nom, reglages] of [["iphone", { ...devices["iPhone 15"], defaultBrowserType: undefined }], ["ordinateur", { viewport: { width: 1280, height: 820 }, colorScheme: "dark" }]]) {
  test("page : " + nom, async () => {
    birdnetOk = true;
    const ctx = await nav.newContext({ ...reglages, locale: "fr-FR" }), p = await ctx.newPage(), erreurs = [];
    p.on("pageerror", (e) => erreurs.push(e.message));
    const cliche = (n) => process.env.CAPTURES && p.screenshot({ path: `${process.env.CAPTURES}/${nom}-${n}.png` });
    await p.goto(HUB + "/oiseaux/");
    // oiseaux
    await p.waitForSelector("#passages li");
    assert.equal(await p.innerText("#uneNom"), "Tourterelle turque");
    assert.equal(await p.innerText("#uneQuand"), "aujourd'hui à 15:51\nsûr à 94\u00a0%");
    await attendre("auteur de la photo", async () => (await p.innerText("#credit")) === "Photo : Une photographe, CC BY-SA 4.0");
    await p.waitForTimeout(300); await cliche("oiseaux");
    await p.click("#uneSon");
    assert.equal(await p.innerText("#uneSon"), "Arrêter");
    await attendre("le chant passe", () => p.evaluate(() => extrait.currentTime > 0.2 && Math.abs(extrait.duration - 3) < 0.1));
    await attendre("le bouton revient à la fin", async () => (await p.innerText("#uneSon")) === "Réécouter");
    await p.click("[data-son='7']"); // extrait effacé
    await attendre("extrait absent", async () => (await p.innerText("#alerte")).includes("plus disponible"));
    await p.click("#passages li:nth-child(2) .ligne");
    assert.equal(await p.innerText("#uneNom"), "Pie bavarde");
    // direct : l'image ne tourne que sur sa page, le son continue ailleurs
    assert.equal(spectateurs, 0);
    await p.click("[data-page=direct]");
    await attendre("image", () => p.evaluate(() => image.naturalWidth === 800));
    await p.click("#son");
    await attendre("son", async () => (await p.innerText("#sonTexte")).startsWith("Son en direct"));
    assert.equal(auditeurs, 1);
    await cliche("direct");
    await p.click("[data-page=bilan]");
    await attendre("image coupée", () => spectateurs === 0);
    assert.equal(auditeurs, 1);
    // tableau de bord
    assert.deepEqual(await p.locator(".chiffres b").allInnerTexts(), ["6", "2", "14 h"]);
    await p.click("#heures button:nth-child(15)");
    assert.equal(await p.innerText("#heureTexte"), "14 h à 15 h : 4 passages");
    assert.equal(await p.innerText("#semaineTexte"), "9 passages");
    assert.match(await p.innerText("#especes li:first-child"), /Pie bavarde\s*Nouveau\s*de 09:12 à 14:54\s*5/);
    assert.ok(await p.isDisabled("#apres"));
    await p.waitForTimeout(200); await cliche("bilan");
    await p.click("#avant");
    await attendre("hier", async () => (await p.innerText("#jour")) === "Hier");
    assert.ok(await p.isVisible("#sansEspece"));
    await p.click("#apres");
    await attendre("aujourd'hui", async () => (await p.innerText("#jour")) === "Aujourd'hui");
    assert.equal(await p.evaluate(() => document.documentElement.scrollWidth - innerWidth), 0);
    // couper le son, puis BirdNET-Go en panne
    await p.click("[data-page=direct]"); await p.click("#son");
    await attendre("son coupé", () => auditeurs === 0);
    birdnetOk = false;
    await p.evaluate(() => charger());
    await attendre("alerte", async () => (await p.innerText("#alerte")).includes("BirdNET-Go"));
    await ctx.close();
    await attendre("caméra libérée", () => spectateurs === 0);
    assert.deepEqual(erreurs, []);
  });
}
