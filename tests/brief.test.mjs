// ☕ /brief.json (écran Waveshare du brief du matin) : sources simulées, aucune donnée de Wouaf.
import test from "node:test";
import assert from "node:assert/strict";
import { loadWorker, makeEnv } from "./load-worker.mjs";

const iso = ms => new Date(ms).toISOString();
function sources(down = () => false){
  const now = Date.now(), seen = [], paris = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" }).format(now), md = paris.slice(5);
  const hours = Array.from({ length: 6 }, (_, i) => paris + "T" + String(7 + i).padStart(2, "0") + ":00");
  const plus = n => iso(Date.parse(paris + "T12:00:00Z") + n * 86400000).slice(0, 10);
  const rss = (t, min) => `<rss><channel><title>Le journal</title><item><title><![CDATA[${t}]]></title><description>&lt;p&gt;R&eacute;sum&#233; \u202f: l&rsquo;essentiel 🎉&lt;/p&gt;</description><pubDate>${new Date(now - min * 60000).toUTCString()}</pubDate></item><item><title>Vieux</title><pubDate>${new Date(now - 9 * 86400000).toUTCString()}</pubDate></item></channel></rss>`;
  const f = async u => {
    u = String(u); seen.push(u); if (down(u)) throw new Error("panne");
    const J = o => new Response(JSON.stringify(o));
    if (u.includes("//api.open-meteo")) return J({ current: { temperature_2m: 3.6, apparent_temperature: 0.4, weather_code: 61, wind_speed_10m: 12, is_day: 0 }, hourly: { time: hours, temperature_2m: [4, 4, 5, 6, 7, 7], precipitation_probability: [10, 20, 60, 70, 20, null], weather_code: [3, 3, 61, 61, 3, 1], is_day: [0, 0, 1, 1, 1, 1] }, daily: { sunrise: [paris + "T08:43"], sunset: [paris + "T16:59"], temperature_2m_max: [8.2], temperature_2m_min: [2.1] } });
    if (u.includes("air-quality")) return J({ current: { european_aqi: 45 }, hourly: { birch_pollen: [0, 0], alder_pollen: [12, 3] } });
    if (u.includes("hubeau")) return J({ data: [{ date_obs: iso(now - 7200000), resultat_obs: 1500 }, { date_obs: iso(now), resultat_obs: 1620 }] });
    if (u.includes("education")) return J({ results: [{ start_date: plus(-7) + "T23:00:00+00:00", end_date: plus(8) + "T23:00:00+00:00" }] });
    if (u.includes("jours-feries")) return J(u.includes(paris.slice(0, 4)) ? { [plus(-1)]: "Passé", [plus(1)]: "Fête test" } : {});
    if (u.includes("wikipedia")) return J({ selected: [{ year: 1900, text: "x".repeat(300) }, { year: 1991, text: "Un événement." }] });
    if (u.includes("saints.js")) return new Response(`window.FRENCH_SAINTS = {\n "${md}": "Étienne",\n};`);
    if (u.includes("feeds.json")) return J({ items: [{ source: "RFI", title: "Titre de secours", summary: "" }] });
    if (u.includes("franceinfo")) return new Response(rss("Une &laquo; grande &raquo; nouvelle", 30));
    if (u.includes("vert.eco")) return new Response(rss("Écolo", 5));
    return new Response("non", { status: 500 });
  };
  return { f, seen };
}
async function withFetch(f, run){ const old = globalThis.fetch; globalThis.fetch = f; try { await run(); } finally { globalThis.fetch = old; } }
const get = (w, env, h) => w.fetch(new Request("https://w.test/brief.json", { headers: h || {} }), env, {});

