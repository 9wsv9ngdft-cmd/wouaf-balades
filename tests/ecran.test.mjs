import test from "node:test";
import assert from "node:assert/strict";
import { loadWorker, makeEnv, client } from "./load-worker.mjs";

// 📟 écran ESP32 : texte court, 3 écrans, prénoms affichés sans accents, ni position ni argent
test("/ecran : 3 écrans en texte simple", async () => {
  const worker = await loadWorker(), env = makeEnv(), api = client(worker, env);
  const now = Date.now(), e = Math.round(now / 1000) - 125 * 60;
  await env.WOUAF.put("last", JSON.stringify({ walker: "Léa", t: e, min: 35 }));
  await env.WOUAF.put("names", JSON.stringify({ "léa": { k: "Léa", n: "Léonie" } }));
  await env.WOUAF.put("d:léa", JSON.stringify({ walker: "Léa", walks: [{ s: e - 2100, e, min: 35, m: 2400, nc: 3, ob: 2 }] }));
  const r = await worker.fetch(new Request("https://x/ecran"), env, {});
  const t = await r.text();
  assert.match(r.headers.get("Content-Type"), /text\/plain/);
  assert.equal(t.split("\n").filter(l => l.startsWith("#")).length, 3);
  assert.match(t, /Sortie par Leonie/);
  assert.match(t, /il y a 2 h 05/);
  assert.match(t, /1\. Leonie/);
  assert.ok(t.split("\n").every(l => l.length <= 21 && /^[\x20-\x7e]*$/.test(l)));
  assert.ok(await env.WOUAF.get("ecran"));   // classement gardé 15 min
});

// 📟 grand écran 7 pouces : /ecran.json (semaine, série, minutes par jour, douches) — chiffres seulement
test("/ecran.json : chiffres pour le grand écran", async () => {
  const worker = await loadWorker(), env = makeEnv();
  const now = Date.now(), e = Math.round(now / 1000) - 30 * 60, y = e - 86400;
  await env.WOUAF.put("last", JSON.stringify({ walker: "Léa", t: e, min: 35 }));
  await env.WOUAF.put("names", JSON.stringify({ "léa": { k: "Léa", n: "Léonie" } }));
  await env.WOUAF.put("d:léa", JSON.stringify({ walker: "Léa", walks: [{ s: e - 2100, e, min: 35, m: 2400, nc: 3, ob: 2 }, { s: y - 1800, e: y, min: 30, m: 2000 }, { s: y - 600, e: y - 100, min: 25, m: 900, v: 1 }] }));
  await env.WOUAF.put("dch:cfg", JSON.stringify({ members: [{ id: "tom", name: "Tom" }] }));
  await env.WOUAF.put("dch:act", JSON.stringify({ tom: { start: now - 4 * 60000 } }));
  await env.WOUAF.put("dch:sess", JSON.stringify([{ id: "a", who: "tom", name: "Tom", start: now - 3600000, end: now - 3000000, bathMs: 600000, liters: 55 }]));
  const r = await worker.fetch(new Request("https://x/ecran.json"), env, {});
  const j = await r.json();
  assert.equal(j.roxy.who, "Léonie");
  assert.equal(j.roxy.mood, 90);
  assert.equal(j.roxy.dehors, undefined);    // personne ne se promène
  assert.equal(j.rank[0].w, "Léonie");
  assert.equal(j.week.days.length, 7);
  assert.equal(j.week.days[6], 35);
  assert.equal(j.week.days[5], 30);          // la balade annulée ne compte pas
  assert.ok(j.week.streak >= 2);
  assert.deepEqual(j.dch.busy, ["Tom"]);
  assert.equal(j.dch.since, 4);
  assert.equal(j.dch.last.who, "Tom");
  assert.equal(j.dch.last.min, 10);
  assert.ok(!JSON.stringify(j).match(/lat|lon|line|cs/));
});

