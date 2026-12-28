// Wouaf Balades : rappels (notifications) envoyés aux iPhones des promeneurs.
// À coller tel quel dans un Worker Cloudflare, avec :
//   - une base KV liée sous le nom WOUAF
//   - un déclencheur Cron « */15 * * * * » (toutes les 15 minutes)
// Aucune position n'est jamais reçue ni gardée ici : seulement le prénom, les horaires choisis
// et quelques compteurs du jeu (série, coffre, défi, résumé de la semaine).

const APP_URL = "https://9wsv9ngdft-cmd.github.io/wouaf-balades/";
const TZ = "Europe/Paris";
const DOG = "Roxy";
const MAX_USERS = 30;
// Code du superviseur (pause de l'app) : variable secrète SUPERVISOR_CODE dans les réglages du Worker,
// pour qu'il ne soit pas visible dans ce fichier public.
const PUSH_HOSTS = ["push.apple.com", "googleapis.com", "push.services.mozilla.com", "notify.windows.com"];

// ---------- petites aides ----------
const enc = new TextEncoder();
const b64u = buf => { let s = ""; for (const b of new Uint8Array(buf)) s += String.fromCharCode(b); return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); };
const unb64u = s => { s = s.replace(/-/g, "+").replace(/_/g, "/"); while (s.length % 4) s += "="; return Uint8Array.from(atob(s), c => c.charCodeAt(0)); };
const concat = (...a) => { const out = new Uint8Array(a.reduce((n, x) => n + x.length, 0)); let o = 0; for (const x of a){ out.set(x, o); o += x.length; } return out; };
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type, X-Cle" };
const BADGE_MS = 25000;   // 📲 badge NFC valable 25 s (le temps que l'app s'ouvre)
const json = (o, status) => new Response(JSON.stringify(o), { status: status || 200, headers: Object.assign({ "Content-Type": "application/json" }, CORS) });
// 🔑 22/12 : clé de la maison pour les écrans (/ecran, /ecran.json, /meteo, /meteo.json) et l'appli Douches (/douches, pas le badge).
// Le dépôt est public, donc l'adresse du Worker aussi : sans clé, n'importe qui lisait qui est sous la douche et pouvait tout effacer.
// Tant que le secret HOUSE_KEY n'existe pas dans Cloudflare, rien n'est exigé (écrans et appli continuent de marcher pendant qu'on les met à jour) ;
// dès qu'il existe : « ?k=<clé> » dans l'adresse ou en-tête « X-Cle », sinon 401.
function cleOk(req, env, inBody){   // inBody : la clé envoyée dans le corps (l'appli Douches l'y met pour ses envois)
  const k = String(env.HOUSE_KEY || ""); if (!k) return true;
  const v = String(new URL(req.url).searchParams.get("k") || req.headers.get("X-Cle") || inBody || "");
  if (v.length !== k.length) return false;
  let d = 0; for (let i = 0; i < k.length; i++) d |= v.charCodeAt(i) ^ k.charCodeAt(i);
  return d === 0;
}
const noCle = () => json({ error: "cle" }, 401);

// heure locale (Paris) d'un instant
function local(ts){
  const p = {};
  for (const x of new Intl.DateTimeFormat("en-GB", { timeZone: TZ, year:"numeric", month:"numeric", day:"numeric", hour:"2-digit", minute:"2-digit", hourCycle:"h23", weekday:"short" }).formatToParts(new Date(ts))) p[x.type] = x.value;
  return { y:+p.year, m:+p.month, d:+p.day, h:+p.hour, min:+p.minute, dow:["Sun","Mon","Tue","Wed","Thu","Fri","Sat"].indexOf(p.weekday) };
}
// même « jour » que l'app : la journée commence à 4 h
const dayKey = ts => { const l = local(ts - 4*3600000); return `${l.y}-${l.m}-${l.d}`; };
// lundi de la semaine (même clé que l'app)
const weekKey = ts => { const l = local(ts - 4*3600000); return dayKey(ts - ((l.dow + 6) % 7) * 86400000); };
const fmtMin = m => { m = Math.round(m); return m < 60 ? `${m} min` : `${Math.floor(m/60)} h${m % 60 ? " " + String(m % 60).padStart(2, "0") : ""}`; };
const isoDay = ts => { const l = local(ts - 4*3600000); return `${l.y}-${String(l.m).padStart(2, "0")}-${String(l.d).padStart(2, "0")}`; };
// même calcul que l'app : la durée ne paie qu'au-delà des 20 min obligatoires
const walkEuros = min => min <= 20 ? 0 : Math.round((0.35 * Math.pow(min / 25, 1.5) - 0.35 * Math.pow(20 / 25, 1.5)) * 100) / 100;
// 🪙 Clebsous : la monnaie de l'app (100 clebsous = 1 €)
const fmtEur = v => { const n = Math.round((v || 0) * 100); return n.toLocaleString("fr-FR") + (n > 1 ? " clebsous" : " clebsou"); };

// ---------- clés VAPID (créées une seule fois, gardées dans KV) ----------
async function vapid(env, create){
  let v = await env.WOUAF.get("vapid", "json");
  if (!v && create){
    const k = await crypto.subtle.generateKey({ name:"ECDSA", namedCurve:"P-256" }, true, ["sign", "verify"]);
    v = { pub: b64u(await crypto.subtle.exportKey("raw", k.publicKey)), jwk: await crypto.subtle.exportKey("jwk", k.privateKey) };
    await env.WOUAF.put("vapid", JSON.stringify(v));
  }
  return v;
}
async function vapidHeader(v, endpoint){
  const aud = new URL(endpoint).origin;
  const head = b64u(enc.encode(JSON.stringify({ typ:"JWT", alg:"ES256" })));
  const body = b64u(enc.encode(JSON.stringify({ aud, exp: Math.floor(Date.now() / 1000) + 12*3600, sub: APP_URL })));
  const key = await crypto.subtle.importKey("jwk", v.jwk, { name:"ECDSA", namedCurve:"P-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign({ name:"ECDSA", hash:"SHA-256" }, key, enc.encode(head + "." + body));
  return `vapid t=${head}.${body}.${b64u(sig)}, k=${v.pub}`;
}

// ---------- chiffrement du message (RFC 8291, aes128gcm) ----------
async function hkdf(salt, ikm, info, bytes){
  const k = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name:"HKDF", hash:"SHA-256", salt, info }, k, bytes * 8));
}
async function encrypt(sub, text){
  const uaPub = unb64u(sub.keys.p256dh), auth = unb64u(sub.keys.auth);
  const as = await crypto.subtle.generateKey({ name:"ECDH", namedCurve:"P-256" }, true, ["deriveBits"]);
  const asPub = new Uint8Array(await crypto.subtle.exportKey("raw", as.publicKey));
  const uaKey = await crypto.subtle.importKey("raw", uaPub, { name:"ECDH", namedCurve:"P-256" }, false, []);
  const secret = new Uint8Array(await crypto.subtle.deriveBits({ name:"ECDH", public: uaKey }, as.privateKey, 256));
  const ikm = await hkdf(auth, secret, concat(enc.encode("WebPush: info\0"), uaPub, asPub), 32);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const cek = await hkdf(salt, ikm, enc.encode("Content-Encoding: aes128gcm\0"), 16);
  const nonce = await hkdf(salt, ikm, enc.encode("Content-Encoding: nonce\0"), 12);
  const key = await crypto.subtle.importKey("raw", cek, "AES-GCM", false, ["encrypt"]);
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name:"AES-GCM", iv: nonce }, key, concat(enc.encode(text), new Uint8Array([2]))));
  const head = new Uint8Array(21); head.set(salt); new DataView(head.buffer).setUint32(16, 4096); head[20] = 65;
  return concat(head, asPub, ct);
}
async function push(env, v, sub, msg, urgency){
  const body = await encrypt(sub, JSON.stringify(msg));
  const r = await fetch(sub.endpoint, { method:"POST", body, headers:{
    "Authorization": await vapidHeader(v, sub.endpoint), "Content-Encoding":"aes128gcm",
    "Content-Type":"application/octet-stream", "TTL":"3600", "Urgency": urgency || "normal" } });
  return r.status;
}

// ---------- quel message envoyer ----------
const GENERIC = [
  n => `${DOG} t'attend${n ? ", " + n : ""} ! Une petite balade ? 🐾`,
  () => `Des 🦴 et des 🎾 à ramasser aujourd'hui. Tu pars à la chasse avec ${DOG} ?`,
  () => `Et si tu changeais de trajet ? Les rues pas faites depuis 15 jours rapportent double 🗺️`,
  () => `Au-delà des 20 min, ça rapporte : 1 h = ${Math.round(walkEuros(60) * 100)} clebsous 🪙 + les bonus. Plus c'est long, plus ça rapporte.`,
  () => `${DOG} a besoin de se dégourdir les pattes. C'est le moment ? 🐕`
];
function pickMessage(u, slot, now){
  const s = u.state || {}, n = u.walker || "", today = dayKey(now), l = local(now);
  const walked = s.sd === today;
  const danger = (s.sn || 0) >= 2 && s.sd === dayKey(now - 86400000);
  const hot = s.hot && now >= s.hot;
  const defi = s.defis && s.defis[today];
  const dayNo = Math.floor(now / 86400000);
  // dimanche soir : le résumé de la semaine
  if (slot === 1 && l.dow === 0){
    const w = s.wk && s.wk.k === weekKey(now) ? s.wk : { n:0, min:0, eur:0 };
    if (walked) return { title:`🏅 Ta semaine avec ${DOG}`, body:`${w.n} balade${w.n > 1 ? "s" : ""} · ${fmtMin(w.min)} · 🪙 ${fmtEur(w.eur)}. Bravo ${n} ! 💶 C'est jour de paie : ouvre l'app !` };
    return { title:`🏅 Ta semaine avec ${DOG}`, body: w.n
      ? `${w.n} balade${w.n > 1 ? "s" : ""} · ${fmtMin(w.min)} · 🪙 ${fmtEur(w.eur)}. Une dernière ce soir pour finir en beauté ?`
      : `Pas encore de balade cette semaine. ${DOG} compte sur toi ce soir 🐾` };
  }
  if (walked) return null;   // déjà sortie aujourd'hui : on ne dérange pas
  if (slot === 1 && danger) return { title:`🔥 Série de ${s.sn} jours en danger !`, body:`Sors ${DOG} au moins 20 min ce soir pour la garder.` };
  const boosted = (s.boost || []).some(p => isoDay(now) >= p.from && isoDay(now) <= p.to);
  if (boosted) return { title:"🎉 Bonus ×2 aujourd'hui !", body:`Tous les bonus comptent double. Pars à la chasse avec ${DOG} !` };
  const gain = { title:"⏳ Pas encore de balade aujourd'hui", body:`Au moins 20 min avec ${DOG}, c'est obligatoire. Et au-delà : 45 min ${fmtEur(walkEuros(45))} · 1 h ${fmtEur(walkEuros(60))} + les bonus. Ne passe pas à côté !` };
  if (slot === 1) return gain;
  const ideas = [gain];
  if (defi) ideas.push({ title:"🎯 Défi du jour", body:`${defi} (+10 clebsous)` });
  if (hot) ideas.push({ title:"🔥 Le coffre est chaud !", body:`💰 500 clebsous peuvent se cacher sur une rue que tu n'as pas prise depuis longtemps. Pars à la chasse avec ${DOG} ?` });
  const g = GENERIC[(dayNo + slot) % GENERIC.length];
  ideas.push({ title:"Wouaf Balades 🐾", body: g(n) });
  return ideas[(dayNo * 2 + slot) % ideas.length];
}

// ---------- envoi programmé ----------
async function run(env, now){
  const v = await vapid(env, false); if (!v) return;
  const l = local(now), nowMin = l.h * 60 + l.min, date = `${l.y}-${l.m}-${l.d}`;
  const pauses = (await env.WOUAF.get("pauses", "json")) || [];
  const boosts = (await env.WOUAF.get("boosts", "json")) || [];
  const today = isoDay(now);
  if (pauses.some(p => today >= p.from && today <= p.to)) return;   // pause du superviseur : aucun rappel
  const admin = await env.WOUAF.get("admin");
  const list = await env.WOUAF.list({ prefix:"u:" });
  for (const k of list.keys){
    const id = k.name.slice(2);
    const u = await env.WOUAF.get(k.name, "json"); if (!u) continue;
    if (admin && normName(u.walker) === SUP_NAME) continue;   // Éric = testeur : pas de rappels
    const day = (u.sched || [])[l.dow] || [];
    const sent = (await env.WOUAF.get("s:" + id, "json")) || {};
    let changed = false;
    for (const slot of [0, 1]){
      const t = day[slot]; if (!t || !/^\d\d:\d\d$/.test(t)) continue;
      let tm = +t.slice(0, 2) * 60 + +t.slice(3);
      const ce = classEnd(u, l.dow, tm); if (ce != null) tm = ce;   // 🎒 prévu pendant un cours : à la fin du cours
      if (nowMin < tm || nowMin - tm >= 30 || sent[slot] === date) continue;
      if (classEnd(u, l.dow, nowMin) != null) continue;
      sent[slot] = date; changed = true;
      const msg = pickMessage(Object.assign({}, u, { state: Object.assign({}, u.state, { boost: boosts }) }), slot, now);
      if (!msg) continue;
      msg.url = APP_URL; msg.tag = "wouaf";
      try{
        const st = await push(env, v, u.sub, msg);
        if (st === 404 || st === 410){ await env.WOUAF.delete(k.name); await env.WOUAF.delete("s:" + id); changed = false; break; }
      }catch(e){}
    }
    if (changed) await env.WOUAF.put("s:" + id, JSON.stringify(sent));
  }
}

