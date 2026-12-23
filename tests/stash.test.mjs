import test from "node:test";
import assert from "node:assert/strict";
import { loadWorker, makeEnv, client } from "./load-worker.mjs";

// 📍 cachettes du superviseur (23/12) : posées à l'avance, tirées au hasard chaque lundi ; la liste ne sort jamais du serveur
const setup = async () => { const worker = await loadWorker(), env = makeEnv(); const api = client(worker, env); const { j } = await api.post("/claim", { walker: "Éric" }); return { worker, env, api, tok: j.token }; };
const realNow = Date.now;
const setNow = iso => { const t = Date.parse(iso); Date.now = () => t; };
test.afterEach(() => { Date.now = realNow; });
// mercredi 23/12/2026 midi (Paris), puis lundi 28/12, lundi 4/1
const WED = "2026-12-23T11:00:00Z", MON = "2026-12-28T05:00:00Z", MON2 = "2027-01-04T05:00:00Z";
const add = (api, tok, k, i) => api.post("/stash", { token: tok, op: "add", k, lat: 48.85 + i / 1000, lon: 2.35 + i / 1000 });

test("cachettes : seulement le superviseur, jamais dans /pause", async () => {
  const { api, tok } = await setup(); setNow(WED);
  assert.equal((await api.post("/stash", { op: "add", k: "g", lat: 48.85, lon: 2.35 })).status, 403);
  assert.equal((await api.post("/stash", { token: tok, op: "add", k: "g", lat: 91, lon: 2.35 })).status, 400);
  for (let i = 0; i < 3; i++) await add(api, tok, "g", i);
  await add(api, tok, "s", 9);
  const l = await api.post("/stash", { token: tok });
  assert.equal(l.j.list.length, 4); assert.equal(l.j.list.filter(x => x.k === "s").length, 1);
  const p = await api.get("/pause");
  assert.doesNotMatch(JSON.stringify(p.j), /stash|48\.853|48\.859/);   // aucune cachette dans la réponse publique
  assert.equal(p.j.hpos, null); assert.equal(p.j.silver, null);        // 1res cachettes : rien avant lundi
  const id = l.j.list[0].id;
  assert.equal((await api.post("/stash", { token: tok, op: "del", id })).j.list.length, 3);
});

test("cachettes : lundi, une dorée pour le trésor et une argentée ; pas deux fois la même avant que toutes soient sorties", async () => {
  const { api, env, tok } = await setup(); setNow(WED);
  for (let i = 0; i < 3; i++) await add(api, tok, "g", i);
  for (let i = 5; i < 7; i++) await add(api, tok, "s", i);
  const golds = (await api.post("/stash", { token: tok })).j.list.filter(x => x.k === "g");
  const seen = [];
  for (let w = 0; w < 3; w++){
    setNow(new Date(Date.parse(MON) + w * 7 * 86400000).toISOString());
    const p = (await api.get("/pause")).j;
    assert.ok(p.hpos && p.hpos.stash, "trésor tiré semaine " + w);
    const g = golds.find(x => x.id === p.hpos.stash); assert.ok(g);
    assert.equal(p.hpos.lat, g.lat); assert.equal(p.hpos.lon, g.lon);
    seen.push(p.hpos.stash);
    assert.equal((await api.get("/pause")).j.hpos.stash, p.hpos.stash);   // même semaine : pas de nouveau tirage
  }
  assert.equal(new Set(seen).size, 3);
  // argenté tiré le 1er lundi, pas remplacé tant qu'il n'est pas trouvé
  const day = n => new Date(Date.parse(MON) + n * 86400000).toISOString();
  setNow(day(21));
  const sv = (await api.get("/pause")).j.silver; assert.ok(sv && sv.stash);
  setNow(day(23));
  await api.post("/silver-found", { id: sv.id, walker: "Léa" });
  assert.equal((await api.get("/pause")).j.silver.by, "Léa");             // trouvé mercredi : rien de nouveau avant lundi
  setNow(day(28));
  const sv2 = (await api.get("/pause")).j.silver;
  assert.notEqual(sv2.id, sv.id); assert.equal(sv2.by, null); assert.ok(sv2.stash);
  // la liste stockée garde le compte des tirages (5 lundis)
  const st = JSON.parse(await env.WOUAF.get("stash"));
  assert.equal(st.list.filter(x => x.k === "g").reduce((a, x) => a + x.r, 0), 5);
});

test("cachettes : un trésor posé à la main pour la semaine est gardé ; une position automatique est remplacée ; trouvé = jamais déplacé", async () => {
  const { api, tok } = await setup(); setNow(WED);
  for (let i = 0; i < 2; i++) await add(api, tok, "g", i);
  setNow(MON);
  const wk = "2026-12-28";
  await api.post("/hunt-move", { token: tok, wk, lat: 48.9, lon: 2.4 });   // à la main avant le tirage
  assert.equal((await api.get("/pause")).j.hpos.lat, 48.9);
  setNow(MON2);
  await api.post("/hunt-move", { token: tok, wk: "2027-1-4", lat: 48.9, lon: 2.4, auto: 1 });   // automatique publié par le téléphone d'Éric
  assert.ok((await api.get("/pause")).j.hpos.stash);
  // « tirer maintenant » : refusé si le trésor de la semaine est déjà trouvé
  await api.post("/treasure", { week: "2027-1-4", walker: "Léa" });
  assert.equal((await api.post("/stash", { token: tok, op: "draw", k: "g" })).j.error, "found");
});

test("cachettes : tirer maintenant, 60 au plus, la remise à zéro garde les cachettes", async () => {
  const { api, env, tok } = await setup(); setNow(WED);
  assert.equal((await api.post("/stash", { token: tok, op: "draw", k: "s" })).j.error, "empty");
  await add(api, tok, "g", 1); await add(api, tok, "s", 2);
  const g = await api.post("/stash", { token: tok, op: "draw", k: "g" });
  assert.equal(g.j.hpos.wk, "2026-12-21"); assert.ok(g.j.hpos.stash);
  const s = await api.post("/stash", { token: tok, op: "draw", k: "s" });
  assert.ok(s.j.silver.id); assert.equal((await api.get("/pause")).j.silver.id, s.j.silver.id);
  for (let i = 0; i < 60; i++) await add(api, tok, "g", 10 + i);
  assert.equal((await add(api, tok, "g", 99)).j.error, "plein");
  await api.post("/reset", { token: tok });
  const p = (await api.get("/pause")).j;
  assert.ok(p.hpos && p.hpos.stash); assert.ok(p.silver && p.silver.stash);   // tout de suite un nouveau tirage
  assert.equal(JSON.parse(await env.WOUAF.get("stash")).list.length, 60);
});