// 🏠 la maison dessinée : Roxy « dehors » pendant une balade, sans dire qui ; une balade oubliée (plus de 3 h) ne compte pas
test("/ecran.json : Roxy dehors pendant une balade", async () => {
  const worker = await loadWorker(), env = makeEnv(), s = Math.round(Date.now() / 1000);
  const lire = async () => (await worker.fetch(new Request("https://x/ecran.json"), env, {})).json();
  await env.WOUAF.put("live", JSON.stringify({ zoe: { w: "Zoé", s: s - 600, f: 0 } }));
  const j = await lire();
  assert.equal(j.roxy.dehors, true);
  assert.ok(!JSON.stringify(j).includes("Zoé"));
  await env.WOUAF.put("live", JSON.stringify({ zoe: { w: "Zoé", s: s - 4 * 3600, f: 0 } }));
  assert.equal((await lire()).roxy.dehors, undefined);
});

// 🔑 22/12 : clé de la maison. Sans le secret HOUSE_KEY, rien n'est exigé ; avec : 401 sans la clé, ouvert avec « ?k= » ou l'en-tête X-Cle. Le badge des douches reste libre.
test("clé de la maison : écrans, météo et douches protégés seulement quand HOUSE_KEY existe", async () => {
  const worker = await loadWorker(), env = makeEnv();
  const get = (u, h) => worker.fetch(new Request("https://x" + u, { headers: h || {} }), env, {});
  for (const u of ["/ecran", "/ecran.json", "/meteo.json", "/douches"]) assert.equal((await get(u)).status, 200, u + " sans secret");
  env.HOUSE_KEY = "bonne-cle-123";
  for (const u of ["/ecran", "/ecran.json", "/meteo.json", "/douches"]){
    assert.equal((await get(u)).status, 401, u + " sans clé");
    assert.equal((await get(u + "?k=mauvaise-cle-1")).status, 401, u + " mauvaise clé");
    assert.equal((await get(u + "?k=bonne-cle-123")).status, 200, u + " ?k=");
    assert.equal((await get(u, { "X-Cle": "bonne-cle-123" })).status, 200, u + " en-tête");
  }
  const post = (u, body) => worker.fetch(new Request("https://x" + u, { method: "POST", body: JSON.stringify(body) }), env, {});
  assert.equal((await post("/douches", { op: { op: "delMany", ids: ["x"] } })).status, 401);
  assert.equal((await post("/douches", { k: "mauvaise-cle-1", op: { op: "delMany", ids: ["x"] } })).status, 401);
  const ok = await post("/douches", { k: "bonne-cle-123", op: { op: "setCfg", cfg: { members: [{ id: "lea", name: "Léa" }] } } });   // comme l'appli Douches : clé dans le corps
  assert.equal(ok.status, 200); assert.equal((await ok.json()).cfg.members[0].name, "Léa");
  assert.equal((await post("/meteo", { pts: [[Math.round(Date.now() / 1000), 5.2, 80]] })).status, 401);
  assert.equal((await post("/meteo?k=bonne-cle-123", { pts: [[Math.round(Date.now() / 1000), 5.2, 80]] })).status, 200);
  const b = await get("/douches/badge?qui=L%C3%A9a");
  assert.equal(b.status, 200); assert.doesNotMatch(await b.text(), /cle|401/);
});

// 🌡️ plus de coordonnées de secours dans le code : sans maison placée, pas de prévisions
test("/meteo.json sans maison placée : pas de prévisions, pas d'appel à Open-Meteo", async () => {
  const worker = await loadWorker(), env = makeEnv(); let called = 0;
  const f = globalThis.fetch; globalThis.fetch = async () => { called++; return new Response("{}"); };
  try{
    const j = await (await worker.fetch(new Request("https://x/meteo.json"), env, {})).json();
    assert.equal(j.ext, null); assert.equal(called, 0);
  } finally { globalThis.fetch = f; }
});
