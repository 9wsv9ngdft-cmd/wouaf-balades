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
