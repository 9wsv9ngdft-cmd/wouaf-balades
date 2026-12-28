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
    if (u.includes("culture-data.js")) return new Response('window.CULTURE_DATA = { rareWords: [\n { word: "Pétrichor",\n pos: "nom masculin",\n definition: "Odeur \\"terreuse\\".",\n example: "Un pétrichor." }\n],\n riddles: [ { question: "Qui suis-je ?",\n answer: "Un trou." } ] };');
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
    assert.deepEqual(b.word, { w: "Pétrichor", p: "nom masculin", d: 'Odeur "terreuse".', e: "Un pétrichor." });
    assert.deepEqual(b.quiz, { q: "Qui suis-je ?", a: "Un trou." }); assert.equal(b.hist.length, 2);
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

test("radio : une station connue part tout de suite après franceinfo ; une valeur inconnue est refusée", async () => {
  const w = await loadWorker(), env = makeEnv(), post = (p, b) => w.fetch(new Request("https://w.test" + p, { method: "POST", body: JSON.stringify(b) }), env, {});
  await withFetch(async () => new Response(null, { status: 201 }), async () => {
    await post("/brief/abo", { sub: await phone("a") });
    assert.equal((await post("/brief/direct", {})).status, 200);
    await env.WOUAF.put("brfdir", JSON.stringify(Object.assign(await env.WOUAF.get("brfdir", "json"), { at: Date.now() - 6000 })));
    assert.equal((await post("/brief/direct", {})).status, 429);
    assert.deepEqual(await (await post("/brief/direct", { q: "fip" })).json(), { ok: true, n: 1 });
    for (const q of ["https://pirate.test", "constructor"]) assert.equal((await post("/brief/direct", { q })).status, 400);
  });
});
test("avions : les plus proches en vol, avec compagnie, distance et direction", async () => {
  const w = await loadWorker(), env = makeEnv(), ac = [{ flight: "AFR12  ", t: "A320", alt_baro: 8000, gs: 300, baro_rate: -900, lat: 48.9145, lon: 2.2734 }, { flight: "SOL", alt_baro: "ground", lat: 48.83, lon: 2.28 }, { r: "F-ABCD", alt_baro: 1000, lat: 48.8245, lon: 2.3 }];
  const get = () => w.fetch(new Request("https://w.test/brief/avions.json"), env, {});
  await withFetch(async () => new Response(JSON.stringify({ ac })), async () => {
    const o = await (await get()).json();
    assert.deepEqual(o.ac.map(a => a.f), ["F-ABCD", "AFR12"]); assert.equal(o.ac[0].o, "à l'est");
    assert.deepEqual([o.ac[1].c, o.ac[1].a, o.ac[1].v, o.ac[1].d, o.ac[1].o, o.ac[1].m], ["Air France", 2440, 556, 10, "au nord", -1]);
  });
  await withFetch(async () => { throw new Error("panne"); }, async () => assert.equal((await get()).status, 502));
});

// petit protobuf de test : { numéro: nombre | texte | liste d'objets }
const pbv = n => { const o = []; let x = BigInt.asUintN(64, BigInt(n)); do { o.push(Number(x & 127n) | (x > 127n ? 128 : 0)); x >>= 7n; } while (x); return o; };
const pb = o => Object.entries(o).flatMap(([k, v]) => (Array.isArray(v) ? v : [v]).flatMap(x => { if (typeof x === "number") return [...pbv(k * 8), ...pbv(x)]; const b = typeof x === "string" ? [...Buffer.from(x)] : pb(x); return [...pbv(k * 8 + 2), ...pbv(b.length), ...b]; }));
test("bus : prochains passages, retard et avance en direct, course annulée, puis le lendemain", async () => {
  const w = await loadWorker(), env = makeEnv(), RealDate = Date, T = "zen:A", svc = d => ({ days: d, from: "20261101", to: "20270601", add: [], del: [] });
  const bus = { line: "TUVIM Épinettes", to: "Mairie d'Issy", services: { sam: svc("0000010"), lun: svc("1000000") }, stops: [{ id: T, name: "Émile Duployé", times: { sam: [[428, "c1", 8], [453, "c2", 8], [483, "c3", 8], [513, "c4", 8]], lun: [[430, "c9", 8]] } }] };
  const course = (id, d, x) => ({ 1: id, 3: { 1: Object.assign({ 1: id, 3: "20261226" }, x), 2: d == null ? [] : [{ 1: 5, 3: { 1: d } }] } });
  let rt = () => new Response(new Uint8Array(pb({ 1: { 1: "2.0" }, 2: [course("c1", 180), course("c2", -60), course("c3", null, { 4: 3 }), { 1: "alerte", 5: { 10: "x" } }] })));
  const at = async iso => { const n = RealDate.parse(iso); globalThis.Date = class extends RealDate { constructor(...a){ a.length ? super(...a) : super(n); } static now(){ return n; } }; try { return await (await w.fetch(new Request("https://w.test/brief/bus.json"), env, {})).json(); } finally { globalThis.Date = RealDate; } };
  await withFetch(async u => String(u).includes("zenbus") ? rt() : new Response(JSON.stringify(bus)), async () => {
    const o = await at("2026-12-26T06:05:00Z");   // samedi, 7 h 05 à Paris
    assert.deepEqual([o.live, o.s[0].n], [1, "Émile Duployé"]);
    assert.deepEqual(o.s[0].p, [{ h: "7 h 11", m: 6, r: 1, j: "" }, { h: "7 h 32", m: 27, r: 1, j: "" }, { h: "8 h 33", m: 88, r: 0, j: "" }]);
    rt = () => new Response("panne", { status: 500 });
    assert.deepEqual((await at("2026-12-26T06:05:00Z")).s[0].p[0], { h: "7 h 08", m: 3, r: 0, j: "" });
    assert.deepEqual((await at("2026-12-26T20:00:00Z")).s[0].p.map(x => [x.j, x.h]), [["lundi", "7 h 10"]]);
  });
});
