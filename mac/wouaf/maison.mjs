// La partie serveur de Wouaf (comptes, superviseur, sorties, trésor, duels…) sur le Mac de la maison : le MÊME code que le Worker Cloudflare
// (worker/wouaf-rappels.js), avec sa petite base rangée dans wouaf.db (table kv, donc comprise dans la copie de chaque jour).
//   node maison.mjs <wouaf-rappels.mjs> <wouaf.db> <port>     écoute seulement sur le Mac lui-même ; serveur.py y mène par https://…:8443/api/
import http from "node:http";
import { DatabaseSync } from "node:sqlite";
import { pathToFileURL } from "node:url";
const [code, base, port] = process.argv.slice(2);
const db = new DatabaseSync(base);
db.exec("PRAGMA busy_timeout = 15000; CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT, fin INTEGER)");
const q = { lire: db.prepare("SELECT v FROM kv WHERE k = ? AND (fin IS NULL OR fin > ?)"), ecrire: db.prepare("INSERT OR REPLACE INTO kv VALUES(?, ?, ?)"), oter: db.prepare("DELETE FROM kv WHERE k = ?"),
  liste: db.prepare("SELECT k FROM kv WHERE substr(k, 1, length(?1)) = ?1 AND (fin IS NULL OR fin > ?2) ORDER BY k"), vieux: db.prepare("DELETE FROM kv WHERE fin <= ?") };
const WOUAF = {   // mêmes gestes que la KV de Cloudflare
  async get(k, type){ const r = q.lire.get(k, Date.now()); return r ? (type === "json" ? JSON.parse(r.v) : r.v) : null; },
  async put(k, v, o){ q.ecrire.run(k, String(v), o && o.expirationTtl ? Date.now() + o.expirationTtl * 1000 : null); },
  async delete(k){ q.oter.run(k); },
  async list({ prefix = "" } = {}){ return { keys: q.liste.all(prefix, Date.now()).map(r => ({ name: r.k })), list_complete: true }; }
};
const env = { WOUAF }, worker = (await import(pathToFileURL(code).href)).default;
const suite = { waitUntil: p => Promise.resolve(p).catch(e => console.error(e)) };
http.createServer(async (req, res) => {
  try{
    const c = []; for await (const x of req) c.push(x);
    const r = await worker.fetch(new Request("http://maison" + req.url, { method: req.method, body: req.method === "POST" ? Buffer.concat(c) : undefined }), env, suite);
    res.writeHead(r.status, { "Content-Type": r.headers.get("content-type") || "application/json" }); res.end(Buffer.from(await r.arrayBuffer()));
  }catch(e){ console.error(e); res.writeHead(500, { "Content-Type": "application/json" }); res.end('{"error":"maison"}'); }
}).listen(+port, "127.0.0.1", () => console.log("prêt"));
// comme le réveil de Cloudflare : aux quarts d'heure
const reveil = () => setTimeout(() => { try{ q.vieux.run(Date.now()); worker.scheduled({ scheduledTime: Date.now() }, env, suite).catch(e => console.error(e)); }catch(e){ console.error(e); } reveil(); }, 900000 - Date.now() % 900000 + 500);
reveil();
