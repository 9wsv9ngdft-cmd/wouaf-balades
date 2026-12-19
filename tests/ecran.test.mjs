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
