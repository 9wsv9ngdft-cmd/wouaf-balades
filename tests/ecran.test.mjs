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
