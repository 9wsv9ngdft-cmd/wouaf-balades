import test from "node:test";
import assert from "node:assert/strict";
import { loadWorker, makeEnv, client } from "./load-worker.mjs";

// 🌡️ grand écran : relevés du thermomètre de dehors gardés sur le serveur (une écriture par heure au plus)
test("/meteo : relevés gardés, trop tôt = 429, valeurs folles ignorées", async () => {
  const worker = await loadWorker(), env = makeEnv(), api = client(worker, env);
  globalThis.fetch = async () => { throw new Error("pas d'Internet"); };
  const s = Math.floor(Date.now() / 1000);
  const pts = [0, 1, 2, 3, 4, 5].map(i => [s - (5 - i) * 600, 8 + i / 10, 66]);
  pts.push([s - 60, 99, 50], [s - 9 * 3600, 5, 50], [s - 5 * 600 + 30, 7, 60]);   // trop chaud, trop vieux, même case
  let r = await api.post("/meteo", { pts });
  assert.equal(r.status, 200); assert.equal(r.j.n, 6);
  r = await api.post("/meteo", { pts: [[s, 9, 60]] });
  assert.equal(r.status, 429);
  const met = await env.WOUAF.get("met", "json");
  assert.equal(met.p.length, 6); assert.equal(met.d.length >= 1, true);
  r = await api.get("/meteo.json?r=jour");
  assert.equal(r.j.now.t, 8.5); assert.equal(r.j.now.h, 66);
  assert.equal(r.j.serie.n, 144); assert.equal(r.j.serie.v.length, 144);
  assert.equal(r.j.serie.v.filter(x => x != null).length, 6);
  assert.equal(r.j.ext, null);
  for (const k of ["semaine", "mois", "annee"]){
    r = await api.get("/meteo.json?r=" + k);
    assert.equal(r.j.serie.r, k);
    assert.ok(r.j.serie.v.some(x => x != null));
  }
  assert.equal((await api.get("/meteo.json?r=annee")).j.serie.n, 365);
});

test("/meteo.json : vent et prévisions d'Open-Meteo", async () => {
  const worker = await loadWorker(), env = makeEnv(), api = client(worker, env);
  let asked = "";
  globalThis.fetch = async u => { asked = String(u); return new Response(JSON.stringify({
    current: { temperature_2m: 7.9, precipitation: 0, weather_code: 3, wind_speed_10m: 18.4, wind_direction_10m: 250, wind_gusts_10m: 41.2 },
    hourly: { precipitation: [0, 0.2, 1.1, 0, 0, 0], precipitation_probability: [10, 40, 70, 30, 10, 5] },
    daily: { time: ["2026-12-19", "2026-12-20", "2026-12-21", "2026-12-22"], weather_code: [3, 61, 2, 0], temperature_2m_max: [9, 8.6, 7, 6], temperature_2m_min: [4, 3.4, 2, 1],
      precipitation_sum: [0, 4.26, 0, 0], wind_speed_10m_max: [20, 35, 15, 10] } })); };
  await env.WOUAF.put("home", JSON.stringify({ lat: 48.824, lon: 2.274 }));
  const r = await api.get("/meteo.json");
  assert.match(asked, /latitude=48\.824/);
  assert.equal(r.j.ext.v, 18); assert.equal(r.j.ext.raf, 41); assert.equal(r.j.ext.dir, 250);
  assert.deepEqual(r.j.ext.pp, [10, 40, 70, 30, 10, 5]);
  assert.equal(r.j.ext.j.length, 3); assert.equal(r.j.ext.j[0].j, "dim."); assert.equal(r.j.ext.j[0].pl, 4.3);
});
