// Passage pour l'appli Radio (dépôt kiwi-ecoute) : seulement nos pages, seulement les récepteurs connus, rien dans la KV.
import test from "node:test";
import assert from "node:assert/strict";
import { loadWorker, makeEnv } from "./load-worker.mjs";
const SITE = "https://9wsv9ngdft-cmd.github.io";

test("radio : origine et récepteurs limités, identifiant du récepteur ajouté", async () => {
  const w = await loadWorker(), env = makeEnv(), old = globalThis.fetch, seen = [];
  globalThis.fetch = async (u, o) => { seen.push([String(u), o]); return new Response(String(u).endsWith("/VER") ? '{"maj":1,"ts":1234567890123456789}' : "users=1\nusers_max=4\n"); };
  try {
    const get = (p, h = { Origin: SITE }) => w.fetch(new Request("https://w.test" + p, { headers: h }), env, {});
    assert.equal((await get("/radio/etat?h=pi3zvl.proxy.kiwisdr.com:8073", {})).status, 403);
    assert.equal((await get("/radio/etat?h=pi3zvl.proxy.kiwisdr.com:8073", { Origin: "https://autre.test" })).status, 403);
    assert.equal((await get("/radio/etat?h=example.com:80")).status, 403);
    assert.equal(seen.length, 0);
    const r = await get("/radio/etat?h=pi3zvl.proxy.kiwisdr.com:8073");
    assert.equal(r.headers.get("Access-Control-Allow-Origin"), SITE);
    assert.match(await r.text(), /users=1[\s\S]*ts=1234567890123456789/);
    assert.equal((await get("/radio/ws?h=pi3zvl.proxy.kiwisdr.com:8073&t=1&s=son")).status, 426);
    assert.equal((await get("/radio/ws?h=pi3zvl.proxy.kiwisdr.com:8073&t=../x&s=son", { Origin: SITE, Upgrade: "websocket" })).status, 400);
    const a = await get("/radio/avions"); assert.equal(a.status, 200);
    assert.match(seen.at(-1)[0], /airplanes\.live/);
    assert.equal((await env.WOUAF.list({ prefix: "" })).keys.length, 0);
  } finally { globalThis.fetch = old; }
});