// ---------- adresses appelées par l'app ----------
function okSub(sub){
  try{
    const h = new URL(sub.endpoint).hostname;
    return sub.endpoint.startsWith("https://") && PUSH_HOSTS.some(x => h === x || h.endsWith("." + x)) && sub.keys && sub.keys.p256dh && sub.keys.auth;
  }catch(e){ return false; }
}
const slug = w => String(w || "").toLowerCase().trim().replace(/[^a-z0-9àâäéèêëîïôöùûüç-]/g, "_").slice(0, 30);
// 💶 Paies de la semaine (v2.6) : KV « pays » = { slug: { walker, w: { "AAAA-MM-JJ" (lundi): { eur, at, paid } } } }, 12 semaines par promeneur
async function getPays(env){ return (await env.WOUAF.get("pays", "json")) || {}; }
async function paidMap(env){ const p = await getPays(env), o = {}; for (const k in p){ o[k] = {}; for (const wk in p[k].w || {}) if (p[k].w[wk].paid) o[k][wk] = p[k].w[wk].paid; } return o; }
async function payPut(env, walker, wk, patch){
  if (!/^\d{4}-\d{2}-\d{2}$/.test(String(wk || ""))) return false;
  const p = await getPays(env), k = slug(walker); if (!k) return false;
  const e = p[k] = p[k] || { walker: String(walker).slice(0, 30), w: {} };
  e.w[wk] = Object.assign(e.w[wk] || {}, patch);
  const ks = Object.keys(e.w).sort(); while (ks.length > 12) delete e.w[ks.shift()];
  await env.WOUAF.put("pays", JSON.stringify(p)); return true;
}
const okId = id => typeof id === "string" && /^[A-Za-z0-9-]{8,64}$/.test(id);
// 🔑 Superviseur « Éric » : le premier téléphone qui prend ce prénom (sans accents ni majuscules) le réclame (POST /claim) et reçoit un jeton
// aléatoire gardé dans KV « admin ». Les routes superviseur acceptent ce jeton OU le code SUPERVISOR_CODE.
const normName = w => String(w || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
const SUP_NAME = "eric";
const CLAIM_FREE_BEFORE = Date.parse("2026-11-14T18:40:00Z");   // Éric pris avant cette heure = libéré (choix de l'utilisateur : pas de code, juste « Éric »)
const safeEq = (a, b) => { a = String(a); b = String(b); if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; };
const newToken = () => b64u(crypto.getRandomValues(new Uint8Array(24)));
async function supOk(env, b){
  if (!b) return false;
  if (env.SUPERVISOR_CODE && b.code != null && safeEq(b.code, env.SUPERVISOR_CODE) && !(await env.WOUAF.get("supacc"))) return true;   // v4.4 : l'ancien code s'arrête à la bascule
  if (typeof b.token === "string" && b.token.length >= 16){
    const a = await env.WOUAF.get("admin", "json");
    if (a && supTokens(a).some(t => safeEq(t.t, b.token))) return true;
  }
  return false;
}
// 📱 v4.4 : plusieurs téléphones connectés au même compte superviseur (un jeton par téléphone). Ancien format : un seul `token`.
const SUP_MAX_PHONES = 6;
const supTokens = a => (a && Array.isArray(a.tokens) && a.tokens.length) ? a.tokens.filter(x => x && typeof x.t === "string") : (a && a.token ? [{ t: a.token, at: a.at || 0 }] : []);
const supSave = (env, a, list) => env.WOUAF.put("admin", JSON.stringify(Object.assign({}, a, { token: list[0].t, tokens: list })));

// 👤 v4.4 : comptes. Identifiant fixe (sert à se reconnecter), prénom affiché modifiable, code (4 chiffres ou mot de passe) jamais gardé en clair.
// KV acc:<identifiant> = { login, key, name, h, salt, at, toks:[{t,at}], sup?, nocode? } ; acck:<clé> = identifiant ; names = { <clé>: { k, n } } (public, sans identifiant)
// La « clé » = le prénom sous lequel le serveur range tout (d: b: a: use: pays…) : pour un promeneur d'avant, son prénom actuel ; pour un nouveau, son identifiant.
// Elle ne change jamais : changer de prénom ne change que l'affichage (plus de doublon côté serveur).
const ACC_FAILS = 10;   // codes ratés par jour et par identifiant
const okLogin = l => typeof l === "string" && /^[\p{L}\p{N}_.-]{2,20}$/u.test(l.trim());
const okCode = c => typeof c === "string" && (/^\d{4}$/.test(c) || (c.length >= 6 && c.length <= 64));
const cleanName = n => String(n || "").replace(/\s+/g, " ").trim().slice(0, 30);
async function hashCode(code, salt){
  const k = await crypto.subtle.importKey("raw", enc.encode(String(code)), "PBKDF2", false, ["deriveBits"]);
  return b64u(await crypto.subtle.deriveBits({ name:"PBKDF2", hash:"SHA-256", salt: unb64u(salt), iterations: 5000 }, k, 256));
}
const accGet = (env, login) => env.WOUAF.get("acc:" + slug(normName(login)), "json");
const accPut = (env, a) => env.WOUAF.put("acc:" + slug(normName(a.login)), JSON.stringify(a));
const accTokOk = (a, t) => !!(a && typeof t === "string" && t.length >= 16 && (a.toks || []).some(x => safeEq(x.t, t)));
async function accNewTok(env, a){ const t = newToken(); a.toks = (a.toks || []).concat([{ t, at: Date.now() }]).slice(-6); await accPut(env, a); return t; }
async function namesGet(env){ return (await env.WOUAF.get("names", "json")) || {}; }
async function namesSet(env, key, name){ const m = await namesGet(env); m[slug(key)] = { k: key, n: name }; await env.WOUAF.put("names", JSON.stringify(m)); }
// prénom affiché déjà utilisé par quelqu'un d'autre (son prénom affiché ou sa clé) ?
async function nameTaken(env, name, myKey){
  const m = await namesGet(env), n = normName(name);
  return Object.values(m).some(x => !(myKey != null && slug(x.k) === slug(myKey)) && (normName(x.n) === n || normName(x.k) === n));
}
const accView = a => ({ login: a.login, key: a.key, name: a.name, sup: a.sup ? 1 : 0 });
// remplace les clés par les prénoms affichés dans le texte d'une notification
async function withNames(env, txt){
  try{ const m = await namesGet(env);
    for (const x of Object.values(m)) if (x.n && x.n !== x.k) txt = txt.replace(new RegExp("(^|[^\\p{L}])" + x.k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "(?![\\p{L}])", "gu"), "$1" + x.n);
  }catch(e){}
  return txt;
}
async function isTester(env, walker){ return normName(walker) === SUP_NAME && !!(await env.WOUAF.get("admin")); }
// efface toutes les clés d'un préfixe : on relit la liste depuis le début tant qu'il en reste (pas de curseur à garder entre deux suppressions)
async function wipe(env, prefix){
  const done = new Set();
  for (let i = 0; i < 200; i++){
    const l = await env.WOUAF.list({ prefix });
    const todo = l.keys.filter(k => !done.has(k.name));
    if (!todo.length) break;
    for (const k of todo){ await env.WOUAF.delete(k.name); done.add(k.name); }
  }
  return done.size;
}
// trésors de la semaine déjà trouvés : [{ wk, by }]
async function treasures(env){
  const l = await env.WOUAF.list({ prefix:"t:" }), out = [];
  for (const k of l.keys.slice(0, 20)){ const by = await env.WOUAF.get(k.name); if (by) out.push({ wk: k.name.slice(2), by }); }
  return out;
}
// dernière vraie sortie de Roxy (balades annulées exclues), recalculée à partir des chiffres de chaque promeneur
async function recomputeLast(env){
  const l = await env.WOUAF.list({ prefix:"d:" });
  let best = null;
  for (const k of l.keys){
    const d = await env.WOUAF.get(k.name, "json"); if (!d) continue;
    for (const w of d.walks || []) if (!w.v && (!best || w.e > best.t)) best = { walker: d.walker, t: w.e, min: w.min };
  }
  if (best) await env.WOUAF.put("last", JSON.stringify(best)); else await env.WOUAF.delete("last");
}
const cleanSched = s => Array.from({ length:7 }, (_, i) => [0, 1].map(j => { const t = s && s[i] && s[i][j]; return typeof t === "string" && /^\d\d:\d\d$/.test(t) ? t : ""; }));
// 🎒 heures de cours (v2.6) : [début, fin] par jour (index = getDay()) ; pendant un cours, aucune notification ; un rappel prévu pendant un cours part à la fin du cours
const toMin = t => +t.slice(0, 2) * 60 + +t.slice(3);
const cleanCours = s => Array.from({ length:7 }, (_, i) => { const a = s && s[i]; return Array.isArray(a) && [0, 1].every(j => typeof a[j] === "string" && /^\d\d:\d\d$/.test(a[j])) && toMin(a[0]) < toMin(a[1]) ? [a[0], a[1]] : ["", ""]; });
const classEnd = (u, dow, min) => { if (!u || u.vac || !u.cours) return null; const c = u.cours[dow]; if (!c || !c[0]) return null; const a = toMin(c[0]), b = toMin(c[1]); return min >= a && min < b ? b : null; };
const cleanState = s => (s && typeof s === "object" && JSON.stringify(s).length < 3000) ? s : {};

// ---------- ⚔️ Duels entre promeneurs (v2.1) ----------
// KV « duels » = liste de tous les duels (petite famille). Un duel : { id, from, to, days (3|7), type ("walks"|"streets"), stake (0|25|50|100),
// status (pending | active | done | declined | expired | cancelled), created, start / end (jours « AAAA-MM-JJ » inclus, la journée commence à 4 h comme l'app),
// cancel: [prénoms qui veulent annuler], cells: { case: prénom } (guerre des rues, effacées à la fin), lost: { prénom: rues perdues }, res: { a, b, winner, why } }
const DUEL_TTL = 6 * 3600000, DUEL_DAYS = [3, 7], DUEL_STAKES = [25, 50, 100], DUEL_TYPES = ["walks", "streets"];
const addDays = (iso, n) => { const d = new Date(iso + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const same = (a, b) => normName(a) === normName(b);
const inDuel = (du, w) => same(du.from, w) || same(du.to, w);
const otherOf = (du, w) => same(du.from, w) ? du.to : du.from;
const isOpen = du => du.status === "pending" || du.status === "active";
async function pushTo(env, walker, title, body, tag){   // notification à un promeneur (s'il a activé les rappels)
  try{
    body = await withNames(env, body);
    const v = await vapid(env, false); if (!v) return;
    const l = await env.WOUAF.list({ prefix:"u:" });
    const lt = local(Date.now()), nm = lt.h * 60 + lt.min;
    for (const k of l.keys){ const u = await env.WOUAF.get(k.name, "json"); if (u && same(u.walker, walker) && classEnd(u, lt.dow, nm) == null) await push(env, v, u.sub, { title, body, url: APP_URL, tag: tag || "wouaf-duel" }); }
  }catch(e){}
}
async function addAdj(env, walker, cs, why, id){   // les mises passent par les corrections (appliquées par le téléphone, hors plafond)
  const k = "a:" + slug(walker), adj = (await env.WOUAF.get(k, "json")) || [];
  if (adj.some(a => a.id === id)) return;
  adj.push({ id, cs, why, t: Date.now(), duel: 1 });
  await env.WOUAF.put(k, JSON.stringify(adj.slice(-50)));
}
// score : balades valides (≥ 20 min, pas annulées) faites pendant le duel ; à égalité, les minutes. Guerre des rues : nombre de rues possédées.
async function duelScore(env, du){
  if (du.type === "streets"){
    const c = { [du.from]: 0, [du.to]: 0 };
    for (const k in du.cells || {}){ const o = du.cells[k]; if (same(o, du.from)) c[du.from]++; else if (same(o, du.to)) c[du.to]++; }
    return { a: c[du.from], b: c[du.to], am: 0, bm: 0 };
  }
  const one = async w => { const d = await env.WOUAF.get("d:" + slug(w), "json"), r = { n: 0, m: 0 };
    for (const x of (d && d.walks) || []){ const day = isoDay(x.e * 1000); if (!x.v && x.min >= 20 && day >= du.start && day <= du.end){ r.n++; r.m += x.min; } }
    return r; };
  const A = await one(du.from), B = await one(du.to);
  return { a: A.n, b: B.n, am: A.m, bm: B.m };
}
async function finishDuel(env, du, winner, why){
  du.status = "done"; du.res = Object.assign(du.res || {}, { winner: winner || null, why: why || "end" }); du.doneAt = Date.now();
  delete du.cells;   // guerre des rues : plus aucune case gardée sur le serveur
  if (winner && du.stake){
    const loser = otherOf(du, winner);
    await addAdj(env, winner, du.stake, `⚔️ Duel gagné contre ${loser}`, "dw" + du.id);
    await addAdj(env, loser, -du.stake, `⚔️ Duel perdu contre ${winner}`, "dl" + du.id);
  }
  const txt = winner ? `${winner} a gagné le duel${why === "quit" ? " (abandon)" : ""}${du.stake ? ` : +${du.stake} clebsous` : ""} !` : "Égalité : chacun garde sa mise.";
  await pushTo(env, du.from, "⚔️ Duel terminé", txt); await pushTo(env, du.to, "⚔️ Duel terminé", txt);
}
// lit les duels et les met à jour : défi sans réponse au bout de 6 h = expiré ; duel fini (jour de fin passé) = résultat
async function getDuels(env, now){
  const l = (await env.WOUAF.get("duels", "json")) || [], today = isoDay(now);
  let changed = false;
  for (const du of l){
    if (du.status === "pending" && now - du.created > DUEL_TTL){ du.status = "expired"; changed = true; }
    else if (du.status === "active" && today > du.end){
      const sc = await duelScore(env, du); du.res = { a: sc.a, b: sc.b, am: sc.am, bm: sc.bm };
      const w = sc.a !== sc.b ? (sc.a > sc.b ? du.from : du.to) : (du.type === "walks" && sc.am !== sc.bm ? (sc.am > sc.bm ? du.from : du.to) : null);
      await finishDuel(env, du, w, "end"); changed = true;
    }
  }
  if (changed) await env.WOUAF.put("duels", JSON.stringify(l.slice(-60)));
  return l;
}
const saveDuels = (env, l) => env.WOUAF.put("duels", JSON.stringify(l.slice(-60)));
async function duelView(env, du){   // ce que voit l'app : sans les cases (sauf pour la carte, demandée à part)
  const o = Object.assign({}, du); delete o.cells;
  if (du.status === "active") o.score = await duelScore(env, du);
  return o;
}
// promeneurs qu'on peut défier : ceux qui ont déjà envoyé une balade ou une sauvegarde (Éric testeur exclu), avec leur tirelire du mois si connue
async function players(env){
  const out = {}, admin = await env.WOUAF.get("admin");
  for (const pre of ["d:", "b:"]){
    const l = await env.WOUAF.list({ prefix: pre });
    for (const k of l.keys){ const d = await env.WOUAF.get(k.name, "json"); const w = d && d.walker; if (!w || (admin && normName(w) === SUP_NAME)) continue;
      const key = normName(w); if (!out[key]) out[key] = { walker: w, cs: null }; if (pre === "d:" && d.sum && typeof d.sum.cs === "number") out[key].cs = d.sum.cs; }
  }
  return Object.values(out);
}
// 🧭 classement des explorateurs (v2.3) : semaine du lundi au dimanche (journée de l'app, 4 h) ; points = 3 × rues neuves + objets,
// balades valides (≥ 20 min, non annulées), Éric testeur exclu. On ne renvoie QUE les places (ex aequo = même place), jamais les points.
const weekOfDay = day => { const d = new Date(day + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() - (d.getUTCDay() + 6) % 7); return d.toISOString().slice(0, 10); };
async function explorers(env, now){
  const wk = weekOfDay(isoDay(now)), pd = new Date(wk + "T12:00:00Z"); pd.setUTCDate(pd.getUTCDate() - 7);
  const pwk = pd.toISOString().slice(0, 10), admin = await env.WOUAF.get("admin"), sc = { [wk]: {}, [pwk]: {} };
  const keys = []; let cur;   // toutes les pages de la liste (la KV pagine)
  do { const l = await env.WOUAF.list({ prefix:"d:", cursor: cur }); keys.push(...l.keys); cur = l.list_complete ? null : l.cursor; } while (cur);
  for (const k of keys){ const d = await env.WOUAF.get(k.name, "json"); if (!d || !d.walker || (admin && normName(d.walker) === SUP_NAME)) continue;
    for (const w of d.walks || []){ if (w.v || w.min < 20) continue; const k2 = weekOfDay(isoDay(w.e * 1000)); if (!sc[k2]) continue;
      sc[k2][d.walker] = (sc[k2][d.walker] || 0) + 3 * (w.nc || 0) + (w.ob || 0); } }
  const rank = o => { const a = Object.entries(o).filter(x => x[1] > 0).sort((x, y) => y[1] - x[1] || x[0].localeCompare(y[0]));
    return a.map(x => ({ w: x[0], r: a.findIndex(y => y[1] === x[1]) + 1 })); };
  return { wk, rank: rank(sc[wk]), prev: { wk: pwk, rank: rank(sc[pwk]) } };
}
// 👃 Flair (v2.4) : pendant une balade, le téléphone dit seulement « commencée » (heure) et « finie » ; le cron (toutes les 15 min)
// envoie « Roxy a flairé quelque chose ! » à partir de 5 min de balade, jusqu'à 3 h. Jamais de position.
const FLAIR_MIN = 5 * 60000, LIVE_MAX = 3 * 3600000;
async function flairs(env, now){
  const live = (await env.WOUAF.get("live", "json")) || {};
  let ch = false;
  for (const k of Object.keys(live)){
    const x = live[k];
    if (!x || now - x.s * 1000 > LIVE_MAX){ delete live[k]; ch = true; continue; }
    if (now - x.s * 1000 >= FLAIR_MIN - 30000 && now - (x.f || 0) > 10 * 60000){
      x.f = now; ch = true;
      await pushTo(env, x.w, "👃 Roxy a flairé quelque chose !", "Une piste fraîche tout près… elle disparaît dans 3 min 🐾", "wouaf-flair");
    }
  }
  if (ch) await env.WOUAF.put("live", JSON.stringify(live));
}
// 🐾 compteur de la famille (v2.4) : km et rues neuves de toutes les balades depuis la remise à zéro (KV « fam », recalculé si absent)
// 📟 /ecran : les parties qui « listent » la KV (classement, trésor) sont gardées 15 min (KV « ecran ») pour rester loin de la limite de 1 000 listes par jour.
const ECRAN_TTL = 15 * 60000;
const ascii = t => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^\x20-\x7e]/g, "").trim();
// partie « lente » des écrans (listes de la KV), gardée 15 min : classement, couronne, trésor, chiffres de la semaine (famille entière)
async function ecranCache(env, now){
  let c = await env.WOUAF.get("ecran", "json");
  if (!c || now - c.at > ECRAN_TTL || !c.week){
    const ex = await explorers(env, now), tr = await treasures(env), wk = weekOfDay(isoDay(now)).split("-").map(Number).join("-");
    const t = tr.find(x => String(x.wk).split("-").map(Number).join("-") === wk);
    c = { at: now, rank: ex.rank.slice(0, 3), prev: ex.prev.rank.slice(0, 3), tr: t ? t.by : "", week: await ecranWeek(env, now) };
    await env.WOUAF.put("ecran", JSON.stringify(c));
  }
  return c;
}
// 📟 chiffres de la semaine pour le grand écran : balades et km depuis lundi, minutes des 7 derniers jours, série de jours ≥ 20 min (toute la famille)
async function ecranWeek(env, now){
  const today = isoDay(now), wk = weekOfDay(today), days = [], mins = {}, good = new Set();
  for (let i = 6; i >= 0; i--) days.push(isoDay(now - i * 86400000));
  let n = 0, m = 0; const keys = []; let cur;
  do { const l = await env.WOUAF.list({ prefix:"d:", cursor: cur }); keys.push(...l.keys); cur = l.list_complete ? null : l.cursor; } while (cur);
  for (const k of keys){ const d = await env.WOUAF.get(k.name, "json"); for (const w of (d && d.walks) || []){
    if (w.v || (w.min || 0) < 2) continue; const day = isoDay((w.e || 0) * 1000);
    if (weekOfDay(day) === wk){ n++; m += w.m || 0; }
    mins[day] = (mins[day] || 0) + (w.min || 0); if ((w.min || 0) >= 20) good.add(day); } }
  let streak = 0, t = good.has(today) ? now : now - 86400000;
  while (good.has(isoDay(t)) && streak < 400){ streak++; t -= 86400000; }
  return { n, km: Math.round(m / 100) / 10, streak, days: days.map(d => Math.round(mins[d] || 0)), dow: days.map(d => new Date(d + "T12:00:00Z").getUTCDay()) };
}
async function ecranTxt(env, now){
  const c = await ecranCache(env, now);
  const names = await namesGet(env), nm = w => ascii((names[slug(w)] || {}).n || w).slice(0, 12) || "?";
  const last = await env.WOUAF.get("last", "json"), f = await famGet(env), L = ["#Roxy"];
  if (last && last.t){
    const ago = Math.max(0, Math.round((now / 1000 - last.t) / 60)), h = Math.floor(ago / 60);
    L.push("Sortie par " + nm(last.walker), ago < 60 ? "il y a " + ago + " min" : "il y a " + h + " h " + String(ago % 60).padStart(2, "0"),
      "pendant " + (last.min || 0) + " min", h >= 24 ? "Tu lui manques !" : h >= 14 ? "Elle attend..." : "Contente :)");
  } else L.push("Pas encore sortie", "aujourd'hui...");
  L.push("#Podium");
  if (c.rank.length) for (const x of c.rank) L.push(x.r + ". " + nm(x.w) + (x.r === 1 ? " *" : ""));
  else L.push("Personne encore", "cette semaine");
  if (c.prev.length) L.push("Couronne: " + nm(c.prev[0].w));
  L.push("#Famille", (f.n || 0) + " balades", Math.round((f.m || 0) / 1000) + " km", Math.round((f.min || 0) / 60) + " h dehors",
    c.tr ? "Tresor: " + nm(c.tr) : "Tresor: a trouver !");
  return L.map(l => l.slice(0, 21)).join("\n") + "\n";
}
// 📟 /ecran.json : le grand écran tactile (ESP32-S3 7 pouces). Chiffres seulement : ni position, ni trajet, ni argent.
async function ecranJson(env, now){
  const c = await ecranCache(env, now), names = await namesGet(env), nm = w => String((names[slug(w)] || {}).n || w || "").slice(0, 16);
  const last = await env.WOUAF.get("last", "json"), f = await famGet(env), out = { v: 1 };
  if (last && last.t){ const ago = Math.max(0, Math.round((now / 1000 - last.t) / 60));
    out.roxy = { who: nm(last.walker), ago, min: last.min || 0, at: String(local(last.t * 1000).h).padStart(2, "0") + " h " + String(local(last.t * 1000).min).padStart(2, "0"),
      mood: ago >= 24 * 60 ? 15 : ago >= 14 * 60 ? 40 : ago >= 8 * 60 ? 65 : 90 };
  } else out.roxy = { who: "", ago: -1, min: 0, at: "", mood: 30 };
  // une balade est en cours (sans dire qui) : la maison dessinée montre la gamelle et les pattes de Roxy
  const live = (await env.WOUAF.get("live", "json")) || {};
  if (Object.values(live).some(x => x && now - x.s * 1000 < LIVE_MAX)) out.roxy.dehors = true;
  out.rank = c.rank.map(x => ({ w: nm(x.w), r: x.r }));
  out.crown = c.prev.length ? nm(c.prev[0].w) : "";
  out.tr = c.tr ? nm(c.tr) : "";
  out.week = c.week;
  out.fam = { n: f.n || 0, km: Math.round((f.m || 0) / 1000), h: Math.round((f.min || 0) / 60), nc: f.nc || 0 };
  // 🚿 douches (même Worker, données à part « dch: ») : qui est dans la salle de bain, dernière douche
  try {
    const { cfg, act, sess } = await dchState(env), mem = (cfg && cfg.members) || [], nmD = id => ((mem.find(x => x.id === id) || {}).name || id || "").slice(0, 16);
    const busy = Object.keys(act || {}).filter(k => act[k] && act[k].start && now - act[k].start < 3 * 3600000);
    const ls = (sess || []).filter(s => !s.demo).slice(-1)[0], td = isoDay(now);
    out.dch = { busy: busy.map(nmD), since: busy.length ? Math.round((now - act[busy[0]].start) / 60000) : 0,
      last: ls ? { who: ls.name || nmD(ls.who), min: Math.round((ls.bathMs || (ls.end - ls.start) || 0) / 60000), l: Math.round(ls.liters || 0), ago: Math.round((now - (ls.end || ls.start)) / 60000) } : null,
      today: (sess || []).filter(s => !s.demo && isoDay(s.start) === td).length };
  } catch (e) { out.dch = null; }
  return out;
}
async function famGet(env){
  let f = await env.WOUAF.get("fam", "json");
  if (!f){
    f = { m:0, nc:0, n:0, min:0 }; const keys = []; let cur;
    do { const l = await env.WOUAF.list({ prefix:"d:", cursor: cur }); keys.push(...l.keys); cur = l.list_complete ? null : l.cursor; } while (cur);
    for (const k of keys){ const d = await env.WOUAF.get(k.name, "json"); for (const w of (d && d.walks) || []) if (!w.v){ f.m += w.m || 0; f.nc += w.nc || 0; f.n++; f.min += w.min || 0; } }
    await env.WOUAF.put("fam", JSON.stringify(f));
  }
  return f;
}
// 🏅 record du mois : la plus longue balade valide (≥ 20 min) du mois, tous promeneurs (Éric testeur exclu)
async function recomputeRecord(env, mk){
  const l = await env.WOUAF.list({ prefix:"d:" }), admin = await env.WOUAF.get("admin");
  let best = null;
  for (const k of l.keys){ const d = await env.WOUAF.get(k.name, "json"); if (!d || (admin && normName(d.walker) === SUP_NAME)) continue;
    for (const w of d.walks || []) if (!w.v && w.min >= 20 && isoDay(w.e * 1000).slice(0, 7) === mk && (!best || w.min > best.min)) best = { walker: d.walker, min: w.min, e: w.e }; }
  if (best) await env.WOUAF.put("rec:" + mk, JSON.stringify(best)); else await env.WOUAF.delete("rec:" + mk);
}

// 🥈 cadeau argenté (v3.9) : KV « spos » = { id, lat, lon, at } posé par Éric ; « sv:<id> » = prénom du gagnant. Même vue publique que le trésor doré (position dans /pause).
async function silverView(env){
  const sp = await env.WOUAF.get("spos", "json"); if (!sp) return null;
  return Object.assign({}, sp, { by: sp.by || (await env.WOUAF.get("sv:" + sp.id)) || null });
}

// 📍 cachettes du superviseur (23/12, idée d'Éric) : il pose à l'avance ~20 cachettes, chacune « g » (trésor doré) ou « s » (cadeau argenté).
// KV « stash » = { list:[{ id, k, lat, lon, at, r }], gwk, swk, gl, sl } : r = nombre de fois tirée, gwk / swk = semaine du dernier tirage, gl / sl = dernière tirée.
// La liste ne quitte jamais le serveur (seulement pour le superviseur) : les téléphones ne reçoivent que la cachette tirée (« hpos » / « spos », comme avant).
// Chaque lundi (4 h, journée de l'app) : une dorée au hasard pour le trésor de la semaine (sauf trésor posé à la main pour cette semaine) ;
// cadeau argenté trouvé ou retiré → un nouveau tiré parmi les argentées le lundi suivant. Pas deux fois la même tant que toutes ne sont pas sorties.
const STASH_MAX = 60;
function stashPick(st, k){
  const l = st.list.filter(x => x.k === k); if (!l.length) return null;
  const min = Math.min(...l.map(x => x.r || 0)), last = k === "g" ? st.gl : st.sl;
  let c = l.filter(x => (x.r || 0) === min); if (c.length > 1) c = c.filter(x => x.id !== last);
  const e = c[Math.floor(Math.random() * c.length)]; e.r = (e.r || 0) + 1;
  if (k === "g") st.gl = e.id; else st.sl = e.id;
  return e;
}
async function stashGold(env, st, now){   // trésor de la semaine tiré dans les cachettes dorées (jamais s'il est déjà trouvé)
  const wk = weekKey(now);
  if (await env.WOUAF.get("t:" + wk)) return { error:"found" };
  const e = stashPick(st, "g"); if (!e) return { error:"empty" };
  const hpos = { wk, lat: e.lat, lon: e.lon, at: now, stash: e.id };
  await env.WOUAF.put("hpos", JSON.stringify(hpos));
  return { hpos };
}
async function stashSilver(env, st, now){   // nouveau cadeau argenté tiré dans les cachettes argentées (nouvel identifiant = nouveau cadeau)
  const e = stashPick(st, "s"); if (!e) return { error:"empty" };
  const spos = { id: now.toString(36), lat: e.lat, lon: e.lon, at: now, stash: e.id };
  await env.WOUAF.put("spos", JSON.stringify(spos));
  return { silver: Object.assign({}, spos, { by: null }) };
}
// appelé à chaque GET /pause et à chaque passage du cron : ne fait rien (une lecture) tant que la semaine ne change pas
async function stashTick(env, now){
  const st = await env.WOUAF.get("stash", "json"); if (!st || !Array.isArray(st.list) || !st.list.length) return;
  const wk = weekKey(now); let ch = false;
  if (st.gwk !== wk){ st.gwk = wk; ch = true;
    if (st.list.some(x => x.k === "g")){
      const cur = await env.WOUAF.get("hpos", "json");
      if (!(cur && cur.wk === wk && !cur.auto)) await stashGold(env, st, now);   // déjà posé à la main ou déjà tiré pour cette semaine : on garde
    }
  }
  if (st.swk !== wk){ st.swk = wk; ch = true;
    if (st.list.some(x => x.k === "s")){ const sv = await silverView(env); if (!sv || sv.by) await stashSilver(env, st, now); }
  }
  if (ch) await env.WOUAF.put("stash", JSON.stringify(st));
}

// 🏆 Trophées de Roxy du mois (v3.8) : calculés une fois, au 1er du mois, avec les chiffres déjà envoyés (60 dernières balades de chaque promeneur),
// puis gardés dans KV « hon:AAAA-MM » pour le palmarès de l'année. Aucune position, aucun trajet. Éric (testeur) est exclu.
const TROPHY_DEFS = [
  { id:"cc",    ic:"💩", name:"Roi du Caca",      f: ws => ws.reduce((a, w) => a + (w.cc || 0), 0) },
  { id:"pp",    ic:"💧", name:"Maître Arroseur",  f: ws => ws.reduce((a, w) => a + (w.pp || 0), 0) },
  { id:"nc",    ic:"🗺️", name:"Explorateur",      f: ws => ws.reduce((a, w) => a + (w.nc || 0), 0) },
  { id:"km",    ic:"🏃", name:"Marathonien",      f: ws => Math.round(ws.reduce((a, w) => a + (w.m || 0), 0) / 100) / 10 },
  { id:"best",  ic:"⏱️", name:"Patient",          f: ws => ws.reduce((a, w) => Math.max(a, w.min || 0), 0) },
  { id:"days",  ic:"🔥", name:"Fidèle",           f: ws => new Set(ws.filter(w => (w.min || 0) >= 20).map(w => isoDay((w.e || 0) * 1000))).size },
  { id:"rain",  ic:"🌧️", name:"Courageux",        f: ws => ws.filter(w => w.rn).length },
  { id:"early", ic:"🌅", name:"Lève-tôt",        f: ws => ws.filter(w => w.s && local(w.s * 1000).h < 8).length },
  { id:"duo",   ic:"🤝", name:"Sociable",         f: ws => ws.filter(w => w.du).length }
];
async function computeHonors(env, mk){
  const l = await env.WOUAF.list({ prefix:"d:" }), admin = await env.WOUAF.get("admin"), per = [];
  for (const k of l.keys){
    const d = await env.WOUAF.get(k.name, "json"); if (!d || (admin && normName(d.walker) === SUP_NAME)) continue;
    const ws = (d.walks || []).filter(w => !w.v && isoDay((w.e || 0) * 1000).slice(0, 7) === mk);
    if (ws.length) per.push({ w: d.walker, ws });
  }
  if (!per.length) return null;
  const t = {};
  for (const def of TROPHY_DEFS){
    const vals = per.map(p => ({ w: p.w, v: def.f(p.ws) })), best = Math.max(...vals.map(x => x.v));
    if (best > 0) t[def.id] = { w: vals.filter(x => x.v === best).map(x => x.w), v: best };
  }
  const all = per.flatMap(p => p.ws), sum = k => all.reduce((a, w) => a + (w[k] || 0), 0);
  return { mk, t, fam: { n: all.length, walkers: per.length, m: sum("m"), min: sum("min"), pp: sum("pp"), cc: sum("cc"), nc: sum("nc"), ob: sum("ob") }, at: Date.now() };
}
// tous les mois terminés (calcule ceux qui manquent) ; le mois en cours n'est jamais figé
async function honorsAll(env, now){
  const cur = isoDay(now).slice(0, 7), months = new Set();
  const l = await env.WOUAF.list({ prefix:"d:" });
  for (const k of l.keys){ const d = await env.WOUAF.get(k.name, "json"); for (const w of (d && d.walks) || []) if (!w.v && w.e){ const mk = isoDay(w.e * 1000).slice(0, 7); if (mk < cur) months.add(mk); } }
  for (const mk of months) if (!(await env.WOUAF.get("hon:" + mk))){ const h = await computeHonors(env, mk); if (h) await env.WOUAF.put("hon:" + mk, JSON.stringify(h)); }
  const out = [], hl = await env.WOUAF.list({ prefix:"hon:" });
  for (const k of hl.keys){ const h = await env.WOUAF.get(k.name, "json"); if (h) out.push(h); }
  return out.sort((a, b) => a.mk < b.mk ? -1 : 1);
}

// ======================================================================================
// 🚿 SUIVI DOUCHES (appli à part : https://9wsv9ngdft-cmd.github.io/suivi-douches/)
// Hébergé ici pour profiter du déploiement automatique ; rien n'est partagé avec Wouaf.
// Routes sous /douches seulement ; données KV sous le préfixe « dch: » seulement.
// Gardé : prénoms, heures d'entrée / sortie, durées, litres, coût. Ni position ni e-mail.
//   GET  /douches              → { cfg, act, sess }
//   POST /douches  { op }      → applique l'opération, renvoie l'état
//   GET  /douches/badge?dev=<nom de l'iPhone> (ou ?qui=Prénom) → porte (entrée / sortie) ; &eau=on / &eau=off (Siri : « je prends ma douche » / « j'ai fini ») ; &eau=1 = bascule
// ======================================================================================
const DCH_COLORS = ["#0a5f8a","#e8553a","#18a7b5","#8e5bd6","#e0a100","#2f9e5b","#d6457f","#556270"];
const DCH_DEF = { flow: 10, deduct: 3, cost: 0.01, members: [] };
const DCH_MAX = 5000;
const dchSlug = s => (s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "membre").slice(0, 24);
const dchHeure = t => new Intl.DateTimeFormat("fr-FR", { timeZone: TZ, hour: "2-digit", minute: "2-digit" }).format(new Date(t)).replace(":", " h ");
const dchEuros = e => e.toLocaleString("fr-FR", { style: "currency", currency: "EUR" });
const dchTxt = (s, status) => new Response(s, { status: status || 200, headers: Object.assign({ "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" }, CORS) });
async function dchGet(env, k, def){ const v = await env.WOUAF.get("dch:" + k, "json"); return v == null ? def : v; }
const dchPut = (env, k, v) => env.WOUAF.put("dch:" + k, JSON.stringify(v));
async function dchState(env){
  const [cfg, act, sess] = await Promise.all([dchGet(env, "cfg", null), dchGet(env, "act", {}), dchGet(env, "sess", [])]);
  return { cfg, act, sess };
}
function dchEau(a, c, now){
  const end = a.end || now;
  if (a.noShower) return { ms: 0, l: 0, mode: "aucune" };
  let w = a.waterMs || 0; if (a.waterStart) w += end - a.waterStart;
  if (w > 0 || a.measured) return { ms: w, l: w / 60000 * c.flow, mode: "mesurée" };
  const ms = Math.max(0, (end - a.start) - c.deduct * 60000);
  return { ms, l: ms / 60000 * c.flow, mode: "estimée" };
}
function dchClean(s){
  if (!s || typeof s !== "object") return null;
  const n = v => (typeof v === "number" && isFinite(v) ? v : 0);
  const id = String(s.id || "").slice(0, 40);
  if (!/^[A-Za-z0-9_-]+$/.test(id)) return null;
  return { id, who: String(s.who || "").slice(0, 40), name: String(s.name || "").slice(0, 40), start: n(s.start), end: n(s.end),
    bathMs: n(s.bathMs), waterMs: n(s.waterMs), mode: String(s.mode || "").slice(0, 12), liters: n(s.liters), cost: n(s.cost), demo: !!s.demo, cuts: n(s.cuts) };
}
async function dchApply(env, o){
  if (!o || typeof o !== "object") return;
  if (o.op === "setCfg" && o.cfg && typeof o.cfg === "object" && JSON.stringify(o.cfg).length < 20000) return dchPut(env, "cfg", o.cfg);
  if (o.op === "setAct"){
    const a = await dchGet(env, "act", {}), mid = String(o.mid || "").slice(0, 40); if (!mid) return;
    if (o.a && typeof o.a === "object") a[mid] = o.a; else delete a[mid];
    return dchPut(env, "act", a);
  }
  if (o.op === "add" || o.op === "addMany"){
    const list = (Array.isArray(o.list) ? o.list : [o.s]).map(dchClean).filter(Boolean).slice(0, 500);
    const sess = await dchGet(env, "sess", []), ids = new Set(sess.map(s => s.id));
    for (const s of list) if (!ids.has(s.id)) sess.push(s);
    sess.sort((a, b) => a.start - b.start);
    return dchPut(env, "sess", sess.slice(-DCH_MAX));
  }
  if (o.op === "merge"){   // l'iPhone « from » appartient à « to » : on relie et on regroupe
    const cfg = await dchGet(env, "cfg", null); if (!cfg || !Array.isArray(cfg.members)) return;
    const f = cfg.members.find(x => x.id === o.from), t = cfg.members.find(x => x.id === o.to);
    if (!f || !t || f === t) return;
    if (f.dev) t.dev = f.dev;
    cfg.members = cfg.members.filter(x => x !== f);
    const sess = await dchGet(env, "sess", []);
    for (const s of sess) if (s.who === f.id){ s.who = t.id; s.name = t.name; }
    const act = await dchGet(env, "act", {});
    if (act[f.id]){ if (!act[t.id]) act[t.id] = act[f.id]; delete act[f.id]; }
    await dchPut(env, "cfg", cfg); await dchPut(env, "sess", sess); return dchPut(env, "act", act);
  }
  if (o.op === "del" || o.op === "delMany"){
    const ids = new Set((Array.isArray(o.ids) ? o.ids : [o.id]).map(String));
    const sess = await dchGet(env, "sess", []);
    return dchPut(env, "sess", sess.filter(s => !ids.has(s.id)));
  }
}
// « iPhone de Léa » / « Léa's iPhone » → « Léa » (le raccourci envoie le nom de l'appareil : même raccourci pour toute la famille)
function dchDevName(d){
  const s = String(d || "").trim();
  const t = s.replace(/^(l['’]\s*)?(iphone|ipad)\s+(de\s+|d['’]\s*)/i, "").replace(/['’]s\s+(iphone|ipad)\b.*$/i, "").trim();
  return (t || s).slice(0, 30);
}
// Petites phrases fun et écolo (le résumé de la notification)
const DCH_HI = ["Chrono lancé, l'eau compte sur toi 💧", "Mode éco activé 🌱", "La planète te regarde… gentiment 🌍", "Prêt pour un record de rapidité ? ⏱️", "Chaque minute compte : 1 min = ~10 L 💧"];
const DCH_TIPS = ["Couper l'eau pendant le savon = jusqu'à 20 L de gagnés.", "Une douche de 5 min, c'est environ 50 L.", "Un pommeau éco divise la conso par deux.", "Un bain, c'est 150 à 200 L : 3 douches courtes !", "Une chanson = une douche parfaite (3–4 min) 🎵", "Moins d'eau chaude, c'est aussi moins d'énergie pour la chauffer."];
const dchPick = a => a[Math.floor(Math.random() * a.length)];
function dchFun(l, cfg){
  const o = (cfg && cfg.orange) || 50, r = (cfg && cfg.red) || 80;
  if (l <= 0) return "Pas d'eau, pas de souci 🌱";
  if (l < o * 0.8) return "🌱 Champion éco ! La planète dit merci.";
  if (l < o) return "🌍 Bien joué, douche raisonnable.";
  if (l < r) return `🔶 Ça commence à faire : ${Math.round(l / 1.5)} bouteilles d'eau.`;
  return `🔴 Grosse douche : ${(l / 150).toLocaleString("fr-FR", { maximumFractionDigits: 1 })} baignoire. Demain, on vise 2 min de moins ?`;
}
// Push au superviseur via ntfy.sh (canal choisi dans l'appli : cfg.ntfy = { topic, mode: "off"|"all"|"over", start })
async function dchPush(cfg, title, body, prio){
  const n = cfg && cfg.ntfy; if (!n || !n.topic || n.mode === "off" || !/^[A-Za-z0-9_-]{6,64}$/.test(n.topic)) return;
  try { await fetch("https://ntfy.sh/" + n.topic, { method: "POST", headers: { Title: title.replace(/[^\x20-\x7E]/g, ""), Priority: prio || "default", Tags: "shower" }, body }); } catch (e) {}
}
async function dchBadge(env, qui, eauP, dev){
  const eau = eauP === "1" || eauP === "on" || eauP === "off";
  const now = Date.now();
  dev = String(dev || "").trim().slice(0, 60);
  const nom = String(qui || "").trim().slice(0, 30) || (dev ? dchDevName(dev) : "");
  if (!nom) return "Il manque le prénom ou le nom de l'iPhone dans le lien.";
  const cfg = Object.assign({}, DCH_DEF, (await dchGet(env, "cfg", null)) || {});
  cfg.members = (cfg.members || []).map(x => Object.assign({}, x));
  let m = (dev && !qui && cfg.members.find(x => x.dev === dev))
    || cfg.members.find(x => x.id === dchSlug(nom) || String(x.name).toLowerCase() === nom.toLowerCase());
  let changed = false;
  if (!m){
    let id = dchSlug(nom), k = 2; while (cfg.members.some(x => x.id === id)) id = dchSlug(nom) + "-" + k++;
    m = { id, name: nom, color: DCH_COLORS[cfg.members.length % DCH_COLORS.length] };
    if (dev && !qui){ m.auto = true; m.at = now; }   // iPhone inconnu : l'appli ouverte juste après le relie à son prénom
    cfg.members.push(m); changed = true;
  }
  if (dev && !qui && m.dev !== dev){ m.dev = dev; changed = true; }
  if (changed) await dchPut(env, "cfg", cfg);
  const act = await dchGet(env, "act", {}), a = act[m.id];
  if (!a){
    if (eauP === "off") return `Tu n'étais pas noté dans la salle de bain, ${m.name}. Rien à arrêter.`;
    act[m.id] = { start: now, waterStart: eau ? now : null, waterMs: 0, measured: !!eau, noShower: false };
    await dchPut(env, "act", act);
    if (cfg.ntfy && cfg.ntfy.start) await dchPush(cfg, "Douche", `🚿 ${m.name} entre dans la salle de bain (${dchHeure(now)}).`, "low");
    if (m.auto && now - (m.at || 0) < 60000) return `👋 Nouvel iPhone ! Ouvre l'appli Suivi Douches maintenant, une seule fois : elle saura que c'est toi. 🚿 Chrono lancé, rebadge en sortant.`;
    return eau ? `🚿 Bonne douche, ${m.name} ! ${dchPick(DCH_HI)}` : `🚿 C'est parti, ${m.name} ! ${dchPick(DCH_HI)} Rebadge en sortant.`;
  }
  if (eau){
    if (eauP === "on" && a.waterStart) return `L'eau tourne déjà, ${m.name} 👍`;
    if (eauP === "off" && !a.waterStart) return a.measured ? `L'eau est déjà coupée, ${m.name} 👍` : `L'eau n'était pas notée comme ouverte, ${m.name}.`;
    if (a.waterStart){
      if (eauP !== "off" && now - a.waterStart < 10000) return `Déjà noté, ${m.name} 👍`;
      act[m.id] = Object.assign({}, a, { waterStart: null, waterMs: (a.waterMs || 0) + now - a.waterStart, cuts: (a.cuts || 0) + 1 });
      await dchPut(env, "act", act);
      return `💧 Eau coupée : ${Math.round((act[m.id].waterMs) / 60000)} min sous l'eau, environ ${Math.round(dchEau(act[m.id], cfg, now).l)} L. 🌱 Chaque coupure compte ! Rebadge la porte en sortant.`;
    }
    const again = (a.waterMs || 0) > 0;
    act[m.id] = Object.assign({}, a, { waterStart: now, measured: true, noShower: false });
    await dchPut(env, "act", act);
    return again ? `🚿 Eau remise, ${m.name} ! Le chrono repart (déjà ${Math.round(dchEau(a, cfg, now).l)} L).` : `🚿 Bonne douche, ${m.name} ! ${dchPick(DCH_HI)}`;
  }
  if (now - a.start < 20000) return `Déjà noté, ${m.name} 👍 Rebadge en sortant.`;
  const w = dchEau(Object.assign({}, a, { end: now }), cfg, now);
  const l = Math.round(w.l * 10) / 10, cost = Math.round(w.l * cfg.cost * 100) / 100;
  const cuts = a.waterStart ? (a.cuts || 0) : Math.max(0, (a.cuts || 0) - 1);
  const s = { id: "s" + now.toString(36) + Math.random().toString(36).slice(2, 6), who: m.id, name: m.name, start: a.start, end: now,
    bathMs: now - a.start, waterMs: Math.round(w.ms), mode: w.mode, liters: l, cost, demo: false, cuts };
  const sess = await dchGet(env, "sess", []);
  const avant = sess.filter(x => x.who === m.id && x.liters > 0 && !x.demo);
  sess.push(s); await dchPut(env, "sess", sess.slice(-DCH_MAX));
  delete act[m.id]; await dchPut(env, "act", act);
  let msg = `✅ Fini, ${m.name} ! ${Math.round(s.bathMs / 60000)} min dans la salle de bain, environ ${Math.round(l)} L d'eau chaude (${dchEuros(cost)}). ${dchFun(l, cfg)}`;
  if (avant.length >= 3 && l > 0){
    const moy = avant.reduce((t, x) => t + x.liters, 0) / avant.length;
    msg += l <= moy * 0.9 ? ` 👏 ${Math.round(moy - l)} L économisés par rapport à ta moyenne !` : l >= moy * 1.1 ? ` Un peu plus que ta moyenne (${Math.round(moy)} L).` : ` Pile dans ta moyenne.`;
  }
  const red = (cfg.red || 80), over = l >= red;
  if (cfg.ntfy && (cfg.ntfy.mode === "all" || (cfg.ntfy.mode === "over" && over)))
    await dchPush(cfg, over ? "Douche longue" : "Douche finie", `${over ? "🔴" : "✅"} ${m.name} : ${Math.round(s.bathMs / 60000)} min, ~${Math.round(l)} L (${dchEuros(cost)})${cuts ? `, eau coupée ${cuts}×` : ""}.`, over ? "high" : "default");
  if (cuts > 0) msg += ` 🌱 Tu as coupé l'eau ${cuts === 1 ? "une fois" : cuts + " fois"} pendant la douche : bravo !`;
  return msg + " 💡 " + dchPick(DCH_TIPS);
}
async function douches(req, env, path){
  const url = new URL(req.url);
  try {
    if (path === "/douches/badge") return dchTxt(await dchBadge(env, url.searchParams.get("qui"), url.searchParams.get("eau") || "", url.searchParams.get("dev")));
    if (path !== "/douches") return json({ error: "route" }, 404);
    // 🔑 historique, réglages, effacer : seulement avec la clé de la maison (= la « clé familiale » des Réglages de l'appli Douches) ; le badge reste libre
    if (req.method === "GET") return cleOk(req, env) ? json(await dchState(env)) : noCle();
    if (req.method === "POST"){
      const t = await req.text(); if (t.length > 400000) return json({ error: "trop_gros" }, 413);
      const b = JSON.parse(t); if (!cleOk(req, env, b && b.k)) return noCle();
      await dchApply(env, b && b.op);
      return json(await dchState(env));
    }
    return json({ error: "methode" }, 405);
  } catch (e){
    return path === "/douches/badge" ? dchTxt("Oups, le serveur n'a pas pu noter ta douche. Réessaie.", 500) : json({ error: "serveur" }, 500);
  }
}

// ---------- 🌡️ MÉTÉO DE LA MAISON (grand écran 7 pouces, 19/12) ----------
// L'écran envoie les relevés du thermomètre de dehors (Rubicson) une fois par heure : POST /meteo { pts:[[secondes, °C, humidité]] }.
// KV « met » = { last, p:[[s, t×10, h]] toutes les 10 min sur 8 jours, d:[[jour, min, max, somme, n]] (t×10) sur 400 jours } :
// une seule écriture par heure (limite de 1 000 écritures par jour). Ni position, ni prénom.
// GET /meteo.json?r=jour|semaine|mois|annee : la courbe, le relevé du moment et, par Internet (Open-Meteo, gratuit, sans compte),
// le vent, la pluie des 6 prochaines heures et les 3 prochains jours, autour de la maison de la famille (déjà arrondie à ~200 m).
const MET_DAYS = 8, MET_KEEP = 400, MET_GAP = 15 * 60000;
const metDay = ms => { const l = local(ms); return `${l.y}-${String(l.m).padStart(2, "0")}-${String(l.d).padStart(2, "0")}`; };
const JOURS_C = ["dim.", "lun.", "mar.", "mer.", "jeu.", "ven.", "sam."];
const MOIS_C = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
async function metPost(env, b, now){
  const met = (await env.WOUAF.get("met", "json")) || { last: 0, p: [], d: [] };
  if (now - (met.last || 0) < MET_GAP) return { wait: true };
  const nowS = Math.floor(now / 1000);
  const slots = new Map(met.p.map(x => [Math.floor(x[0] / 600), x])), days = new Map(met.d.map(x => [x[0], x]));
  let n = 0;
  for (const q of (Array.isArray(b.pts) ? b.pts : []).slice(0, 36)){
    if (!Array.isArray(q)) continue;
    const s = Math.round(+q[0]), t = +q[1], h = q[2] == null || q[2] === "" ? NaN : Math.round(+q[2]);
    if (!(s > nowS - 6 * 3600 && s < nowS + 300) || !(t > -40 && t < 60)) continue;
    const sl = Math.floor(s / 600);
    if (slots.has(sl)) continue;
    const t10 = Math.round(t * 10);
    slots.set(sl, [s, t10, h >= 0 && h <= 100 ? h : null]); n++;
    const k = metDay(s * 1000), d = days.get(k) || [k, t10, t10, 0, 0];
    d[1] = Math.min(d[1], t10); d[2] = Math.max(d[2], t10); d[3] += t10; d[4]++; days.set(k, d);
  }
  if (!n) return { n: 0 };
  met.p = [...slots.values()].filter(x => x[0] > nowS - MET_DAYS * 86400).sort((a, c) => a[0] - c[0]);
  met.d = [...days.values()].sort((a, c) => a[0] < c[0] ? -1 : 1).slice(-MET_KEEP);
  met.last = now;
  await env.WOUAF.put("met", JSON.stringify(met));
  return { n };
}
// la courbe : v = moyenne, lo / hi = min / max de chaque case ; x = repères sous le graphique [[case, texte]]
function metSerie(met, r, now){
  const nowS = Math.floor(now / 1000), v = [], lo = [], hi = [], x = [];
  const r1 = y => y == null ? null : Math.round(y) / 10;
  if (r === "jour" || r === "semaine"){
    const dt = r === "jour" ? 600 : 3600, n = r === "jour" ? 144 : 168, first = Math.floor(nowS / dt) - n + 1;
    const box = Array.from({ length: n }, () => []);
    for (const p of met.p){ const i = Math.floor(p[0] / dt) - first; if (i >= 0 && i < n) box[i].push(p[1]); }
    box.forEach((a, i) => {
      if (a.length){ v.push(r1(a.reduce((s, y) => s + y, 0) / a.length)); lo.push(r1(Math.min(...a))); hi.push(r1(Math.max(...a))); }
      else { v.push(null); lo.push(null); hi.push(null); }
      const l = local((first + i) * dt * 1000);
      if (r === "jour" && l.min < 10 && l.h % 6 === 0) x.push([i, l.h + " h"]);
      if (r === "semaine" && l.h === 0) x.push([i, JOURS_C[l.dow]]);
    });
    return { r, n, v, lo, hi, x };
  }
  const n = r === "mois" ? 31 : 365, map = new Map(met.d.map(d => [d[0], d]));
  for (let i = n - 1; i >= 0; i--){
    const ms = now - i * 86400000, d = map.get(metDay(ms)), l = local(ms), k = n - 1 - i;
    if (d){ v.push(r1(d[3] / d[4])); lo.push(r1(d[1])); hi.push(r1(d[2])); } else { v.push(null); lo.push(null); hi.push(null); }
    if (r === "mois" && l.dow === 1) x.push([k, l.d + "/" + l.m]);
    if (r === "annee" && l.d === 1) x.push([k, MOIS_C[l.m - 1]]);
  }
  return { r, n, v, lo, hi, x };
}
// vent, pluie et prévisions (Open-Meteo), gardés 30 min par Cloudflare ; null si Internet ne répond pas
async function metExt(env, now){
  try{
    const home = await env.WOUAF.get("home", "json"); if (!home) return null;   // maison pas placée : pas de prévisions (plus de coordonnées dans le code public)
    const u = "https://api.open-meteo.com/v1/forecast?latitude=" + (+home.lat).toFixed(3) + "&longitude=" + (+home.lon).toFixed(3) +
      "&current=temperature_2m,precipitation,weather_code,wind_speed_10m,wind_direction_10m,wind_gusts_10m" +
      "&hourly=precipitation,precipitation_probability&forecast_hours=6" +
      "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max&forecast_days=4&timezone=Europe%2FParis";
    const res = await fetch(u, { cf: { cacheTtl: 1800, cacheEverything: true } });
    if (!res.ok) return null;
    const o = await res.json(), c = o.current || {}, h = o.hourly || {}, d = o.daily || {};
    const days = [];
    for (let i = 1; i < 4 && d.time && i < d.time.length; i++){
      const dt = new Date(d.time[i] + "T12:00:00Z");
      days.push({ j: JOURS_C[dt.getUTCDay()], c: d.weather_code[i], mn: Math.round(d.temperature_2m_min[i]), mx: Math.round(d.temperature_2m_max[i]),
        pl: Math.round((d.precipitation_sum[i] || 0) * 10) / 10, v: Math.round(d.wind_speed_10m_max[i] || 0) });
    }
    return { v: Math.round(c.wind_speed_10m || 0), raf: Math.round(c.wind_gusts_10m || 0), dir: Math.round(c.wind_direction_10m || 0), c: c.weather_code,
      t: c.temperature_2m, pl: (h.precipitation || []).map(y => Math.round((y || 0) * 10) / 10), pp: (h.precipitation_probability || []).map(y => y || 0), j: days };
  }catch(e){ return null; }
}
async function metJson(env, r, now){
  if (!["jour", "semaine", "mois", "annee"].includes(r)) r = "jour";
  const met = (await env.WOUAF.get("met", "json")) || { last: 0, p: [], d: [] };
  const last = met.p[met.p.length - 1], today = met.d.find(d => d[0] === metDay(now));
  const out = { now: last ? { t: last[1] / 10, h: last[2], at: last[0] } : null, jour: today ? { mn: today[1] / 10, mx: today[2] / 10 } : null };
  out.serie = metSerie(met, r, now);
  out.ext = await metExt(env, now);
  return out;
}

// ===================== 📻 RADIO (23/12) =====================
// Passage pour l'appli Radio / Kiwi écoute (dépôt kiwi-ecoute, page https). Les récepteurs publics (KiwiSDR, OpenWebRX) ne parlent
// qu'en « ws:// », et une page https n'a pas le droit de les joindre : le Worker fait suivre le son, sans rien lire ni garder.
// Seulement ces récepteurs, seulement depuis nos pages. Rien de commun avec Wouaf, aucune donnée KV.
const RADIO_FROM = "https://9wsv9ngdft-cmd.github.io";
const RADIO_KIWI = new Set(["f5nkp.freeboxos.fr:8073", "f1ubl.ddns.net:80", "f1jeksdr1.ddns.net:8073", "sdr.mimosys.net:8074", "kiwisdr-mg.dyndns.org:8073",
  "astw.proxy.kiwisdr.com:8073", "nordheide2.proxy.kiwisdr.com:8073", "kiwisdr.ddnss.de:8073", "pi3zvl.proxy.kiwisdr.com:8073", "hb9rlm.ddns.net:8073",
  "wildmountain.ham-radio-op.net:8073", "kiwi.ea2rcf.org:8073", "kiwisdr.g0dub.uk:8073", "argyllsdr.ddns.net:8073", "i1fqh.proxy.kiwisdr.com:8073",
  // récepteurs d'autres pays (23/12)
  "kiwisdr.k3fef.com:8073", "sdr.k1vl.com:8073", "sigmasdr.ddns.net:8073", "sdr.hfunderground.com:8074", "kiwisdr.kfsdr.com:8073", "kiwisdr.kfsdr.com:8076",
  "kr6la.proxy.kiwisdr.com:8073", "jj8ntm.proxy.kiwisdr.com:8073", "ja5fp2.proxy.kiwisdr.com:8073", "sdrsapporo.ddns.net:8073", "jk1lot.ham-radio-op.net:8073",
  "sdr.ironstonerange.com:8075", "kiwisdr.areg.org.au:8074", "22545.proxy.kiwisdr.com:8073", "barossa.servebeer.com:8073", "sdr.rogerh.co.nz:8073",
  "zl2p-3.proxy.kiwisdr.com:8073", "kiwisdr.owdjim.gen.nz:8073", "zl2aiu.proxy.kiwisdr.com:8073", "zr6aic.giga.co.za:8073", "kiwisdr.r7d.xyz:8073",
  "lu4aa.proxy.kiwisdr.com:8073", "ce4ktm.proxy.kiwisdr.com:8073", "vu2cpl.ddns.net:8073", "mauisdr.wsprdaemon.org:8073", "ea8bfk.ddns.net:8075"]);
const RADIO_OWRX = new Set(["f1ubl.ddns.net:8073", "f5nkp.freeboxos.fr:8173"]);
const RADIO_CORS = { "Access-Control-Allow-Origin": RADIO_FROM, "Vary": "Origin", "Cache-Control": "no-store" };
const radioTxt = (t, status, type) => new Response(t, { status: status || 200, headers: Object.assign({ "Content-Type": type || "text/plain; charset=utf-8" }, RADIO_CORS) });
const radioGet = (u, ms, cf) => fetch(u, Object.assign({ signal: AbortSignal.timeout(ms), headers: { "User-Agent": "radio-perso" } }, cf ? { cf } : {}));
async function radio(req, path){
  if (req.headers.get("Origin") !== RADIO_FROM) return radioTxt("non", 403);
  if (req.method !== "GET") return radioTxt("non", 405);
  const q = new URL(req.url).searchParams, h = q.get("h") || "", kiwi = RADIO_KIWI.has(h), ow = RADIO_OWRX.has(h);
  try{
    // avions autour de Paris : la page essaie d'abord en direct, ceci sert si le navigateur refuse
    if (path === "/radio/avions"){
      for (const u of ["https://api.airplanes.live/v2/point/48.82/2.27/35", "https://api.adsb.lol/v2/point/48.82/2.27/35"]){
        try{ const r = await radioGet(u, 5000, { cacheTtl: 4, cacheEverything: true }); if (r.ok) return radioTxt(await r.text(), 200, "application/json"); }catch(e){}
      }
      return radioTxt("indisponible", 502);
    }
    if (!kiwi && !ow) return radioTxt("récepteur inconnu", 403);
    // place libre ? + (KiwiSDR) l'identifiant donné par le récepteur, qui relie le son et l'image de la bande
    if (path === "/radio/etat"){
      const r = await radioGet(`http://${h}/${ow ? "status.json" : "status"}`, 4000);
      if (!r.ok) return radioTxt("arrêté", 502);
      let t = await r.text();
      if (kiwi){ try{ const m = /"ts"\s*:\s*(\d{1,19})/.exec(await (await radioGet(`http://${h}/VER`, 3000)).text()); if (m) t += `\nts=${m[1]}\n`; }catch(e){} }
      return radioTxt(t.slice(0, 20000));
    }
    if (path === "/radio/ws"){
      if ((req.headers.get("Upgrade") || "").toLowerCase() !== "websocket") return radioTxt("websocket attendu", 426);
      const t = q.get("t") || "", s = { son: "SND", bande: "W/F" }[q.get("s")];
      if (kiwi && (!/^\d{1,19}$/.test(t) || !s)) return radioTxt("?", 400);
      const r = await fetch(`http://${h}/${ow ? "ws/" : t + "/" + s}`, { headers: { Upgrade: "websocket" } });
      if (!r.webSocket) return radioTxt("refusé", 502);
      return new Response(null, { status: 101, webSocket: r.webSocket });   // les deux bouts sont reliés : le Worker ne calcule plus rien
    }
  }catch(e){ return radioTxt("pas de réponse", 502); }
  return radioTxt("?", 404);
}

// ===================== ☕ BRIEF DU MATIN (26/12) =====================
// GET /brief.json : le Briefing Matinal (dépôt briefing-matinal) préparé pour l'écran Waveshare 7 pouces : textes courts déjà mis en forme.
// Rien de personnel, rien de commun avec Wouaf. Le brief tient dans l'entrée KV « brief », refaite au plus toutes les 10 min. Une source en panne = null, le reste s'affiche.
const BRIEF_TTL = 600000, BRIEF_SITE = "https://9wsv9ngdft-cmd.github.io/briefing-matinal/";
const BRIEF_POS = "latitude=48.8245&longitude=2.2734";   // Issy, la ville par défaut du briefing (déjà publique)
const BRIEF_RSS = [["franceinfo", "https://www.franceinfo.fr/titres.rss"], ["France 24", "https://www.france24.com/fr/rss"], ["RFI", "https://www.rfi.fr/fr/rss"],
  ["Vert", "https://vert.eco/feed/"], ["Reporterre", "https://reporterre.net/spip.php?page=backend-simple"], ["Le Monde Planète", "https://www.lemonde.fr/planete/rss_full.xml"], ["Bon Pote", "https://bonpote.com/feed/"]];
const BRIEF_ENT = { amp:"&", lt:"<", gt:">", quot:'"', apos:"'", nbsp:" ", laquo:"«", raquo:"»", rsquo:"’", lsquo:"‘", ldquo:"“", rdquo:"”", hellip:"…", ndash:"–", mdash:"—", eacute:"é", egrave:"è", ecirc:"ê", agrave:"à", acirc:"â", ccedil:"ç", ocirc:"ô", ucirc:"û", ugrave:"ù", icirc:"î", iuml:"ï", euml:"ë", oelig:"œ", euro:"€", deg:"°" };
// texte simple, seulement avec des lettres que la police de l'écran sait dessiner
function briefTxt(s, max){
  const ent = t => t.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => {
    if (e[0] !== "#") return BRIEF_ENT[e] || BRIEF_ENT[e.toLowerCase()] || m;
    const n = /^#x/i.test(e) ? parseInt(e.slice(2), 16) : +e.slice(1); return n > 0 && n < 0x110000 ? String.fromCodePoint(n) : ""; });
  let t = ent(ent(String(s || "").replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1"))).replace(/<\/?[a-z!][^>]*>/gi, " ");
  t = t.normalize("NFC").replace(/[\s\u00a0\u2000-\u200a\u202f]+/g, " ").replace(/[\u2010\u2011\u2212]/g, "-");
  t = [...t].map(c => /[\x20-\x7e\u00a1-\u00ff\u0152\u0153\u0178\u2013\u2014\u2018\u2019\u201c\u201d\u2026\u20ac]/.test(c) ? c : c.normalize("NFD").replace(/[^\x20-\x7e]/g, "")).join("").replace(/ +/g, " ").trim();
  if (t.length <= max) return t;
  const c = t.slice(0, max - 1), i = c.lastIndexOf(" ");
  return c.slice(0, i > max * 0.6 ? i : c.length).replace(/[ ,;:.–-]+$/, "") + "…";
}
function briefRss(xml, src, now){
  const out = [], re = /<(item|entry)[\s>][\s\S]*?<\/\1>/g; let m;
  while (out.length < 3 && (m = re.exec(xml))){
    const tag = n => { const x = m[0].match(new RegExp("<" + n + "(?:\\s[^>]*)?>([\\s\\S]*?)</" + n + ">")); return x ? x[1] : ""; };
    const t = briefTxt(tag("title"), 170), at = Date.parse(briefTxt(tag("pubDate") || tag("published") || tag("updated") || tag("dc:date"), 60));
    if (t && at > now - 3 * 86400000) out.push({ s: src, t, r: briefTxt(tag("description") || tag("summary"), 230), at: Math.min(at, now) });
  }
  return out;
}
async function briefGet(u, kind){
  try{
    const r = await fetch(u, { signal: AbortSignal.timeout(7000), headers: { "User-Agent": "BriefingMatinal/1.0" }, cf: { cacheTtl: 600, cacheEverything: true } });
    return r.ok ? await r[kind || "json"]() : null;
  }catch(e){ return null; }
}
const briefDays = (iso, today) => Math.round((Date.parse(iso + "T00:00:00Z") - Date.parse(today + "T00:00:00Z")) / 86400000);
const briefIn = n => n <= 0 ? "aujourd'hui" : n === 1 ? "demain" : "dans " + n + " jours";
function briefWx(o){
  if (!o || !o.current || !o.hourly) return null;
  const c = o.current, h = o.hourly, d = o.daily || {}, f = Math.round(c.apparent_temperature), hrs = [];
  for (let i = 0; i < 6 && i < h.time.length; i++) hrs.push({ h: +h.time[i].slice(11, 13), t: Math.round(h.temperature_2m[i]), p: Math.round(h.precipitation_probability[i] || 0), c: h.weather_code[i], n: h.is_day && !h.is_day[i] ? 1 : 0 });
  let tip = f <= 5 ? "Grand froid : manteau, écharpe et bonnet." : f <= 11 ? "Frais : manteau ou doudoune." : f <= 16 ? "Doux-frais : veste légère ou pull." : f <= 22 ? "Agréable : tenue légère." : "Chaud : vêtements légers et gourde.";
  const wet = hrs.find(x => x.p >= 55);
  if (wet) tip += " Parapluie utile vers " + wet.h + " h."; else if (c.wind_speed_10m >= 30) tip += " Vent sensible.";
  return { t: Math.round(c.temperature_2m), f, c: c.weather_code, n: c.is_day ? 0 : 1, v: Math.round(c.wind_speed_10m), mn: Math.round((d.temperature_2m_min || [])[0]), mx: Math.round((d.temperature_2m_max || [])[0]),
    up: ((d.sunrise || [])[0] || "").slice(11, 16), dn: ((d.sunset || [])[0] || "").slice(11, 16), h: hrs, tip };
}
// pastilles : { k: titre, v: texte, s: 0 normal / 1 attention / 2 alerte }
function briefAir(o){
  const a = o && o.current && o.current.european_aqi; if (a == null) return null;
  return { k: "Air", v: a > 80 ? "Mauvais" : a > 60 ? "Médiocre" : a > 40 ? "Moyen" : a > 20 ? "Correct" : "Bon", s: a > 80 ? 2 : a > 40 ? 1 : 0 };
}
const BRIEF_POL = [["birch_pollen", "Bouleau", 10, 50, 200], ["alder_pollen", "Aulne", 10, 50, 200], ["grass_pollen", "Graminées", 5, 30, 100], ["mugwort_pollen", "Armoise", 5, 20, 50], ["ragweed_pollen", "Ambroisie", 3, 10, 30], ["olive_pollen", "Olivier", 10, 50, 200]];
function briefPollen(o){
  if (!o || !o.hourly) return null;
  let best = null, seen = false;
  for (const [k, n, ...th] of BRIEF_POL){
    const v = (o.hourly[k] || []).filter(x => typeof x === "number"); if (!v.length) continue; seen = true;
    const mx = Math.max(...v), l = mx < 1 ? 0 : 1 + th.filter(x => mx >= x).length;
    if (!best || l > best.l) best = { n, l };
  }
  if (!seen) return null;
  return { k: "Pollens", v: best.l ? best.n + (best.l >= 3 ? " (fort)" : best.l === 2 ? " (moyen)" : " (faible)") : "Aucun", s: best.l >= 3 ? 2 : best.l === 2 ? 1 : 0 };
}
function briefSeine(o){
  const p = ((o && o.data) || []).filter(x => typeof x.resultat_obs === "number").sort((a, b) => Date.parse(a.date_obs) - Date.parse(b.date_obs)); if (!p.length) return null;
  const last = p[p.length - 1].resultat_obs / 1000, d = last - p[Math.max(0, p.length - 18)].resultat_obs / 1000;
  return { k: "Seine", v: last.toFixed(2).replace(".", ",") + " m " + (d >= 0.05 ? "(monte)" : d <= -0.05 ? "(baisse)" : "(stable)"), s: last >= 4.3 ? 2 : last >= 3.2 || d >= 0.25 ? 1 : 0 };
}
function briefVac(o, today){   // les dates de l'Éducation nationale sont des minuits de Paris écrits en UTC (22 h ou 23 h la veille)
  const day = s => isoDay(Date.parse(s) + 6 * 3600000), l = ((o && o.results) || []).filter(x => x.start_date && x.end_date).map(x => ({ a: day(x.start_date), b: day(x.end_date) })).filter(x => x.b > today).sort((x, y) => x.a.localeCompare(y.a));
  if (!l.length) return null;
  return { k: "Vacances", v: l[0].a <= today ? "encore " + briefDays(l[0].b, today) + " j" : briefIn(briefDays(l[0].a, today)), s: 0 };
}
async function briefMake(now){
  const l = local(now), z = n => String(n).padStart(2, "0"), today = l.y + "-" + z(l.m) + "-" + z(l.d);
  const vacQ = "https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-calendrier-scolaire/records?where=" + encodeURIComponent('zones="Zone C" AND location="Paris" AND end_date>="' + today + '"') + "&order_by=" + encodeURIComponent("start_date ASC") + "&limit=5";
  const [wx, air, seine, vac, f1, f2, hist, saints, cult, ...rss] = await Promise.all([
    briefGet("https://api.open-meteo.com/v1/forecast?" + BRIEF_POS + "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day&hourly=temperature_2m,precipitation_probability,weather_code,is_day&forecast_hours=6&daily=sunrise,sunset,temperature_2m_max,temperature_2m_min&timezone=Europe%2FParis&forecast_days=2"),
    briefGet("https://air-quality-api.open-meteo.com/v1/air-quality?" + BRIEF_POS + "&current=european_aqi&hourly=" + BRIEF_POL.map(p => p[0]).join(",") + "&timezone=Europe%2FParis&forecast_days=1"),
    briefGet("https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr?code_entite=F700000103&grandeur_hydro=H&size=96"),
    briefGet(vacQ),
    briefGet("https://calendrier.api.gouv.fr/jours-feries/metropole/" + l.y + ".json"),
    briefGet("https://calendrier.api.gouv.fr/jours-feries/metropole/" + (l.y + 1) + ".json"),
    briefGet("https://fr.wikipedia.org/api/rest_v1/feed/onthisday/selected/" + z(l.m) + "/" + z(l.d)),
    briefGet(BRIEF_SITE + "js/saints.js", "text"),
    briefGet(BRIEF_SITE + "js/culture-data.js", "text"),
    ...BRIEF_RSS.map(f => briefGet(f[1], "text"))]);
  let news = rss.flatMap((x, i) => x ? briefRss(x, BRIEF_RSS[i][0], now) : []).sort((a, b) => b.at - a.at).slice(0, 12);
  if (!news.length){   // aucun journal ne répond : les derniers titres rangés par le briefing lui-même (sans heure)
    const o = await briefGet(BRIEF_SITE + "data/feeds.json");
    news = ((o && o.items) || []).slice(0, 12).map(x => ({ s: briefTxt(x.source, 24), t: briefTxt(x.title, 170), r: briefTxt(x.summary, 230), at: 0 }));
  }
  const fer = Object.entries(Object.assign({}, f1, f2)).filter(x => x[0] >= today).sort((a, b) => a[0].localeCompare(b[0]))[0];
  const ev = ((hist && hist.selected) || []).filter(e => e.year && e.text && e.text.length <= 170)[0];
  const st = saints && saints.match(new RegExp('"' + z(l.m) + "-" + z(l.d) + '":\\s*"([^"]+)"'));
  return { v: 1, at: Math.round(now / 1000), saint: st ? briefTxt(st[1], 40) : "", wx: briefWx(wx),
    pills: [briefSeine(seine), briefAir(air), briefPollen(air), briefVac(vac, today), fer ? { k: briefTxt(fer[1], 22), v: briefIn(briefDays(fer[0], today)), s: 0 } : null].filter(Boolean),
    news: news.map(n => ({ s: n.s, t: n.t, r: n.r === n.t ? "" : n.r, at: Math.round(n.at / 1000) })),
    day: ev ? { y: String(ev.year), t: briefTxt(ev.text, 170) } : null,
    hist: ((hist && hist.selected) || []).filter(e => e.year && e.text).slice(0, 3).map(e => ({ y: String(e.year), t: briefTxt(e.text, 210).replace(/^./, c => c.toUpperCase()) })),
    ...briefCulture(cult, l) };
}
// mot rare et énigme du jour : les mêmes que sur la page du briefing (js/culture-data.js, tirage par numéro du jour dans l'année)
function briefCulture(src, l){
  const day = Math.round((Date.UTC(l.y, l.m - 1, l.d) - Date.UTC(l.y, 0, 0)) / 86400000), str = '"((?:[^"\\\\]|\\\\.)*)"';
  const all = keys => [...String(src || "").matchAll(new RegExp(keys.map(k => k + ":\\s*" + str).join(",\\s*"), "g"))].map(m => m.slice(1).map(x => JSON.parse('"' + x + '"')));
  const w = all(["word", "pos", "definition", "example"]), q = all(["question", "answer"]), a = w[day % w.length], b = q[day % q.length];
  return { word: a ? { w: briefTxt(a[0], 30), p: briefTxt(a[1], 30), d: briefTxt(a[2], 170), e: briefTxt(a[3], 150) } : null, quiz: b ? { q: briefTxt(b[0], 190), a: briefTxt(b[1], 70) } : null };
}
// ✈️ GET /brief/avions.json : les avions en vol les plus proches d'Issy (8 au plus), demandés par l'écran seulement quand sa page « Avions » est ouverte. Rien n'est gardé.
const BRIEF_CIE = { AFR:"Air France", TVF:"Transavia", TRA:"Transavia", HOP:"Air France Hop", EZY:"easyJet", EJU:"easyJet", EZS:"easyJet", RYR:"Ryanair", VLG:"Vueling", BAW:"British Airways", DLH:"Lufthansa", KLM:"KLM", IBE:"Iberia", IBS:"Iberia Express", TAP:"TAP Portugal", SWR:"Swiss", ITY:"ITA Airways", UAE:"Emirates", QTR:"Qatar Airways", ETD:"Etihad", THY:"Turkish Airlines", PGT:"Pegasus", RAM:"Royal Air Maroc", DAH:"Air Algérie", TAR:"Tunisair", DAL:"Delta", UAL:"United", AAL:"American Airlines", ACA:"Air Canada", TSC:"Air Transat", FDX:"FedEx", FPO:"La Poste", UPS:"UPS", DHK:"DHL", BCS:"DHL", SAS:"SAS", FIN:"Finnair", LOT:"LOT", AEE:"Aegean", EIN:"Aer Lingus", WZZ:"Wizz Air", WMT:"Wizz Air", CRL:"Corsair", FBU:"French bee", CCM:"Air Corsica", NJE:"NetJets", SAMU:"Samu", FAF:"Armée de l'air", CTM:"Armée de l'air", CFC:"Armée canadienne" };
const BRIEF_VENTS = ["au nord", "au nord-est", "à l'est", "au sud-est", "au sud", "au sud-ouest", "à l'ouest", "au nord-ouest"];
function briefAvions(o){
  const la = 48.8245, lo = 2.2734, k = Math.cos(la * Math.PI / 180), out = [];
  for (const a of (o && o.ac) || []){
    if (typeof a.lat !== "number" || typeof a.lon !== "number" || a.alt_baro === "ground" || (a.seen_pos || 0) > 60) continue;
    const x = (a.lon - lo) * 111.32 * k, y = (a.lat - la) * 111.32, d = Math.hypot(x, y), b = (Math.atan2(x, y) * 180 / Math.PI + 360) % 360, f = briefTxt(a.flight, 10), alt = +a.alt_baro || +a.alt_geom || 0;
    if (d > 60) continue;
    out.push({ f: f || briefTxt(a.r, 10) || "?", c: BRIEF_CIE[f.slice(0, 3)] || "", t: briefTxt(a.t, 6), a: Math.round(alt * 0.03048) * 10, v: Math.round((a.gs || 0) * 1.852), d: Math.round(d * 10) / 10, x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10,
      o: BRIEF_VENTS[Math.round(b / 45) % 8], m: (a.baro_rate || 0) > 400 ? 1 : (a.baro_rate || 0) < -400 ? -1 : 0 });
  }
  out.sort((p, q) => p.d - q.d);
  return { n: out.length, ac: out.slice(0, 8) };
}
async function briefCiel(){
  for (const u of ["https://api.airplanes.live/v2/point/48.82/2.27/33", "https://api.adsb.lol/v2/point/48.82/2.27/33"]){
    try{ const r = await fetch(u, { signal: AbortSignal.timeout(5000), headers: { "User-Agent": "BriefingMatinal/1.0" }, cf: { cacheTtl: 10, cacheEverything: true } }); if (r.ok) return json(briefAvions(await r.json())); }catch(e){}
  }
  return json({ error: "indisponible" }, 502);
}
async function briefJson(env, now){
  const c = await env.WOUAF.get("brief", "json");
  if (c && now - c.at * 1000 < BRIEF_TTL) return c;
  const b = await briefMake(now);
  if (!b.news.length && !b.wx) return c || b;   // tout est en panne : on garde l'ancien (son heure « at » reste affichée) et on réessaie à l'appel suivant
  await env.WOUAF.put("brief", JSON.stringify(b));
  return b;
}

// 🚌 GET /brief/bus.json : prochains TUVIM aux deux arrêts d'Eric, vers Mairie d'Issy. Horaires : data/bus.json du briefing (scripts/update_bus.py, refait chaque jour) ;
// temps réel : flux public de Zenbus (GTFS-RT, protobuf lu à la main, seulement les champs utiles). Sans temps réel, l'heure prévue (r = 0).
const BRIEF_ZEN = "https://zenbus.net/gtfs/rt/poll.proto?dataset=gpso-rt";
function pbFields(b){   // [numéro, valeur] : nombre, ou octets pour un champ imbriqué
  const out = []; let i = 0;
  const v = () => { let r = 0, lo = 0, k = 0, c; do { c = b[i++]; if (c === undefined || k > 9) throw new Error("protobuf"); r += (c & 127) * 128 ** k; if (k < 5) lo |= (c & 127) << (7 * k); k++; } while (c > 127); return k === 10 ? lo : r; };   // 10 octets = nombre négatif (bus en avance)
  while (i < b.length){
    const k = v(), w = k & 7; let x = null;
    if (w === 0) x = v(); else if (w === 2){ const n = v(); x = b.subarray(i, i + n); i += n; } else if (w === 5) i += 4; else if (w === 1) i += 8; else throw new Error("protobuf");
    out.push([Math.floor(k / 8), x]);
  }
  return out;
}
function busLive(buf){   // { <course>|<AAAAMMJJ> : { off, stu: [{ q, s, d (retard, s), t (heure, s) }] } }
  const txt = x => new TextDecoder().decode(x), get = (f, n) => { const x = f.find(y => y[0] === n); return x ? x[1] : null; }, out = {};
  for (const [n, e] of pbFields(buf)){
    if (n !== 2) continue;
    const tu = get(pbFields(e), 3); if (!tu) continue;
    const f = pbFields(tu), tr = pbFields(get(f, 1) || new Uint8Array()), id = get(tr, 1); if (!id) continue;
    const stu = f.filter(x => x[0] === 2).map(x => { const u = pbFields(x[1]), ev = get(u, 3) || get(u, 2), g = ev ? pbFields(ev) : [], d = get(g, 1), s = get(u, 4);
      return { q: get(u, 1), s: s ? txt(s) : "", d, t: get(g, 2), skip: get(u, 5) === 1 }; });
    out[txt(id) + "|" + (get(tr, 3) ? txt(get(tr, 3)) : "")] = { off: get(tr, 4) === 3, stu };
  }
  return out;
}
const parisMs = (y, m, d, min) => { const g = Date.UTC(y, m - 1, d, 0, min), l = local(g); return g - (Date.UTC(l.y, l.m - 1, l.d, l.h, l.min) - g); };
function busNext(b, live, now){
  const hhmm = t => { const l = local(t); return l.h + " h " + String(l.min).padStart(2, "0"); }, J = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"], l0 = local(now);
  return b.stops.map(st => {
    const p = [];
    for (let k = 0; k < 8 && p.length < 4; k++){   // aujourd'hui, puis le premier jour où il roule
      const u = new Date(Date.UTC(l0.y, l0.m - 1, l0.d + k)), y = u.getUTCFullYear(), m = u.getUTCMonth() + 1, d = u.getUTCDate(), iso = String(y * 10000 + m * 100 + d), dow = u.getUTCDay(), jour = [];
      for (const [id, s] of Object.entries(b.services)){
        if (s.del.includes(iso) || !(s.add.includes(iso) || (s.days[(dow + 6) % 7] === "1" && iso >= s.from && iso <= s.to))) continue;
        for (const [min, trip, seq] of st.times[id] || []){
          let t = parisMs(y, m, d, min), r = 0;
          const x = k ? null : live[trip + "|" + iso] || live[trip + "|"];
          if (x){
            const ici = x.stu.find(z => z.s === st.id && (z.q == null || z.q === seq)) || x.stu.find(z => z.q === seq);
            if (x.off || (ici && ici.skip)) continue;
            const av = ici || x.stu.filter(z => z.q != null && z.q < seq && z.d != null).pop();
            if (av && av.d != null){ t += av.d * 1000; r = 1; } else if (ici && ici.t){ t = ici.t * 1000; r = 1; }
          }
          if (t >= now - 20000) jour.push({ t, r });
        }
      }
      jour.sort((a, z) => a.t - z.t);
      for (const x of jour.slice(0, 4)) p.push({ h: hhmm(x.t), m: Math.max(0, Math.round((x.t - now) / 60000)), r: x.r, j: k === 0 ? "" : k === 1 ? "demain" : J[dow] });
      if (p.length) break;
    }
    return { n: st.name, p };
  });
}
async function briefBus(now){
  const [b, live] = await Promise.all([briefGet(BRIEF_SITE + "data/bus.json"), (async () => {
    try{ const r = await fetch(BRIEF_ZEN, { signal: AbortSignal.timeout(5000), headers: { "User-Agent": "BriefingMatinal/1.0" }, cf: { cacheTtl: 15, cacheEverything: true } }); return r.ok ? busLive(new Uint8Array(await r.arrayBuffer())) : null; }catch(e){ return null; } })()]);
  if (!b || !b.stops) return json({ error: "indisponible" }, 502);
  return json({ l: b.line, to: b.to, live: live ? 1 : 0, s: busNext(b, live || {}, now) });
}

// 📺 bouton « franceinfo en direct » de l'écran : notification à tous les téléphones abonnés depuis la page du briefing (sans autre appli).
// 📻 { q: "<station>" } : pareil avec une radio (page radio.html du briefing), { q: "ondes" } : l'appli Radio (dépôt kiwi-ecoute). Toute autre valeur est refusée.
// KV « brfsub » = { <abonnement>: { sub, at } }, 20 au plus ; ni nom ni position. Même message : 1 par minute ; 5 s entre deux ; 60 par jour au plus.
const BRIEF_RADIO = { inter:"France Inter", info:"franceinfo", culture:"France Culture", musique:"France Musique", fip:"FIP", ici:"Ici Paris", rtl:"RTL", europe1:"Europe 1", rmc:"RMC", nova:"Radio Nova", tsf:"TSF Jazz", classique:"Radio Classique" };   // mêmes noms courts que radio.html
const BRIEF_TV = "https://www.francetvinfo.fr/en-direct/tv.html", BRIEF_SUBS = 20;
const briefId = async e => b64u(await crypto.subtle.digest("SHA-256", enc.encode(e))).slice(0, 22);
async function briefAbo(env, b){
  if (!okSub(b.sub)) return json({ error: "bad subscription" }, 400);
  const l = (await env.WOUAF.get("brfsub", "json")) || {}, id = await briefId(b.sub.endpoint);
  if (b.off) delete l[id];
  else {
    if (!l[id] && Object.keys(l).length >= BRIEF_SUBS) return json({ error: "full" }, 403);
    l[id] = { sub: { endpoint: b.sub.endpoint, keys: { p256dh: b.sub.keys.p256dh, auth: b.sub.keys.auth } }, at: Date.now() };
  }
  await env.WOUAF.put("brfsub", JSON.stringify(l));
  return json({ ok: true });
}
async function briefDirect(env, now, q){
  q = q || "tv"; if (q !== "tv" && q !== "ondes" && !Object.hasOwn(BRIEF_RADIO, q)) return json({ error: "bad" }, 400);
  const msg = q === "tv" ? { title: "📺 franceinfo en direct", body: "Touche ici pour regarder.", url: BRIEF_TV }
    : q === "ondes" ? { title: "📻 La radio, toutes les ondes", body: "Touche ici pour écouter.", url: "https://9wsv9ngdft-cmd.github.io/kiwi-ecoute/" } : { title: "📻 " + BRIEF_RADIO[q], body: "Touche ici pour écouter.", url: BRIEF_SITE + "radio.html?s=" + q };
  const day = isoDay(now), last = (await env.WOUAF.get("brfdir", "json")) || {}, n = last.day === day ? last.n : 0;
  if (now - (last.at || 0) < ((last.q || "tv") === q ? 60000 : 5000) || n >= 60) return json({ error: "wait" }, 429);
  const l = (await env.WOUAF.get("brfsub", "json")) || {}, ids = Object.keys(l);
  if (!ids.length) return json({ ok: true, n: 0 });
  await env.WOUAF.put("brfdir", JSON.stringify({ day, n: n + 1, at: now, q }));
  const v = await vapid(env, true), gone = []; let sent = 0;
  await Promise.all(ids.map(async id => {
    try{
      const st = await push(env, v, l[id].sub, Object.assign({ tag: "brief-direct-" + now }, msg), "high");   // tag différent à chaque appui : sinon la nouvelle remplace l'ancienne sans sonner
      if (st >= 200 && st < 300) sent++; else if (st === 404 || st === 410) gone.push(id);
    }catch(e){}
  }));
  if (gone.length){ for (const id of gone) delete l[id]; await env.WOUAF.put("brfsub", JSON.stringify(l)); }
  return json({ ok: sent > 0 || gone.length === ids.length, n: sent });
}

export default {
  async fetch(req, env, ctx){
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    const path = new URL(req.url).pathname;
    if (path === "/douches" || path.startsWith("/douches/")) return douches(req, env, path);
    if (path.startsWith("/radio/")) return radio(req, path);   // 📻 appli Radio (dépôt kiwi-ecoute)
    if (req.method === "GET" && path === "/key"){
      const v = await vapid(env, true);
      return json({ key: v.pub });
    }
    if (req.method === "GET" && path === "/") return json({ ok:true, app:"Wouaf Balades : rappels" });
    // 📲 v4.9.23 : carte NFC. L'iPhone ouvre l'app par webapp:// mais jette le « #go » : le raccourci appelle d'abord /badge
    // (« quelqu'un vient de badger » : ni prénom, ni position), puis ouvre l'app, qui prend le badge avec /badge-take (le premier qui le prend le garde).
    if (path === "/badge"){
      await env.WOUAF.put("badge", JSON.stringify({ t: Date.now(), taken: 0 }), { expirationTtl: 3600 });
      return json({ ok:true });
    }
    if (path === "/badge-take"){
      const o = await env.WOUAF.get("badge", "json"), now = Date.now();
      if (!o || o.taken || now - o.t > BADGE_MS || now < o.t - 5000) return json({ ok:false });
      await env.WOUAF.put("badge", JSON.stringify({ t: o.t, taken: now }), { expirationTtl: 3600 });
      return json({ ok:true, t: o.t });
    }
    // infos communes lues par l'app à l'ouverture : pauses, jours boostés, dernière balade de Roxy (tous promeneurs)
    // ✏️ corrections du superviseur à appliquer sur le téléphone d'un promeneur
    if (req.method === "GET" && path === "/adjust"){
      const w = new URL(req.url).searchParams.get("w");
      return json({ list: (w && await env.WOUAF.get("a:" + slug(w), "json")) || [] });
    }
    // 🐾 dernières sorties de Roxy, tous promeneurs : qui, quand, durée, km, pipi/caca (ni trajet, ni position, ni argent)
    if (req.method === "GET" && path === "/recent"){
      const l = await env.WOUAF.list({ prefix:"d:" }), all = [];
      for (const k of l.keys){ const d = await env.WOUAF.get(k.name, "json"); if (d) for (const x of (d.walks || []).slice(0, 20)) all.push({ w: d.walker, s: x.s, e: x.e, min: x.min, m: x.m, pp: x.pp, cc: x.cc, v: x.v ? 1 : 0 }); }
      all.sort((a, b) => b.e - a.e);
      return json({ walks: all.slice(0, 25) });
    }
    // 📖 journal de bord de Roxy (v47) : chiffres par promeneur (60 dernières balades de chacun) + totaux de la famille. Ni trajet, ni position, ni argent.
    if (req.method === "GET" && path === "/honors"){   // 🏆 trophées des mois finis + (v4.5) le mois en cours, calculé en direct, jamais figé (chiffres seulement)
      const mk = isoDay(Date.now()).slice(0, 7);
      return json({ honors: await honorsAll(env, Date.now()), now: mk, cur: await computeHonors(env, mk) });
    }
    if (req.method === "GET" && path === "/journal"){
      const l = await env.WOUAF.list({ prefix:"d:" }), now = Date.now() / 1000, out = [];
      let famMin = 0;
      for (const k of l.keys){
        const d = await env.WOUAF.get(k.name, "json"); if (!d) continue;
        const ws = (d.walks || []).filter(x => !x.v), r = { w: d.walker, n:0, min:0, m:0, pp:0, cc:0, n7:0, min7:0, n30:0, min30:0, first:0, last:0, best:0 };
        for (const x of ws){
          r.n++; r.min += x.min || 0; r.m += x.m || 0; r.pp += x.pp ? 1 : 0; r.cc += x.cc ? 1 : 0; r.best = Math.max(r.best, x.min || 0);
          if (now - x.e < 7 * 86400){ r.n7++; r.min7 += x.min || 0; }
          if (now - x.e < 30 * 86400){ r.n30++; r.min30 += x.min || 0; }
          r.first = r.first ? Math.min(r.first, x.e) : x.e; r.last = Math.max(r.last, x.e);
        }
        famMin += r.min; if (r.n) out.push(r);
      }
      out.sort((a, b) => b.n30 - a.n30 || b.min30 - a.min30);
      const f = await famGet(env);
      if (f.min == null){ f.min = famMin; await env.WOUAF.put("fam", JSON.stringify(f)); }
      return json({ walkers: out, fam: { n: f.n, m: f.m, nc: f.nc, min: f.min } });
    }
    // 📟 écran ESP32 (OLED 128×64) : texte déjà mis en page, 3 écrans (« #Titre » = nouvel écran). Chiffres seulement, ni trajet ni position ni argent.
    if ((path === "/ecran" || path === "/ecran.json" || path === "/meteo" || path === "/meteo.json") && !cleOk(req, env)) return noCle();   // 🔑 écrans de la maison
    if (req.method === "GET" && path === "/ecran.json") return new Response(JSON.stringify(await ecranJson(env, Date.now())), { headers: Object.assign({ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }, CORS) });
    if (req.method === "POST" && path === "/brief/direct") { if (!cleOk(req, env)) return noCle(); let b; try{ b = await req.json(); }catch(e){} return await briefDirect(env, Date.now(), b && b.q); }   // 📺 bouton de l'écran
    if (req.method === "POST" && path === "/brief/abo"){ let b; try{ b = await req.json(); }catch(e){ b = null; } return b ? await briefAbo(env, b) : json({ error: "bad" }, 400); }
    if (req.method === "GET" && path === "/brief/bus.json") return await briefBus(Date.now());   // 🚌 page « Bus » de l'écran
    if (req.method === "GET" && path === "/brief/avions.json") return await briefCiel();   // ✈️ page « Avions » de l'écran
    if (req.method === "GET" && path === "/brief.json") return new Response(JSON.stringify(await briefJson(env, Date.now())), { headers: Object.assign({ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }, CORS) });   // ☕ brief du matin
    if (req.method === "GET" && path === "/meteo.json") return new Response(JSON.stringify(await metJson(env, new URL(req.url).searchParams.get("r") || "jour", Date.now())), { headers: Object.assign({ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }, CORS) });
    if (req.method === "GET" && path === "/ecran") return new Response(await ecranTxt(env, Date.now()), { headers: Object.assign({ "Content-Type": "text/plain; charset=utf-8" }, CORS) });
    if (req.method === "GET" && path === "/pause"){ try{ await stashTick(env, Date.now()); }catch(e){} }   // 📍 tirage du lundi dans les cachettes
    if (req.method === "GET" && path === "/pause") return json({ pauses: (await env.WOUAF.get("pauses", "json")) || [], boosts: (await env.WOUAF.get("boosts", "json")) || [], last: await env.WOUAF.get("last", "json"), reset: (await env.WOUAF.get("reset", "json")) || 0, treasure: await treasures(env), record: await env.WOUAF.get("rec:" + isoDay(Date.now()).slice(0, 7), "json"), explo: await explorers(env, Date.now()), fam: await famGet(env), paid: await paidMap(env), hpos: await env.WOUAF.get("hpos", "json"), home: await env.WOUAF.get("home", "json"), opts: (await env.WOUAF.get("opts", "json")) || {}, silver: await silverView(env), names: await namesGet(env), signup: (await env.WOUAF.get("signup")) !== "closed" });
    if (req.method !== "POST") return json({ error:"not found" }, 404);
    let b; try{ b = JSON.parse(await req.text()); }catch(e){ return json({ error:"bad json" }, 400); }
    if (path === "/meteo"){   // 🌡️ relevés du thermomètre de dehors, envoyés par le grand écran (429 = trop tôt : l'écran les garde et réessaie)
      const o = await metPost(env, b, Date.now());
      return o.wait ? json({ error: "trop tot" }, 429) : json(Object.assign({ ok: true }, o));
    }
    if (path === "/acc-status"){   // 👤 inscriptions ouvertes ? identifiant déjà pris ? compte superviseur créé ?
      const out = { open: (await env.WOUAF.get("signup")) !== "closed", supacc: !!(await env.WOUAF.get("supacc")) };
      if (b.login != null) out.exists = !!(await accGet(env, b.login));
      return json(out);
    }
    if (path === "/acc-signup"){   // ✨ « Je m'inscris » (key = prénom actuel du téléphone pour un promeneur d'avant)
      const login = String(b.login || "").trim(), name = cleanName(b.name), key = b.key != null ? cleanName(b.key) : login;
      if (!okLogin(login)) return json({ error:"bad login" }, 400);
      if (!name || !key) return json({ error:"bad name" }, 400);
      if (!okCode(b.code)) return json({ error:"bad code" }, 400);
      if ([login, name, key].some(x => normName(x) === SUP_NAME)) return json({ error:"reserved" }, 403);   // Éric = le superviseur (bascule à part)
      if (await accGet(env, login)) return json({ error:"login taken" }, 409);
      if (await env.WOUAF.get("acck:" + slug(key))) return json({ error:"key taken" }, 409);
      if (await nameTaken(env, name, key)) return json({ error:"name taken" }, 409);
      if (b.key == null && (await nameTaken(env, key, key))) return json({ error:"login taken" }, 409);
      if ((await env.WOUAF.get("signup")) === "closed"){   // fermées : seuls les promeneurs qui ont déjà des balades peuvent créer leur compte
        const known = (await env.WOUAF.get("d:" + slug(key))) || (await env.WOUAF.get("b:" + slug(key)));
        if (b.key == null || !known) return json({ error:"closed" }, 403);
      }
      const salt = b64u(crypto.getRandomValues(new Uint8Array(16)));
      const a = { login, key, name, salt, h: await hashCode(b.code, salt), at: Date.now(), toks: [] };
      const t = await accNewTok(env, a);
      await env.WOUAF.put("acck:" + slug(key), slug(normName(login)));
      await namesSet(env, key, name);
      return json({ ok:true, token: t, acc: accView(a) });
    }
    if (path === "/acc-login"){   // 🔑 « J'ai déjà un compte » (code remis à zéro par le superviseur → newCode choisit le nouveau)
      const a = await accGet(env, b.login);
      const fk = "accf:" + slug(normName(b.login)) + ":" + isoDay(Date.now()), fails = +((await env.WOUAF.get(fk)) || 0);
      if (fails >= ACC_FAILS) return json({ error:"too many" }, 429);
      if (!a){ await env.WOUAF.put(fk, String(fails + 1), { expirationTtl: 172800 }); return json({ error:"bad" }, 403); }
      if (a.nocode){
        if (b.newCode == null) return json({ needCode:true, name: a.name });
        if (!okCode(b.newCode)) return json({ error:"bad code" }, 400);
        a.salt = b64u(crypto.getRandomValues(new Uint8Array(16))); a.h = await hashCode(b.newCode, a.salt); delete a.nocode;
      } else if (!okCode(String(b.code || "")) || !safeEq(await hashCode(b.code, a.salt), a.h)){
        await env.WOUAF.put(fk, String(fails + 1), { expirationTtl: 172800 }); return json({ error:"bad" }, 403);
      }
      const t = await accNewTok(env, a), out = { ok:true, token: t, acc: accView(a) };
      if (a.sup){   // 🔑 compte superviseur : ce téléphone reçoit aussi son jeton superviseur (les autres téléphones restent connectés)
        const ad = await env.WOUAF.get("admin", "json"), st = newToken();
        await supSave(env, ad || { walker: a.key, at: Date.now() }, supTokens(ad).concat([{ t: st, at: Date.now() }]).slice(-SUP_MAX_PHONES));
        out.supToken = st;
      }
      return json(out);
    }
    if (path === "/acc-rename" || path === "/acc-code" || path === "/acc-backup"){   // réglages du compte : jeton du compte
      const a = await accGet(env, b.login);
      if (!accTokOk(a, b.token)) return json({ error:"forbidden" }, 403);
      if (path === "/acc-rename"){   // ✏️ prénom affiché : modifiable tout le temps, la clé ne bouge pas
        const name = cleanName(b.name);
        if (!name) return json({ error:"bad name" }, 400);
        if (normName(name) === SUP_NAME && !a.sup) return json({ error:"reserved" }, 403);
        if (await nameTaken(env, name, a.key)) return json({ error:"name taken" }, 409);
        a.name = name; await accPut(env, a); await namesSet(env, a.key, name);
        return json({ ok:true, acc: accView(a) });
      }
      if (path === "/acc-code"){   // 🔒 changer de code (avec l'ancien)
        if (!okCode(b.code) || !safeEq(await hashCode(String(b.old || ""), a.salt), a.h)) return json({ error:"bad code" }, 403);
        a.salt = b64u(crypto.getRandomValues(new Uint8Array(16))); a.h = await hashCode(b.code, a.salt); await accPut(env, a);
        return json({ ok:true });
      }
      const d = await env.WOUAF.get("b:" + slug(a.key), "json");   // ♻️ sa propre sauvegarde (nouveau téléphone)
      return d ? json({ ok:true, backup: d }) : json({ error:"none" }, 404);
    }
    if (path === "/acc-sup-create"){   // 🔐 bascule : le téléphone superviseur crée LE compte superviseur ; ensuite l'ancien code ne marche plus
      if (!(typeof b.token === "string" && await supOk(env, { token: b.token }))) return json({ error:"forbidden" }, 403);
      if (await env.WOUAF.get("supacc")) return json({ error:"exists" }, 409);
      const login = String(b.login || "").trim(), name = cleanName(b.name);
      if (!okLogin(login) || !name) return json({ error:"bad login" }, 400);
      if (!okCode(b.code)) return json({ error:"bad code" }, 400);
      if (await accGet(env, login)) return json({ error:"login taken" }, 409);
      const ad = await env.WOUAF.get("admin", "json"), key = (ad && ad.walker) || "Éric";
      if (await nameTaken(env, name, key)) return json({ error:"name taken" }, 409);
      const salt = b64u(crypto.getRandomValues(new Uint8Array(16)));
      const a = { login, key, name, salt, h: await hashCode(b.code, salt), at: Date.now(), toks: [], sup: 1 };
      const t = await accNewTok(env, a);
      await env.WOUAF.put("acck:" + slug(key), slug(normName(login)));
      await env.WOUAF.put("supacc", slug(normName(login)));
      await namesSet(env, key, name);
      return json({ ok:true, token: t, acc: accView(a) });
    }
    if (path === "/acc-sup-me"){   // 📱 autre téléphone déjà superviseur (jeton) : il se rattache au compte superviseur sans rien taper
      if (!(typeof b.token === "string" && await supOk(env, { token: b.token }))) return json({ error:"forbidden" }, 403);
      const l = await env.WOUAF.get("supacc"); if (!l) return json({ none:true });
      const a = await env.WOUAF.get("acc:" + l, "json"); if (!a) return json({ none:true });
      return json({ ok:true, token: await accNewTok(env, a), acc: accView(a) });
    }
    if (path === "/claim"){   // 🔑 le 1er téléphone qui prend le prénom Éric devient superviseur ; les autres sont refusés
      if (!b || normName(b.walker) !== SUP_NAME) return json({ error:"not supervisor name" }, 400);
      let a = await env.WOUAF.get("admin", "json");
      if (a && (a.at || 0) < CLAIM_FREE_BEFORE) a = null;   // 🔓 libéré une fois (14/11) : Éric avait perdu son téléphone superviseur ; le 1er qui tape Éric le reprend
      if (!a){
        const token = newToken();
        await env.WOUAF.put("admin", JSON.stringify({ token, walker: String(b.walker).slice(0, 30), at: Date.now() }));
        return json({ ok:true, token, created:true });
      }
      if (typeof b.token === "string" && supTokens(a).some(t => safeEq(t.t, b.token))) return json({ ok:true, token: b.token });
      if (b.code != null && env.SUPERVISOR_CODE && !(await env.WOUAF.get("supacc"))){   // 🔑 v4.4 : un autre téléphone se connecte avec le code ; les téléphones déjà connectés le restent (6 max, le plus ancien sort)
        const fk = "fails:" + isoDay(Date.now()), fails = +((await env.WOUAF.get(fk)) || 0);
        if (fails >= 20) return json({ error:"too many" }, 429);
        if (!safeEq(b.code, env.SUPERVISOR_CODE)){ await env.WOUAF.put(fk, String(fails + 1), { expirationTtl: 172800 }); return json({ error:"bad code" }, 403); }
        const token = newToken(), list = supTokens(a).concat([{ t: token, at: Date.now() }]).slice(-SUP_MAX_PHONES);
        await supSave(env, a, list);
        return json({ ok:true, token, added:true, phones: list.length });
      }
      return json({ error:"taken" }, 403);
    }
    if (path === "/sup-phones"){   // 📱 superviseur : combien de téléphones sont connectés ; `only:1` = déconnecter tous les autres (garde celui qui demande)
      if (!(await supOk(env, b))) return json({ error:"forbidden" }, 403);
      const a = await env.WOUAF.get("admin", "json"); let list = supTokens(a);
      const mine = typeof b.token === "string" ? list.find(t => safeEq(t.t, b.token)) : null;
      if (b.only){
        if (!mine) return json({ error:"token needed" }, 400);   // avec le code seul, on ne sait pas quel téléphone garder
        list = [mine]; await supSave(env, a, list);
      }
      return json({ ok:true, phones: list.length, since: list.map(t => t.at || 0) });
    }
    if (path === "/alert"){   // 🚨 un promeneur prévient le superviseur (ex. balade annulée après avoir trouvé le trésor) : visible dans le tableau de bord
      const w = String(b.walker || "").slice(0, 30), wk = String(b.week || "").slice(0, 12);
      if (!w || (b.kind !== "hunt" && b.kind !== "silver")) return json({ error:"bad" }, 400);
      const l = (await env.WOUAF.get("alerts", "json")) || [];
      const acs = Math.max(0, Math.min(10000, Math.round(+b.cs || 0)));   // v4.9.8 : montant réel (réglable dans Options)
      if (!l.some(a => a.walker === w && a.kind === b.kind && a.week === wk)) l.push({ id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), walker: w, kind: b.kind, week: wk, t: Date.now(), ...(acs ? { cs: acs } : {}) });
      await env.WOUAF.put("alerts", JSON.stringify(l.slice(-30)));
      return json({ ok:true });
    }
    if (path === "/bug"){   // 🐛 un promeneur signale un problème : texte court, gardé pour le superviseur (aucune notification, aucune position)
      const w = String(b.walker || "").slice(0, 30), t = String(b.text || "").replace(/\s+/g, " ").trim().slice(0, 500);
      if (!w || t.length < 3) return json({ error:"bad" }, 400);
      const l = (await env.WOUAF.get("bugs", "json")) || [];
      const day = isoDay(Date.now());
      if (l.filter(x => x.walker === w && x.day === day).length >= 10) return json({ error:"too many" }, 429);
      const img = typeof b.img === "string" && /^data:image\/jpeg;base64,[A-Za-z0-9+\/=]+$/.test(b.img) && b.img.length <= 400000 ? b.img : "";   // capture facultative, réduite par le téléphone
      const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
      if (img) await env.WOUAF.put("bugimg:" + id, img, { expirationTtl: 60 * 86400 });   // gardée 60 jours, lue seulement par le superviseur
      l.push({ id, walker: w, text: t, v: String(b.v || "").slice(0, 12), day, t: Date.now(), done: false, img: !!img });
      await env.WOUAF.put("bugs", JSON.stringify(l.slice(-100)));
      return json({ ok:true });
    }
    if (path === "/week-pay"){   // 💶 un téléphone annonce la paie de la semaine passée d'un promeneur (le testeur est ignoré)
      if (await isTester(env, b.walker)) return json({ ok:true, test:true });
      const eur = Math.max(0, Math.min(200, +b.eur || 0));
      return json({ ok: await payPut(env, b.walker, b.wk, { eur: Math.round(eur * 100) / 100, at: Date.now() }) });
    }
    if (path === "/check" || path === "/pause" || path === "/boost" || path === "/dash" || path === "/pay-mark" || path === "/restore" || path === "/adjust" || path === "/reset" || path === "/void" || path === "/alert-resolve" || path === "/duel-admin" || path === "/hunt-move" || path === "/silver-set" || path === "/stash" || path === "/home-set" || path === "/clouds" || path === "/bugs" || path === "/bug-done" || path === "/bug-img" || path === "/acc-list" || path === "/acc-open" || path === "/acc-reset" || path === "/opts-set"){
      // routes superviseur : jeton d'Éric OU code superviseur (20 essais ratés par jour au plus)
      const fk = "fails:" + isoDay(Date.now()), fails = +((await env.WOUAF.get(fk)) || 0);
      if (fails >= 20) return json({ error:"too many" }, 429);
      if (!(await supOk(env, b))){ await env.WOUAF.put(fk, String(fails + 1), { expirationTtl: 172800 }); return json({ error:"bad code" }, 403); }
      if (path === "/check") return json({ ok:true });   // vérifie seulement le code
      if (path === "/acc-list"){   // 👥 comptes (identifiant, prénom affiché, date) + inscriptions ouvertes
        const l = await env.WOUAF.list({ prefix:"acc:" }), out = [];
        for (const k of l.keys){ const a = await env.WOUAF.get(k.name, "json"); if (a) out.push({ login: a.login, key: a.key, name: a.name, at: a.at, sup: a.sup ? 1 : 0, nocode: a.nocode ? 1 : 0 }); }
        out.sort((x, y) => (y.sup - x.sup) || x.name.localeCompare(y.name, "fr"));
        return json({ ok:true, accounts: out, open: (await env.WOUAF.get("signup")) !== "closed" });
      }
      if (path === "/acc-open"){   // 🛡️ interrupteur « Inscriptions ouvertes / fermées » (ouvertes par défaut)
        if (b.open) await env.WOUAF.delete("signup"); else await env.WOUAF.put("signup", "closed");
        return json({ ok:true, open: !!b.open });
      }
      if (path === "/acc-reset"){   // 🔓 code oublié : remis à zéro, le promeneur en choisit un nouveau à sa prochaine connexion
        const a = await accGet(env, b.login); if (!a) return json({ error:"not found" }, 404);
        if (a.sup) return json({ error:"sup" }, 403);
        a.nocode = 1; delete a.h; await accPut(env, a);
        return json({ ok:true });
      }
      if (path === "/opts-set"){   // 🎛️ Superviseur › Options : réglages de jeu pour toute la famille (interrupteurs et montants, rien de privé)
        const o = b.opts && typeof b.opts === "object" ? b.opts : {}, out = {};
        for (const k of Object.keys(o).slice(0, 40)){
          if (!/^[a-zA-Z0-9]{1,24}$/.test(k)) continue;
          const v = o[k];
          if (typeof v === "boolean") out[k] = v;
          else if (typeof v === "number" && isFinite(v)) out[k] = Math.max(0, Math.min(100000, Math.round(v * 100) / 100));
        }
        await env.WOUAF.put("opts", JSON.stringify(out));
        return json({ ok:true, opts: out });
      }
      if (path === "/home-set"){   // 🏠 maison de la famille, placée par Éric, ARRONDIE à ~200 m (le dépôt est public : jamais l'adresse exacte) ; clear = chacun la sienne
        const cur = await env.WOUAF.get("hpos", "json");
        if (cur && cur.auto) await env.WOUAF.delete("hpos");   // le trésor automatique était calculé autour de l'ancienne maison
        if (b.clear){ await env.WOUAF.delete("home"); return json({ ok:true, home:null }); }
        const lat = +b.lat, lon = +b.lon;
        if (!isFinite(lat) || !isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return json({ error:"bad position" }, 400);
        const home = { lat: Math.round(lat / 0.002) * 0.002, lon: Math.round(lon / 0.003) * 0.003 };
        home.lat = Math.round(home.lat * 1e6) / 1e6; home.lon = Math.round(home.lon * 1e6) / 1e6; home.at = Date.now();
        await env.WOUAF.put("home", JSON.stringify(home));
        return json({ ok:true, home });
      }
      if (path === "/clouds"){   // ☁️ nuages argentés (coffre chaud) de chaque promeneur : seulement pour Éric
        const l = await env.WOUAF.list({ prefix:"cl:" }), out = [];
        for (const k of l.keys.slice(0, 40)){ const c = await env.WOUAF.get(k.name, "json"); if (c) out.push(c); }
        return json({ ok:true, clouds: out });
      }
      if (path === "/silver-set"){   // 🥈 cadeau argenté (250 clebsous) : même principe que le trésor doré, mais posé seulement à la main par Éric ; un seul gagnant. clear = le retirer
        if (b.clear){ await env.WOUAF.delete("spos"); return json({ ok:true, silver:null }); }
        const lat = +b.lat, lon = +b.lon;
        if (!isFinite(lat) || !isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return json({ error:"bad position" }, 400);
        const spos = { id: Date.now().toString(36), lat: Math.round(lat * 1e6) / 1e6, lon: Math.round(lon * 1e6) / 1e6, at: Date.now() };
        await env.WOUAF.put("spos", JSON.stringify(spos));
        return json({ ok:true, silver: Object.assign({}, spos, { by: null }) });
      }
      if (path === "/stash"){   // 📍 cachettes du superviseur : list (défaut) · add { k:"g"|"s", lat, lon } · del { id } · draw { k } = tirer maintenant
        const st = (await env.WOUAF.get("stash", "json")) || { list: [] }, now = Date.now(), wk = weekKey(now), out = { ok:true };
        if (!Array.isArray(st.list)) st.list = [];
        if (b.op === "add"){
          const lat = +b.lat, lon = +b.lon, k = b.k === "s" ? "s" : "g";
          if (!isFinite(lat) || !isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return json({ error:"bad position" }, 400);
          if (st.list.length >= STASH_MAX) return json({ error:"plein" }, 400);
          const same = st.list.filter(x => x.k === k);
          if (!same.length){ if (k === "g") st.gwk = wk; else st.swk = wk; }   // 1re cachette de ce genre : les tirages commencent lundi prochain (ou « tirer maintenant »)
          st.list.push({ id: now.toString(36) + Math.random().toString(36).slice(2, 5), k, lat: Math.round(lat * 1e6) / 1e6, lon: Math.round(lon * 1e6) / 1e6, at: now,
            r: same.length ? Math.min(...same.map(x => x.r || 0)) : 0 });   // une nouvelle cachette sort au prochain tour, sans passer devant tout le monde
        }
        else if (b.op === "del") st.list = st.list.filter(x => x.id !== String(b.id || ""));
        else if (b.op === "draw"){
          const k = b.k === "s" ? "s" : "g", r = k === "g" ? await stashGold(env, st, now) : await stashSilver(env, st, now);
          if (r.error) return json({ error: r.error }, 400);
          if (k === "g") st.gwk = wk; else st.swk = wk;
          Object.assign(out, r);
        }
        if (b.op === "add" || b.op === "del" || b.op === "draw") await env.WOUAF.put("stash", JSON.stringify(st));
        return json(Object.assign(out, { list: st.list, gwk: st.gwk || null, swk: st.swk || null }));
      }
      if (path === "/hunt-move"){   // 🏴‍☠️ trésor de la semaine, le même pour tout le monde : placé à la main par Éric, ou publié tout seul par son téléphone (auto) ;
        // clear = placement automatique. Une position automatique ne remplace jamais une position choisie à la main (ni une autre position automatique de la même semaine).
        if (b.clear){ await env.WOUAF.delete("hpos"); return json({ ok:true, hpos:null }); }
        const lat = +b.lat, lon = +b.lon;
        if (typeof b.wk !== "string" || !/^\d{4}-\d{1,2}-\d{1,2}$/.test(b.wk) || !isFinite(lat) || !isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return json({ error:"bad position" }, 400);
        const cur = await env.WOUAF.get("hpos", "json");
        if (b.auto && cur && cur.wk === b.wk) return json({ ok:true, hpos: cur, kept:true });
        const hpos = { wk: b.wk, lat: Math.round(lat * 1e6) / 1e6, lon: Math.round(lon * 1e6) / 1e6, at: Date.now() }; if (b.auto) hpos.auto = 1;
        await env.WOUAF.put("hpos", JSON.stringify(hpos));
        return json({ ok:true, hpos });
      }
      if (path === "/pay-mark"){   // 💶 le superviseur a versé la paie d'une semaine (depuis la tirelire du promeneur ou le tableau de bord)
        const patch = { paid: b.undo ? 0 : Date.now() }; if (b.eur != null && !b.undo) patch.eur = Math.round(Math.max(0, +b.eur || 0) * 100) / 100;
        return json({ ok: await payPut(env, b.walker, b.wk, patch) });
      }
      if (path === "/dash"){   // 📊 tableau de bord : chiffres de chaque promeneur (jamais de position)
        const l = await env.WOUAF.list({ prefix:"d:" });
        const all = [];
        for (const k of l.keys){ const d = await env.WOUAF.get(k.name, "json"); if (d) all.push(d); }
        const dl = (await getDuels(env, Date.now())).filter(isOpen);
        const ul = await env.WOUAF.list({ prefix:"use:" }), usage = [];
        for (const k of ul.keys){ const u = await env.WOUAF.get(k.name, "json"); if (u) usage.push(u); }
        return json({ ok:true, usage, pays: Object.values(await getPays(env)), walkers: all, last: await env.WOUAF.get("last", "json"), alerts: (await env.WOUAF.get("alerts", "json")) || [], duels: await Promise.all(dl.map(du => duelView(env, du))) });
      }
      if (path === "/duel-admin"){   // ⚔️ le superviseur annule un duel en cours : chacun garde sa mise
        const l = await getDuels(env, Date.now()), du = l.find(x => x.id === b.id);
        if (!du || !isOpen(du)) return json({ error:"not found" }, 404);
        du.status = "cancelled"; du.by = "sup"; delete du.cells; await saveDuels(env, l);
        await pushTo(env, du.from, "⚔️ Duel annulé", "Le superviseur a annulé le duel : chacun garde sa mise."); await pushTo(env, du.to, "⚔️ Duel annulé", "Le superviseur a annulé le duel : chacun garde sa mise.");
        return json({ ok:true });
      }
      if (path === "/restore"){   // ♻️ sauvegarde d'un promeneur, pour un nouveau téléphone
        const d = await env.WOUAF.get("b:" + slug(b.walker), "json");
        if (!b.walker) { const l = await env.WOUAF.list({ prefix:"b:" }); return json({ ok:true, names: l.keys.map(k => k.name.slice(2)) }); }
        return d ? json({ ok:true, backup: d }) : json({ error:"none" }, 404);
      }
      if (path === "/reset"){   // 🧹 remise à zéro de tout le monde : chiffres, sauvegardes, corrections, trésor. On garde rappels, pauses, jours bonus
        const n = (await wipe(env, "d:")) + (await wipe(env, "b:")) + (await wipe(env, "a:")) + (await wipe(env, "t:")) + (await wipe(env, "duo:")) + (await wipe(env, "rec:")) + (await wipe(env, "use:")) + (await wipe(env, "cl:")) + (await wipe(env, "sv:")) + (await wipe(env, "hon:"));
        await env.WOUAF.delete("fam"); await env.WOUAF.delete("live"); await env.WOUAF.delete("hpos"); await env.WOUAF.delete("spos");
        { const st = await env.WOUAF.get("stash", "json"); if (st){ delete st.gwk; delete st.swk; await env.WOUAF.put("stash", JSON.stringify(st)); } }   // 📍 cachettes gardées, nouveau tirage dès la prochaine ouverture
        await env.WOUAF.delete("duels");
        await env.WOUAF.delete("last"); await env.WOUAF.delete("alerts"); await env.WOUAF.delete("pays");
        const reset = Date.now();
        await env.WOUAF.put("reset", JSON.stringify(reset));
        return json({ ok:true, reset, deleted: n });
      }
      if (path === "/bugs") return json({ ok:true, bugs: ((await env.WOUAF.get("bugs", "json")) || []).slice().reverse() });   // 🐛 liste pour le superviseur (récents d'abord)
      if (path === "/bug-img") return json({ ok:true, img: (await env.WOUAF.get("bugimg:" + String(b.id || "").replace(/[^a-z0-9]/gi, ""))) || "" });
      if (path === "/bug-done"){   // 🐛 « Réglé ✓ » (b.done = false pour rouvrir) ou suppression (b.del)
        const l = (await env.WOUAF.get("bugs", "json")) || [], x = l.find(y => y.id === b.id);
        if (!x) return json({ error:"not found" }, 404);
        if (b.del && x.img) await env.WOUAF.delete("bugimg:" + x.id);
        const out = b.del ? l.filter(y => y.id !== x.id) : l.map(y => y.id === x.id ? { ...y, done: b.done !== false } : y);
        await env.WOUAF.put("bugs", JSON.stringify(out));
        return json({ ok:true });
      }
      if (path === "/alert-resolve"){   // 🚨 le superviseur ignore l'alerte, ou redonne le trésor (500 clebsous, comme une correction)
        const l = (await env.WOUAF.get("alerts", "json")) || [], a = l.find(x => x.id === b.id);
        if (!a) return json({ error:"not found" }, 404);
        if (b.give){
          const k = "a:" + slug(a.walker), adj = (await env.WOUAF.get(k, "json")) || [];
          adj.push(a.kind === "silver" ? { id: "g" + a.id, cs: a.cs || 250, why: "Cadeau argenté redonné par le superviseur", t: Date.now() } : { id: "g" + a.id, cs: a.cs || 500, why: "Trésor de la semaine redonné par le superviseur", t: Date.now() });
          await env.WOUAF.put(k, JSON.stringify(adj.slice(-50)));
        }
        await env.WOUAF.put("alerts", JSON.stringify(l.filter(x => x.id !== a.id)));
        return json({ ok:true });
      }
      if (path === "/void"){   // ❌ annuler une balade (id = fin de la balade, en secondes) avec un motif : le téléphone retire les gains
        const w = String(b.walker || "").slice(0, 30), e = Math.round(+b.e || 0);
        if (!w || !e) return json({ error:"bad" }, 400);
        const dk = "d:" + slug(w), d = await env.WOUAF.get(dk, "json");
        const walk = d && (d.walks || []).find(x => x.e === e);
        if (!walk) return json({ error:"walk not found" }, 404);
        const why = String(b.why || "").slice(0, 120);
        walk.v = why || "annulée";
        await env.WOUAF.put(dk, JSON.stringify(d));
        const k = "a:" + slug(w), l = ((await env.WOUAF.get(k, "json")) || []).filter(x => x.id !== "v" + e);
        l.push({ id: "v" + e, type:"void", e, why, t: Date.now() });
        await env.WOUAF.put(k, JSON.stringify(l.slice(-50)));
        await recomputeLast(env); await recomputeRecord(env, isoDay(e * 1000).slice(0, 7));
        { const mk = isoDay(e * 1000).slice(0, 7);   // 🏆 mois déjà figé : on recalcule ses trophées sans la balade annulée
          if (await env.WOUAF.get("hon:" + mk)){ const h = await computeHonors(env, mk); if (h) await env.WOUAF.put("hon:" + mk, JSON.stringify(h)); else await env.WOUAF.delete("hon:" + mk); } }
        return json({ ok:true });
      }
      if (path === "/adjust"){   // ✏️ ajouter / retirer des clebsous avec un motif
        const w = String(b.walker || "").slice(0, 30), cs = Math.round(+b.cs || 0);
        if (!w || !cs || Math.abs(cs) > 100000) return json({ error:"bad" }, 400);
        const k = "a:" + slug(w), l = (await env.WOUAF.get(k, "json")) || [];
        l.push({ id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), cs, why: String(b.why || "").slice(0, 120), t: Date.now() });
        await env.WOUAF.put(k, JSON.stringify(l.slice(-50)));
        return json({ ok:true });
      }
      const ok = d => typeof d === "string" && /^\d{4}-\d\d-\d\d$/.test(d);
      if (path === "/boost"){   // 🎉 jours à bonus ×2
        const boosts = (Array.isArray(b.boosts) ? b.boosts : []).filter(p => p && ok(p.from) && ok(p.to) && p.from <= p.to).slice(-20).map(p => ({ from: p.from, to: p.to }));
        await env.WOUAF.put("boosts", JSON.stringify(boosts));
        return json({ ok:true, boosts });
      }
      const pauses = (Array.isArray(b.pauses) ? b.pauses : []).filter(p => p && ok(p.from) && ok(p.to) && p.from <= p.to).slice(-20).map(p => ({ from: p.from, to: p.to }));
      await env.WOUAF.put("pauses", JSON.stringify(pauses));
      return json({ ok:true, pauses });
    }
    if (path === "/backup"){   // 💾 sauvegarde automatique du jeu et de la tirelire d'un promeneur (pas de trajets)
      const w = String(b.walker || "").slice(0, 30), txt = JSON.stringify(b.data || null);
      if (!w || !b.data || txt.length > 2000000) return json({ error:"bad" }, 400);
      await env.WOUAF.put("b:" + slug(w), JSON.stringify({ walker: w, at: Date.now(), data: b.data }));
      return json({ ok:true });
    }
    if (path === "/duo"){   // 👯 balade à deux : les deux promeneurs touchent « On est à deux » pendant la même balade
      const w = String(b.walker || "").slice(0, 30), st = +b.s || 0, now = Date.now();
      if (!w || !st) return json({ error:"bad" }, 400);
      if (b.press) await env.WOUAF.put("duo:" + slug(w), JSON.stringify({ walker: w, s: st, t: now }), { expirationTtl: 6 * 3600 });
      const l = await env.WOUAF.list({ prefix:"duo:" });
      for (const k of l.keys){
        if (k.name === "duo:" + slug(w)) continue;
        const o = await env.WOUAF.get(k.name, "json");
        if (o && Math.abs(o.s - st) < 45 * 60000 && now - o.t < 4 * 3600000) return json({ partner: o.walker });
      }
      return json({ partner: null });
    }
    if (path === "/silver-found"){   // 🥈 premier à trouver le cadeau argenté (aucune position reçue) : comme le trésor doré
      const id = String(b.id || "").replace(/[^a-z0-9]/gi, "").slice(0, 20), w = String(b.walker || "").slice(0, 30);
      if (!id || !w) return json({ error:"bad" }, 400);
      if (await isTester(env, w)) return json({ first:false, test:true });
      const cur = await env.WOUAF.get("spos", "json");
      if (!cur || cur.id !== id) return json({ first:false, gone:true });   // retiré ou remplacé par Éric
      const by = cur.by || (await env.WOUAF.get("sv:" + id));
      if (!by){ await env.WOUAF.put("sv:" + id, w, { expirationTtl: 90*86400 }); cur.by = w; await env.WOUAF.put("spos", JSON.stringify(cur)); return json({ first:true, by:w }); }   // gagnant gardé aussi dans spos : le cadeau ne revient jamais
      return json({ first: by === w, found:true, by });
    }
    if (path === "/treasure"){   // 🏴‍☠️ premier à trouver le trésor de la semaine (aucune position reçue)
      const wk = String(b.week || "").slice(0, 12), w = String(b.walker || "").slice(0, 30);
      if (!wk || !w) return json({ error:"bad" }, 400);
      if (await isTester(env, w)) return json({ first:false, test:true });   // le téléphone d'Éric (testeur) ne prend jamais le trésor
      // un seul gagnant : le premier. Les autres reçoivent « déjà trouvé » et le trésor disparaît pour tout le monde
      const by = await env.WOUAF.get("t:" + wk);
      if (!by){ await env.WOUAF.put("t:" + wk, w, { expirationTtl: 60*86400 }); return json({ first:true, by:w }); }
      return json({ first: by === w, found:true, by });
    }
    if (path.startsWith("/duel")){   // ⚔️ duels entre promeneurs (prénom seulement, comme le reste de l'app)
      const now = Date.now(), w = String(b.walker || "").slice(0, 30);
      if (!w) return json({ error:"bad" }, 400);
      if (await isTester(env, w)) return json({ error:"tester" }, 403);   // 🧪 Éric ne fait pas de duel
      const l = await getDuels(env, now);
      if (path === "/duels"){   // mes duels (en attente, en cours, terminés depuis moins de 14 jours) + qui je peux défier
        const mine = l.filter(du => inDuel(du, w) && (isOpen(du) || now - (du.doneAt || du.created) < 14 * 86400000));
        return json({ ok:true, duels: await Promise.all(mine.map(du => duelView(env, du))), players: (await players(env)).filter(p => !same(p.walker, w)), today: isoDay(now) });
      }
      if (path === "/duel-new"){
        const to = String(b.to || "").slice(0, 30), days = +b.days, stake = +b.stake, type = String(b.type || "");
        if (!to || same(to, w) || !DUEL_DAYS.includes(days) || !DUEL_STAKES.includes(stake) || !DUEL_TYPES.includes(type)) return json({ error:"bad" }, 400);
        if (normName(to) === SUP_NAME && await env.WOUAF.get("admin")) return json({ error:"tester" }, 403);
        if (l.some(du => isOpen(du) && (inDuel(du, w) || inDuel(du, to)))) return json({ error:"busy" }, 409);   // 1 seul duel à la fois par personne
        const op = (await players(env)).find(p => same(p.walker, to));
        if (!op) return json({ error:"unknown" }, 404);
        if (stake > Math.max(0, +b.have || 0) || (op.cs != null && stake > op.cs)) return json({ error:"stake" }, 400);   // pas plus que la tirelire de chacun
        const du = { id: now.toString(36) + Math.random().toString(36).slice(2, 6), from: w, to: op.walker, days, type, stake, status:"pending", created: now };
        l.push(du); await saveDuels(env, l);
        await pushTo(env, op.walker, "⚔️ Nouveau défi !", `${w} te lance un duel de ${days} jours${stake ? `, mise ${stake} clebsous` : ""}. Tu as 6 h pour répondre.`);
        return json({ ok:true, duel: await duelView(env, du) });
      }
      const du = l.find(x => x.id === b.id);
      if (!du || !inDuel(du, w)) return json({ error:"not found" }, 404);
      if (path === "/duel-answer"){   // l'adversaire accepte ou refuse ; le duel commence demain (journée de l'app)
        if (du.status !== "pending" || !same(du.to, w)) return json({ error:"not pending" }, 409);
        if (!b.ok){ du.status = "declined"; await saveDuels(env, l); await pushTo(env, du.from, "⚔️ Défi refusé", `${du.to} a dit non merci cette fois.`); return json({ ok:true, duel: await duelView(env, du) }); }
        if (du.stake > Math.max(0, +b.have || 0)) return json({ error:"stake" }, 400);
        if (l.some(x => x !== du && x.status === "active" && (inDuel(x, du.from) || inDuel(x, du.to)))) return json({ error:"busy" }, 409);
        du.status = "active"; du.start = addDays(isoDay(now), 1); du.end = addDays(du.start, du.days - 1); du.cells = {}; du.lost = {};
        await saveDuels(env, l);
        await pushTo(env, du.from, "⚔️ Défi accepté !", `${du.to} a accepté. Le duel commence demain, ${du.days} jours.`);
        return json({ ok:true, duel: await duelView(env, du) });
      }
      if (path === "/duel-counter"){   // ✏️ l'adversaire refuse la mise et propose la sienne : nouveau défi dans l'autre sens, mêmes règles
        const stake = +b.stake;
        if (du.status !== "pending" || !same(du.to, w)) return json({ error:"not pending" }, 409);
        if (!DUEL_STAKES.includes(stake) || stake === du.stake || stake > Math.max(0, +b.have || 0)) return json({ error:"stake" }, 400);
        const op = (await players(env)).find(p => same(p.walker, du.from));
        if (op && op.cs != null && stake > op.cs) return json({ error:"stake" }, 400);
        du.status = "countered";
        const nd = { id: now.toString(36) + Math.random().toString(36).slice(2, 6), from: w, to: du.from, days: du.days, type: du.type, stake, status:"pending", created: now, counterOf: du.id, was: du.stake };
        l.push(nd); await saveDuels(env, l);
        await pushTo(env, du.from, "⚔️ Contre-proposition", `${w} veut bien le duel, mais avec une mise de ${stake} clebsous au lieu de ${du.stake}. Tu as 6 h pour répondre.`);
        return json({ ok:true, duel: await duelView(env, nd) });
      }
      if (path === "/duel-cancel"){   // annuler : défi en attente = retiré par celui qui l'a lancé ; duel en cours = seulement si les deux sont d'accord
        if (du.status === "pending"){ if (!same(du.from, w)) return json({ error:"no" }, 409); du.status = "cancelled"; du.by = w; await saveDuels(env, l); return json({ ok:true, duel: await duelView(env, du) }); }
        if (du.status !== "active") return json({ error:"not active" }, 409);
        du.cancel = du.cancel || []; if (!du.cancel.some(x => same(x, w))) du.cancel.push(w);
        if (du.cancel.length >= 2){ du.status = "cancelled"; du.by = "both"; delete du.cells; }
        await saveDuels(env, l);
        if (du.status === "cancelled") await pushTo(env, otherOf(du, w), "⚔️ Duel annulé", "Vous étiez d'accord tous les deux : chacun garde sa mise.");
        else await pushTo(env, otherOf(du, w), "⚔️ Annuler le duel ?", `${w} propose d'annuler le duel. Ouvre Wouaf pour répondre.`);
        return json({ ok:true, duel: await duelView(env, du) });
      }
      if (path === "/duel-quit"){   // abandon = défaite
        if (du.status !== "active") return json({ error:"not active" }, 409);
        du.res = Object.assign(await duelScore(env, du), { quit: w });
        await finishDuel(env, du, otherOf(du, w), "quit"); await saveDuels(env, l);
        return json({ ok:true, duel: await duelView(env, du) });
      }
      if (path === "/duel-map"){   // 🗺️ guerre des rues : les cases des deux joueurs, seulement pendant le duel
        if (du.type !== "streets" || du.status !== "active") return json({ error:"no map" }, 409);
        return json({ ok:true, cells: du.cells || {}, score: await duelScore(env, du) });
      }
      return json({ error:"not found" }, 404);
    }
    if (path === "/cloud"){   // ☁️ nuage argenté du jour d'un promeneur (centre d'une zone de 350 m tirée au hasard, pas sa position) ; lu seulement par Éric (/clouds)
      const w = String(b.walker || "").slice(0, 30); if (!w) return json({ error:"bad" }, 400);
      if (await isTester(env, w)) return json({ ok:true, skipped:true });
      if (b.off){ await env.WOUAF.delete("cl:" + slug(w)); return json({ ok:true }); }
      const lat = +b.lat, lon = +b.lon;
      if (typeof b.day !== "string" || !/^\d{4}-\d{1,2}-\d{1,2}$/.test(b.day) || !isFinite(lat) || !isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return json({ error:"bad" }, 400);
      await env.WOUAF.put("cl:" + slug(w), JSON.stringify({ w, day: b.day, lat: Math.round(lat * 1e4) / 1e4, lon: Math.round(lon * 1e4) / 1e4, at: Date.now() }), { expirationTtl: 172800 });
      return json({ ok:true });
    }
    if (path === "/usage"){   // 📈 statistiques d'utilisation (ouvertures, secondes, pages vues par jour) : chiffres seulement, 14 jours
      const w = String(b.walker || "").slice(0, 30), days = b.days, out = {};
      if (!w || !days || typeof days !== "object" || JSON.stringify(days).length > 30000) return json({ error:"bad" }, 400);
      if (await isTester(env, w)) return json({ ok:true, skipped:true });
      for (const k of Object.keys(days).filter(k => /^\d{4}-\d\d-\d\d$/.test(k)).sort().slice(-14)){
        const x = days[k] || {}, p = {};
        for (const n of Object.keys(x.p || {}).slice(0, 40)) p[String(n).slice(0, 30)] = Math.max(0, Math.min(9999, Math.round(+x.p[n] || 0)));
        out[k] = { o: Math.max(0, Math.min(999, Math.round(+x.o || 0))), s: Math.max(0, Math.min(86400, Math.round(+x.s || 0))), p };
      }
      await env.WOUAF.put("use:" + slug(w), JSON.stringify({ walker: w, days: out, at: Date.now() }));
      return json({ ok:true });
    }
    if (path === "/walk-live"){   // 👃 balade commencée (on:1, heure de départ s) ou finie (on:0) : rien d'autre
      const w = String(b.walker || "").slice(0, 30); if (!w) return json({ error:"bad" }, 400);
      const live = (await env.WOUAF.get("live", "json")) || {}, k = slug(w);
      if (b.on && +b.s > 0 && Date.now() - b.s * 1000 < LIVE_MAX) live[k] = { w, s: Math.round(+b.s), f: (live[k] && live[k].s === Math.round(+b.s)) ? live[k].f || 0 : 0 };
      else delete live[k];
      await env.WOUAF.put("live", JSON.stringify(live));
      return json({ ok:true });
    }
    if (path === "/walk"){   // une balade terminée : chiffres seulement (durée, distance, clebsous…), jamais le trajet
      const w = String(b.walker || "").slice(0, 30), x = b.walk || {};
      if (!w || !x.e) return json({ error:"bad" }, 400);
      const num = v => Math.max(0, Math.min(1e7, Math.round(+v || 0))), ts = v => Math.max(0, Math.min(4e9, Math.round(+v || 0)));
      const walk = { s: ts(x.s), e: ts(x.e), min: num(x.min), m: num(x.m), cs: num(x.cs), pp: num(x.pp), cc: num(x.cc), cb: num(x.cb), df: x.df ? 1 : 0, ms: num(x.ms), tr: x.tr ? 1 : 0, nc: Math.min(50, num(x.nc)), ob: Math.min(200, num(x.ob)), rn: x.rn ? 1 : 0, du: x.du ? 1 : 0 };
      const rs = (await env.WOUAF.get("reset", "json")) || 0;
      if (rs && walk.e * 1000 < rs) return json({ ok:true, ignored:true });   // balade d'avant la remise à zéro (envoi en retard)
      const dk = "d:" + slug(w);
      const d = (await env.WOUAF.get(dk, "json")) || { walker: w, walks: [] };
      const fresh = !d.walks.some(y => y.e === walk.e), out = { ok:true };
      if (fresh){ d.walks.unshift(walk);
        const f = await famGet(env); f.m += walk.m; f.nc += walk.nc; f.n++; if (f.min != null) f.min += walk.min || 0; await env.WOUAF.put("fam", JSON.stringify(f));
        const live = (await env.WOUAF.get("live", "json")) || {}; if (live[slug(w)]){ delete live[slug(w)]; await env.WOUAF.put("live", JSON.stringify(live)); } }
      d.walks = d.walks.slice(0, 60); d.walker = w; d.sum = cleanState(b.sum); d.at = Date.now();
      await env.WOUAF.put(dk, JSON.stringify(d));
      const last = await env.WOUAF.get("last", "json");
      // dernière sortie de Roxy (tous promeneurs) : sert à l'humeur de Roxy dans l'app. Pas de notification (le récap arrive déjà sur WhatsApp)
      if (!last || walk.e > last.t) await env.WOUAF.put("last", JSON.stringify({ walker: w, t: walk.e, min: walk.min }));
      const tester = await isTester(env, w), day = isoDay(walk.e * 1000);
      if (fresh && !tester && walk.min >= 20){
        // 🏅 record du mois : la plus longue balade valide
        const rk = "rec:" + day.slice(0, 7), rec = await env.WOUAF.get(rk, "json");
        if (!rec || walk.min > rec.min){ await env.WOUAF.put(rk, JSON.stringify({ walker: w, min: walk.min, e: walk.e })); out.record = { min: walk.min, prev: rec || null }; }
        // 🗺️ guerre des rues : les cases de cette balade (envoyées seulement pendant un duel « Guerre des rues »)
        if (Array.isArray(b.cells) && b.cells.length){
          const l = await getDuels(env, Date.now()), du = l.find(x => x.status === "active" && x.type === "streets" && inDuel(x, w) && day >= x.start && day <= x.end);
          if (du){
            const op = otherOf(du, w); let stolen = 0;
            du.cells = du.cells || {};
            for (const c of b.cells.slice(0, 400)){ if (typeof c !== "string" || !/^-?\d{1,6}:-?\d{1,6}$/.test(c)) continue; if (same(du.cells[c], op)) stolen++; du.cells[c] = w; }
            du.lost = du.lost || {}; if (stolen) du.lost[op] = (du.lost[op] || 0) + stolen;
            await saveDuels(env, l); out.stolen = stolen;
            if (stolen) await pushTo(env, op, "🗺️ Guerre des rues", `${w} t'a pris ${stolen} rue${stolen > 1 ? "s" : ""} !`);
          }
        }
      }
      return json(out);
    }
    if (!b || !okId(b.id)) return json({ error:"bad id" }, 400);
    const key = "u:" + b.id;
    if (path === "/register"){
      if (!okSub(b.sub)) return json({ error:"bad subscription" }, 400);
      if (await isTester(env, b.walker)) return json({ ok:true, skipped:true });   // Éric = testeur : pas de rappels
      const old = await env.WOUAF.get(key, "json");
      if (!old && (await env.WOUAF.list({ prefix:"u:" })).keys.length >= MAX_USERS) return json({ error:"full" }, 403);
      await env.WOUAF.put(key, JSON.stringify({ sub: b.sub, sched: cleanSched(b.sched), cours: cleanCours(b.cours), vac: !!b.vac, walker: String(b.walker || "").slice(0, 30), state: cleanState(b.state), at: Date.now() }));
      return json({ ok:true });
    }
    const u = await env.WOUAF.get(key, "json");
    if (path === "/unregister"){ await env.WOUAF.delete(key); await env.WOUAF.delete("s:" + b.id); return json({ ok:true }); }
    if (!u) return json({ error:"unknown" }, 404);
    if (path === "/state"){
      u.state = cleanState(b.state);
      if (b.walker) u.walker = String(b.walker).slice(0, 30);
      await env.WOUAF.put(key, JSON.stringify(u));
      return json({ ok:true });
    }
    if (path === "/test"){
      const v = await vapid(env, false);
      const st = await push(env, v, u.sub, { title:"Wouaf Balades 🐾", body:`Ça marche ! Tu recevras tes rappels aux heures choisies.`, url: APP_URL, tag:"wouaf-test" });
      return json({ ok: st >= 200 && st < 300, status: st });
    }
    return json({ error:"not found" }, 404);
  },
  async scheduled(event, env, ctx){
    const t = event.scheduledTime || Date.now(), lt = local(t);
    // v4.9.24 : les trophées des mois finis ne se figent qu'une fois par jour (vers 4 h) : chaque passage les relisait (2 listes de la KV),
    // soit ~190 des 1 000 listes par jour du plan gratuit de Cloudflare. GET /honors les fige aussi à la demande (carte du 1er du mois).
    const daily = lt.h === 4 && lt.min < 15;
    ctx.waitUntil(Promise.all([run(env, t), getDuels(env, t), flairs(env, t), daily ? honorsAll(env, t) : null, stashTick(env, t).catch(() => {})]));
  }
};
