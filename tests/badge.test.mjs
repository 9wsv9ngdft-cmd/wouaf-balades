import test from "node:test";
import assert from "node:assert/strict";
import { loadWorker, makeEnv, client } from "./load-worker.mjs";

// 📲 v4.9.23 : carte NFC = le raccourci appelle /badge, puis l'app prend le badge (/badge-take), une seule fois, pendant 25 s
test("badge NFC : pris une seule fois, puis plus rien ; trop vieux = rien", async () => {
  const worker = await loadWorker(), env = makeEnv(), api = client(worker, env);
  assert.equal((await api.post("/badge-take", {})).j.ok, false);           // personne n'a badgé
  assert.equal((await api.get("/badge")).j.ok, true);                       // le raccourci (GET, « Obtenir le contenu de l'URL »)
  const a = await api.post("/badge-take", {});
  assert.equal(a.j.ok, true); assert.ok(a.j.t > 0);
  assert.equal((await api.post("/badge-take", {})).j.ok, false);           // un 2e téléphone ne le prend pas
  const raw = JSON.parse(await env.WOUAF.get("badge"));
  assert.deepEqual(Object.keys(raw).sort(), ["t", "taken"]);               // ni prénom, ni position
  await env.WOUAF.put("badge", JSON.stringify({ t: Date.now() - 30000, taken: 0 }));
  assert.equal((await api.post("/badge-take", {})).j.ok, false);           // badgé il y a 30 s : trop vieux
});
