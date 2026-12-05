// Suivi Douches (appli à part) hébergé dans le Worker : routes /douches, clés « dch: ».
import test from "node:test";
import assert from "node:assert/strict";
import { loadWorker, makeEnv } from "./load-worker.mjs";

test("douches : badge entrée / sortie, état partagé, rien hors « dch: »", async () => {
  const w = await loadWorker(), env = makeEnv();
  const badge = async q => (await w.fetch(new Request("https://w.test/douches/badge?qui=" + encodeURIComponent(q)), env, {})).text();
  const state = async () => (await w.fetch(new Request("https://w.test/douches"), env, {})).json();
  assert.match(await badge("Éric"), /C'est parti, Éric/);
  assert.match(await badge("Éric"), /Déjà noté/);
  let st = await state();
  assert.equal(st.cfg.members[0].name, "Éric");
  assert.ok(st.act.eric);
  st.act.eric.start -= 14 * 60000;
  await w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op: { op: "setAct", mid: "eric", a: st.act.eric } }) }), env, {});
  assert.match(await badge("eric"), /Fini, Éric ! 14 min .* 110 L/);
  st = await state();
  assert.equal(st.sess.length, 1); assert.deepEqual(st.act, {});
  const del = await (await w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op: { op: "delMany", ids: [st.sess[0].id] } }) }), env, {})).json();
  assert.equal(del.sess.length, 0);
  const keys = (await env.WOUAF.list({ prefix: "" })).keys.map(k => k.name);
  assert.ok(keys.every(k => k.startsWith("dch:")), keys.join(","));
});

test("douches : Siri eau=on / eau=off entre deux badges de porte", async () => {
  const w = await loadWorker(), env = makeEnv();
  const b = async q => (await w.fetch(new Request("https://w.test/douches/badge?qui=Léa" + q), env, {})).text();
  assert.match(await b("&eau=off"), /Rien à arrêter/);
  assert.match(await b(""), /C'est parti/);
  assert.match(await b("&eau=on"), /Bonne douche/);
  assert.match(await b("&eau=on"), /tourne déjà/);
  const st = await (await w.fetch(new Request("https://w.test/douches"), env, {})).json();
  st.act.lea.waterStart -= 8 * 60000; st.act.lea.start -= 20 * 60000;
  await w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op: { op: "setAct", mid: "lea", a: st.act.lea } }) }), env, {});
  assert.match(await b("&eau=off"), /8 min sous l'eau, environ 80 L/);
  assert.match(await b(""), /Fini, Léa ! 20 min .* 80 L/);
});

test("douches : même raccourci pour tous, reconnu par le nom de l'iPhone", async () => {
  const w = await loadWorker(), env = makeEnv();
  const b = async d => (await w.fetch(new Request("https://w.test/douches/badge?dev=" + encodeURIComponent(d)), env, {})).text();
  const st = async () => (await w.fetch(new Request("https://w.test/douches"), env, {})).json();
  // Léa a déjà tapé son prénom dans l'appli
  await w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op: { op: "setCfg", cfg: { flow: 10, deduct: 3, cost: 0.01, members: [{ id: "lea", name: "Léa", color: "#000" }] } } }) }), env, {});
  assert.match(await b("iPhone de Léa"), /C'est parti, Léa/);
  assert.match(await b("Tom's iPhone"), /Nouvel iPhone/);
  assert.match(await b("iPhone 15 Pro"), /Nouvel iPhone/);
  let s = await st();
  assert.equal(s.cfg.members.length, 3);
  assert.equal(s.cfg.members[0].dev, "iPhone de Léa");
  // renommé dans l'appli : le nom de l'iPhone le retrouve quand même
  s.cfg.members[2].name = "Papa";
  await w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op: { op: "setCfg", cfg: s.cfg } }) }), env, {});
  assert.match(await b("iPhone 15 Pro"), /Déjà noté, Papa/);
});

test("douches : couper et remettre l'eau pendant la douche (Siri)", async () => {
  const w = await loadWorker(), env = makeEnv();
  const b = async q => (await w.fetch(new Request("https://w.test/douches/badge?qui=Tom" + q), env, {})).text();
  await b(""); await b("&eau=on");
  const shift = async (k, ms) => { const s = await (await w.fetch(new Request("https://w.test/douches"), env, {})).json(); s.act.tom[k] -= ms; s.act.tom.start -= ms;
    await w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op: { op: "setAct", mid: "tom", a: s.act.tom } }) }), env, {}); };
  await shift("waterStart", 3 * 60000);
  assert.match(await b("&eau=off"), /Eau coupée : 3 min/);           // savon
  assert.match(await b("&eau=on"), /Eau remise, Tom ! .* 30 L/);
  await shift("waterStart", 2 * 60000);
  assert.match(await b("&eau=off"), /Eau coupée : 5 min/);           // fin de la douche
  const fin = await b("");
  assert.match(fin, /environ 50 L/); assert.match(fin, /coupé l'eau une fois/);
});

test("douches : iPhone au nom inconnu, relié ensuite à son prénom", async () => {
  const w = await loadWorker(), env = makeEnv();
  const post = op => w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op }) }), env, {}).then(r => r.json());
  await post({ op: "setCfg", cfg: { flow: 10, deduct: 3, cost: 0.01, members: [{ id: "eric", name: "Éric", color: "#000" }] } });
  const b = async () => (await w.fetch(new Request("https://w.test/douches/badge?dev=" + encodeURIComponent("Le phone de Zoé")), env, {})).text();
  assert.match(await b(), /Nouvel iPhone/);
  let s = await (await w.fetch(new Request("https://w.test/douches"), env, {})).json();
  const auto = s.cfg.members.find(m => m.auto);
  assert.ok(auto && auto.dev === "Le phone de Zoé");
  s = await post({ op: "merge", from: auto.id, to: "eric" });
  assert.equal(s.cfg.members.length, 1); assert.equal(s.cfg.members[0].dev, "Le phone de Zoé");
  assert.ok(s.act.eric);
  assert.match(await b(), /Déjà noté, Éric/);
});

test("douches : push ntfy au superviseur à la fin d'une douche", async () => {
  const w = await loadWorker(), env = makeEnv(), sent = [];
  const realFetch = globalThis.fetch;
  globalThis.fetch = async (u, o) => { if (String(u).startsWith("https://ntfy.sh/")) { sent.push([String(u), o.body]); return new Response("ok"); } return realFetch(u, o); };
  try {
    await w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op: { op: "setCfg", cfg: { flow: 10, deduct: 3, cost: 0.01, red: 80, members: [], ntfy: { topic: "douches-eric-abc123", mode: "all" } } } }) }), env, {});
    const b = () => w.fetch(new Request("https://w.test/douches/badge?qui=Zoé"), env, {}).then(r => r.text());
    await b();
    const s = await (await w.fetch(new Request("https://w.test/douches"), env, {})).json();
    s.act.zoe.start -= 10 * 60000;
    await w.fetch(new Request("https://w.test/douches", { method: "POST", body: JSON.stringify({ op: { op: "setAct", mid: "zoe", a: s.act.zoe } }) }), env, {});
    await b();
    assert.equal(sent.length, 1); assert.match(sent[0][0], /douches-eric-abc123/); assert.match(sent[0][1], /Zoé : 10 min, ~70 L/);
  } finally { globalThis.fetch = realFetch; }
});