test("brief : tout est mis en forme, puis gardé 10 min", async () => {
  const w = await loadWorker(), env = makeEnv(), s = sources();
  await withFetch(s.f, async () => {
    const b = await (await get(w, env)).json();
    assert.equal(b.saint, "Étienne");
    assert.deepEqual([b.wx.t, b.wx.f, b.wx.mn, b.wx.mx, b.wx.up, b.wx.dn, b.wx.n], [4, 0, 2, 8, "08:43", "16:59", 1]);
    assert.equal(b.wx.h.length, 6); assert.equal(b.wx.h[5].p, 0);
    assert.match(b.wx.tip, /Grand froid.*Parapluie utile vers 9 h/);
    const p = Object.fromEntries(b.pills.map(x => [x.k, x]));
    assert.equal(p.Seine.v, "1,62 m (monte)"); assert.equal(p.Air.v, "Moyen"); assert.equal(p.Air.s, 1);
    assert.equal(p.Pollens.v, "Aulne (moyen)"); assert.equal(p.Vacances.v, "encore 9 j"); assert.equal(p["Fête test"].v, "demain");
    assert.deepEqual(b.news.map(n => n.t), ["Écolo", "Une « grande » nouvelle"]);
    assert.equal(b.news[1].r, "Résumé : l’essentiel");
    assert.deepEqual(b.day, { y: "1991", t: "Un événement." });
    const n = s.seen.length; await get(w, env); assert.equal(s.seen.length, n);
    assert.deepEqual((await env.WOUAF.list({ prefix: "" })).keys.map(k => k.name), ["brief"]);
  });
});
test("brief : une source en panne n'empêche pas le reste ; titres de secours", async () => {
  const w = await loadWorker(), env = makeEnv(), s = sources(u => !/feeds\.json/.test(u));
  await withFetch(s.f, async () => {
    const b = await (await get(w, env)).json();
    assert.equal(b.wx, null); assert.deepEqual(b.pills, []); assert.equal(b.day, null); assert.equal(b.news[0].t, "Titre de secours");
  });
});
test("brief : panne totale = rien d'enregistré", async () => {
  const w = await loadWorker(), env = makeEnv();
  await withFetch(sources(() => true).f, async () => {
    assert.equal((await get(w, env)).status, 200);
    assert.equal(await env.WOUAF.get("brief"), null);
  });
});
async function phone(n){
  const k = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]), b = a => Buffer.from(a).toString("base64url");
  return { endpoint: "https://web.push.apple.com/" + n, keys: { p256dh: b(await crypto.subtle.exportKey("raw", k.publicKey)), auth: b(crypto.getRandomValues(new Uint8Array(16))) } };
}
test("franceinfo : prévient tous les abonnés, oublie les téléphones partis, une fois par minute", async () => {
  const w = await loadWorker(), env = makeEnv(), sent = [];
  const post = (p, b, h) => w.fetch(new Request("https://w.test" + p, { method: "POST", body: b ? JSON.stringify(b) : undefined, headers: h || {} }), env, {});
  await withFetch(async u => { sent.push(String(u)); return new Response(null, { status: String(u).endsWith("/parti") ? 410 : 201 }); }, async () => {
    assert.deepEqual(await (await post("/brief/direct")).json(), { ok: true, n: 0 });
    assert.equal((await post("/brief/abo", { sub: { endpoint: "https://pirate.test/x", keys: { p256dh: "a", auth: "b" } } })).status, 400);
    const a = await phone("a"), c = await phone("c");
    for (const s of [a, a, await phone("parti"), c]) assert.equal((await post("/brief/abo", { sub: s })).status, 200);
    assert.equal((await post("/brief/abo", { sub: c, off: 1 })).status, 200);
    assert.deepEqual(await (await post("/brief/direct")).json(), { ok: true, n: 1 });
    assert.deepEqual(sent.sort(), ["https://web.push.apple.com/a", "https://web.push.apple.com/parti"]);
    assert.equal(Object.keys(await env.WOUAF.get("brfsub", "json")).length, 1);
    assert.equal((await post("/brief/direct")).status, 429);
    env.HOUSE_KEY = "abc";
    assert.equal((await post("/brief/direct")).status, 401);
  });
});
