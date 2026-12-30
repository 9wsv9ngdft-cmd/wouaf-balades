// node petits.js <dossier> : les petits dessins posés sur le tableau (Roxy dans chaque état, les oiseaux), fond transparent
const { chromium } = require("playwright"), { rnd } = require("./scene"), out = process.argv[2];
const P = { m: "#a9592f", o: "#7d3b20", c: "#d08a55", b: "#f6ebdc", n: "#6d342c", t: "#4a2216", e: "#c98a2e" };
const L = `stroke="${P.t}" stroke-opacity=".55" stroke-width="1.3" stroke-linejoin="round" stroke-linecap="round"`;
const poils = (g, x0, y0, w, h, n, cl) => { const r = rnd(g); let s = `<g clip-path="url(#${cl})" opacity=".5" stroke-linecap="round">`; for (let i = 0; i < n; i++) { const x = x0 + r() * w, y = y0 + r() * h; s += `<path d="M${x.toFixed(1)} ${y.toFixed(1)} q2 2 ${(r() * 4 - 1).toFixed(1)} ${(4 + r() * 5).toFixed(1)}" stroke="${r() < .5 ? P.c : P.o}" stroke-width="${(1 + r() * 1.2).toFixed(1)}" fill="none"/>`; } return s + "</g>"; };
// tête de face : oreilles pliées, truffe brune, yeux ambre, collier à carreaux
const tete = (h, k = 0) => { // h : heureuse, attend, veut, dort
  const triste = h === "attend", yy = triste ? 1.5 : 0;
  let s = triste
    ? `<path d="M-15 -11 C-25 -10 -29 2 -25 13 C-19 12 -15 3 -13 -4Z M15 -11 C25 -10 29 2 25 13 C19 12 15 3 13 -4Z" fill="${P.o}" ${L}/>`
    : `<path d="M-12 -15 C-22 -22 -29 -15 -28 -3 C-22 -3 -16 -5 -12 -10Z M12 -15 C22 -22 29 -15 28 -3 C22 -3 16 -5 12 -10Z" fill="${P.o}" ${L}/>`;
  s += `<path d="M0 -20 C11 -20 18 -13 18 -3 C18 5 14 9 12 15 C9 21 4 23 0 23 C-4 23 -9 21 -12 15 C-14 9 -18 5 -18 -3 C-18 -13 -11 -20 0 -20Z" fill="${P.m}" ${L}/><path d="M-9 -15 C-4 -19 4 -19 9 -15 C6 -8 4 -2 3 4 H-3 C-4 -2 -6 -8 -9 -15Z" fill="${P.c}" opacity=".75"/>`;
  s += `<ellipse cx="0" cy="12" rx="11" ry="9" fill="${P.c}"/><path d="M-3 18 q3 3 6 0 l2 5 q-5 2 -10 0Z" fill="${P.b}" opacity=".7"/>`;
  s += `<path d="M-5 5.5 Q0 2.5 5 5.5 Q5.5 10 0 11.5 Q-5.5 10 -5 5.5Z" fill="${P.n}"/><ellipse cx="-1.6" cy="5.8" rx="1.6" ry=".9" fill="#d8a08c" opacity=".8"/>`;
  if (h === "heureuse" || h === "veut") s += `<path d="M-8 12.5 Q-4 17 0 13 Q4 17 8 12.5" fill="none" stroke="${P.t}" stroke-width="1.6" stroke-linecap="round"/>` + (h === "heureuse" ? `<path d="M-4 15.4 Q0 13.8 4 15.4 L3.6 ${22 + k} Q0 ${26 + k} -3.6 ${22 + k}Z" fill="#e8788a" ${L}/><path d="M0 16 v6" stroke="#b84a62" stroke-width="1"/>` : "");
  else s += `<path d="M-6 16 Q-3 13.5 0 13.5 Q3 13.5 6 16" fill="none" stroke="${P.t}" stroke-width="1.5" stroke-linecap="round"/>`;
  for (const g of [-1, 1]) s += h === "dort" ? `<path d="M${g * 12} -1 q${-g * 4} 3 ${-g * 7} 0" stroke="${P.t}" stroke-width="1.8" fill="none"/>` : `<ellipse cx="${g * 8.2}" cy="${-2 + yy}" rx="3.7" ry="${triste ? 3.1 : 3.8}" fill="${P.t}"/><ellipse cx="${g * 8.2}" cy="${-1.8 + yy}" rx="2.7" ry="${triste ? 2.3 : 2.9}" fill="${P.e}"/><circle cx="${g * 8.2}" cy="${-1.8 + yy}" r="1.7" fill="#20120c"/><circle cx="${g * 8.2 - 1}" cy="${-3 + yy}" r="1" fill="#fff"/><path d="M${g * 4.5} ${triste ? -9.5 : -8} q${g * 4} ${triste ? 1.5 : -2} ${g * 8} ${triste ? 4 : 2}" stroke="${P.o}" stroke-width="1.6" fill="none"/>`;
  return s; };
const collier = `<path d="M-14 0 Q0 8 14 0 L13 7 Q0 14 -13 7Z" fill="#2f7a78" ${L}/><path d="M-9 3 l1 6 M-2 5 v6 M5 5 l-1 6 M11 2.5 l-1 6" stroke="#d8503c" stroke-width="1.8"/><path d="M-13 3.5 Q0 10.5 13 3.5" stroke="#e8c060" stroke-width="1" fill="none"/><circle cx="0" cy="14" r="3" fill="#e8b84a" ${L}/>`;
const ombre = (x, y, r) => `<ellipse cx="${x}" cy="${y}" rx="${r}" ry="5" fill="#15241c" opacity=".3"/>`;
const assise = (h, q, k = 0) => { // assise de face, un peu de côté ; q : la queue
  return ombre(58, 100, 40) + `<path d="${q ? "M80 88 C96 88 104 76 101 62" : "M80 88 C98 90 108 84 111 72"}" stroke="${P.t}" stroke-opacity=".6" stroke-width="9.6" fill="none" stroke-linecap="round"/><path d="${q ? "M80 88 C96 88 104 76 101 62" : "M80 88 C98 90 108 84 111 72"}" stroke="${P.m}" stroke-width="7.4" fill="none" stroke-linecap="round"/>
<path id="p" d="M42 52 C38 62 35 72 33 82 C31 92 35 99 44 99 H78 C90 99 91 84 86 74 C82 65 77 60 73 52Z" fill="${P.m}" ${L}/><path d="M72 66 C86 70 92 84 86 95 C83 99 74 99 68 99 C62 90 62 74 72 66Z" fill="${P.m}" ${L}/><path d="M76 71 C84 76 87 84 83 91" stroke="${P.c}" stroke-width="3" fill="none" opacity=".7" stroke-linecap="round"/>
<path d="M49 58 C46 70 50 80 57 86 C64 80 68 70 65 58Z" fill="${P.b}"/><path d="M52 66 q2 5 4 6 M61 66 q-1 5 -3 7" stroke="#d8c0a4" stroke-width="1.2" fill="none"/>
<path d="M40 70 C39 80 40 90 39 96 C39 101 51 101 52 96 C52 88 52 80 50 72Z M61 72 C60 80 60 90 60 96 C61 101 73 101 73 96 C73 88 72 78 71 70Z" fill="${P.m}" ${L}/><path d="M39.5 95 C39 101 51.500 101 52 95 Q46 92 39.500 95Z M60 95 C61 101 73 101 73 95 Q66 92 60 95Z" fill="${P.b}"/><path d="M43 97 v2 M47.500 97 v2 M64 97 v2 M69 97 v2" stroke="${P.t}" stroke-width="1"/>
<clipPath id="cp"><path d="M42 52 C38 62 35 72 33 82 C31 92 35 99 44 99 H78 C90 99 91 84 86 74 C82 65 77 60 73 52Z"/></clipPath>${poils(5, 34, 56, 52, 36, 40, "cp")}
<g transform="translate(57 49)">${collier}</g><g transform="translate(57 ${h === "attend" ? 34 : 31}) scale(1.16) rotate(${h === "veut" ? -7 : 0})">${tete(h, k)}</g>`; };
const coucheeF = f => ombre(56, 98, 48) + `<path d="M96 92 C106 90 112 94 110 98" stroke="${P.o}" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M34 98 C30 78 48 66 72 68 C94 70 104 82 101 98Z" fill="${P.m}" ${L}/><clipPath id="cp"><path d="M34 98 C30 78 48 66 72 68 C94 70 104 82 101 98Z"/></clipPath>${poils(6, 40, 68, 60, 28, 40, "cp")}<path d="M78 76 C94 78 101 88 97 98 H74 C70 90 70 80 78 76Z" fill="${P.m}" ${L}/><path d="M8 92 C6 99 14 100 20 100 H46 L48 90Z" fill="${P.m}" ${L}/><path d="M8 93 C6 99 12 100 18 100 L20 91Z" fill="${P.b}"/><path d="M52 92 h32 q8 0 8 8 h-40Z" fill="${P.m}" ${L}/>
<g transform="translate(44 78) rotate(12)">${collier}</g><g transform="translate(36 ${74 + f}) scale(1.1)">${tete("attend")}</g>`;
const laisse = `<path d="M46 47 C28 52 18 66 22 84 C24 96 12 98 8 92" stroke="#b8342c" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M46 47 C58 53 70 50 74 44" stroke="#b8342c" stroke-width="3.4" fill="none" stroke-linecap="round"/><circle cx="76" cy="42" r="3.4" fill="none" stroke="#c9a040" stroke-width="2"/>`;
const patte = (x, y, a, s) => `<g transform="translate(${x} ${y}) rotate(${a}) scale(${s} ${s * .62})" fill="#4c3428" opacity=".62"><ellipse cx="0" cy="3" rx="4.600" ry="3.800"/><circle cx="-5" cy="-2" r="1.900"/><circle cx="-1.800" cy="-4.600" r="2"/><circle cx="1.900" cy="-4.600" r="2"/><circle cx="5" cy="-2" r="1.900"/></g>`;
const gamelle = ombre(34, 99, 24) + `<path d="M14 84 H54 L59 99 H9Z" fill="#3f86a8" ${L}/><ellipse cx="34" cy="84" rx="20" ry="5" fill="#2a5a74" ${L}/><path d="M17 84 q17 -7 34 0 q-17 5 -34 0Z" fill="#8a5434"/><path d="M29 93 h10" stroke="#f4ead8" stroke-width="3.400" stroke-linecap="round"/><circle cx="28.500" cy="91.800" r="2" fill="#f4ead8"/><circle cx="28.500" cy="94.600" r="2" fill="#f4ead8"/><circle cx="39.500" cy="91.800" r="2" fill="#f4ead8"/><circle cx="39.500" cy="94.600" r="2" fill="#f4ead8"/><circle cx="72" cy="94" r="6" fill="#d6de4a" ${L}/><path d="M67.500 90.500 q4 3 2 9" stroke="#fff" stroke-width="1.200" fill="none"/>` + [[84, 84, 70, 1], [76, 72, 60, .92], [90, 64, 62, .85], [84, 53, 48, .78], [97, 46, 55, .72], [94, 36, 40, .66], [104, 30, 50, .6]].map(a => patte(...a)).join("");
const dodo = k => `<ellipse cx="35" cy="${37}" rx="33" ry="7" fill="#15141c" opacity=".3"/><path d="M4 30 C4 22 14 20 35 20 C56 20 66 22 66 30 C66 40 56 42 35 42 C14 42 4 40 4 30Z" fill="#6f7f9a" ${L}/><path d="M10 ${28 - k} C12 ${13 - k} 28 ${9 - k} 42 ${11 - k} C56 ${13 - k} 62 22 58 31 C50 37 16 37 10 ${28 - k}Z" fill="${P.m}" ${L}/><path d="M34 ${13 - k} C48 ${13 - k} 56 20 55 28" stroke="${P.c}" stroke-width="2.400" fill="none" opacity=".8" stroke-linecap="round"/><path d="M58 30 C50 38 34 38 28 34" stroke="${P.o}" stroke-width="4.600" fill="none" stroke-linecap="round"/><g transform="translate(20 27) rotate(-14) scale(.6)">${tete("dort")}</g><path d="M4 32 C6 41 20 43 35 43 C52 43 64 41 66 32 C60 37 50 38 35 38 C20 38 10 37 4 32Z" fill="#8a9ab4" ${L}/>`;

// ---- oiseaux : une même silhouette, taille, queue et couleurs de chaque espèce (pattes en 40,54)
const O = {
  pie: { d: "#1d2430", v: "#fbfaf4", a: "#2c5a86", q: 30, s: 1.12, bec: "#1b1b20", ep: "#fbfaf4", tete: "#171c26" },
  tourterelle: { d: "#cdb6a2", v: "#e6d5c8", a: "#a99482", q: 17, s: 1.08, bec: "#3c3438", tete: "#d9c4b6", col: "#33292a", oeil: "#a8322c" },
  ramier: { d: "#8494aa", v: "#c9a0a8", a: "#6c7c94", q: 15, s: 1.2, bec: "#e0964a", tete: "#76879e", col: "#f4f2ea", ail: "#f4f2ea" },
  rougegorge: { d: "#8c7352", v: "#efe6d4", a: "#775f42", q: 10, s: .84, bec: "#3a2e28", masque: "#e0682c" },
  merle: { d: "#23222a", v: "#2c2a32", a: "#17171d", q: 16, s: 1, bec: "#f0a020", cercle: "#f0a020" },
  merlette: { d: "#5f4a38", v: "#86694e", a: "#4a392b", q: 16, s: 1, bec: "#8a6a3a" },
  mesangebleue: { d: "#7c9a5a", v: "#f2d94c", a: "#3f7fc0", q: 10, s: .78, bec: "#2c3038", tete: "#f6f6ee", calotte: "#3f7fc0", trait: "#20304c", ail: "#f4f4ea" },
  mesange: { d: "#6f8a4e", v: "#f0d648", a: "#5a7a9a", q: 11, s: .84, bec: "#1e1e22", tete: "#1b1d24", joue: "#fbfaf4", cravate: "#1b1d24", ail: "#f4f4ea" },
  moineau: { d: "#94663c", v: "#d8ccb8", a: "#6a4528", q: 10, s: .86, bec: "#33302e", calotte: "#85868a", cravate: "#2c2624", ail: "#f2ead8", rayes: 1 },
  corneille: { d: "#1c1d24", v: "#24252e", a: "#121319", q: 15, s: 1.24, bec: "#121216" },
  geai: { d: "#c99a80", v: "#dab49c", a: "#2a2a32", q: 16, s: 1.12, bec: "#22222a", ail: "#3f8fd0", trait2: "#1c1c22" },
  etourneau: { d: "#2a2c3c", v: "#33364a", a: "#4a4034", q: 8, s: .96, bec: "#d8a83c", points: 1 },
  pinson: { d: "#9a6448", v: "#d8937a", a: "#3a3436", q: 13, s: .86, bec: "#5a6a80", calotte: "#6f8aa4", ail: "#f6f4ec" },
  verdier: { d: "#8a9c3e", v: "#b4bc52", a: "#6a7a34", q: 10, s: .88, bec: "#e0c4a8", ail: "#f0dc3c" },
  chardonneret: { d: "#b98c5c", v: "#f0e4d0", a: "#1e1c20", q: 10, s: .82, bec: "#ecd8c0", masque: "#c8322c", calotte: "#1e1c20", ail: "#f2cc30" },
  perruche: { d: "#58b43c", v: "#9ad65a", a: "#3f9a34", q: 32, s: 1.06, bec: "#d83a30", col: "#d06a88" },
  picvert: { d: "#6f9a3c", v: "#ccd6a0", a: "#587c30", q: 13, s: 1.14, bec: "#4c4c50", calotte: "#cc2e28", trait: "#1e1e22", long: 1 },
  epeiche: { d: "#1f1f26", v: "#f0e8da", a: "#1f1f26", q: 11, s: 1, bec: "#3a3a40", ail: "#fbfaf4", ventre: "#d0342c", joue: "#fbfaf4", long: 1 },
  troglodyte: { d: "#8a5a34", v: "#c49c70", a: "#6e4424", q: 7, s: .72, bec: "#5a4028", haut: 1, rayes: 1 },
  faisan: { d: "#a8582a", v: "#b4642e", a: "#8a4a26", q: 36, s: 1.24, bec: "#e4dcc0", tete: "#1f4a40", masque: "#c8302a", col: "#fbfaf4", points: 1 },
  oiseau: { d: "#8d7a62", v: "#e2d6c0", a: "#6f5f4c", q: 12, s: .92, bec: "#4a4038" },
};
const oiseau = (k, c) => { const S = `stroke="#2a2026" stroke-opacity=".5" stroke-width="1.200" stroke-linejoin="round" stroke-linecap="round"`, tq = c.tete || c.d, r = rnd(k.length * 31);
  let s = `<g transform="translate(46 55) scale(${c.s})"><path d="M-3 -9 l-1 9 M4 -9 l1 9 M-7 0 h6 M2 0 h6" stroke="#8a5a48" stroke-width="1.700" fill="none" stroke-linecap="round"/>`;
  s += c.haut ? `<path d="M9 -20 L17 -34 L21 -31 L14 -15Z" fill="${c.a}" ${S}/>` : `<path d="M8 -19 L${12 + c.q * .92} ${-10 + c.q * .28} L${8 + c.q * .92} ${-5 + c.q * .3} L4 -11Z" fill="${c.a}" ${S}/>`;
  s += `<path d="M-15 -24 C-17 -12 -8 -6 1 -7 C10 -8 16 -14 14 -20 C10 -30 0 -33 -8 -32Z" fill="${c.v}" ${S}/>` + (c.ventre ? `<path d="M0 -7 C8 -8 13 -11 14 -16 C8 -14 3 -12 0 -7Z" fill="${c.ventre}"/>` : "");
  if (c.points) for (let i = 0; i < 18; i++) s += `<circle cx="${(-10 + r() * 20).toFixed(1)}" cy="${(-25 + r() * 15).toFixed(1)}" r=".9" fill="#f0e4c8" opacity=".85"/>`;
  s += `<path d="M-7 -28 C2 -32 13 -26 19 -13 C10 -11 -1 -13 -5 -20Z" fill="${c.ep || c.d}" ${S}/><path d="M-1 -24 C7 -25 14 -20 20 -11 C11 -9 3 -12 -1 -18Z" fill="${c.a}" ${S}/>`;
  if (c.ail) s += `<path d="M2 -21 q7 0 12 6" stroke="${c.ail}" stroke-width="2.800" fill="none"/>`;
  if (c.rayes) s += `<path d="M-4 -26 l5 4 M1 -27 l6 5 M6 -26 l6 6" stroke="${c.a}" stroke-width="1.400"/>`;
  s += `<path d="M-18 -33 C-19 -41 -11 -45 -5 -42 C1 -39 1 -31 -3 -27 C-8 -23 -16 -25 -18 -33Z" fill="${tq}" ${S}/>`;
  if (c.masque) s += `<path d="M-18 -33 C-18 -39 -13 -41 -10 -38 C-7 -34 -5 -28 -5 -22 C-9 -16 -15 -18 -15.500 -24 C-17 -27 -18 -30 -18 -33Z" fill="${c.masque}" ${k === "faisan" ? `transform="translate(-6 -16) scale(.62)"` : k === "chardonneret" ? `transform="translate(-7 -13) scale(.6)"` : ""}/>`;
  if (c.calotte) s += `<path d="M-17.500 -36 C-16 -42 -10 -44.500 -5 -42 C-1 -40 0 -36 0 -33 C-6 -37 -12 -38 -17.500 -36Z" fill="${c.calotte}"/>`;
  if (c.joue) s += `<ellipse cx="-7" cy="-31.500" rx="5" ry="3.700" fill="${c.joue}"/>`;
  if (c.trait) s += `<path d="M-18 -34 L-1 -34" stroke="${c.trait}" stroke-width="1.800"/>`;
  if (c.trait2) s += `<path d="M-16 -29 l5 3" stroke="${c.trait2}" stroke-width="2.600" stroke-linecap="round"/>`;
  if (c.col) s += `<path d="M-14 -25.500 Q-6 -22 -1 -29" stroke="${c.col}" stroke-width="2.200" fill="none"/>`;
  if (c.cravate) s += `<path d="M-15 -27 C-13 -22 -11 -16 -9 -11" stroke="${c.cravate}" stroke-width="3" fill="none"/>`;
  s += `<path d="M-17 -36 L${c.long ? -29 : -24} -32.500 L-17 -31Z" fill="${c.bec}" ${S}/><circle cx="-12" cy="-35" r="2.200" fill="${c.oeil || "#15131a"}" ${c.cercle ? `stroke="${c.cercle}" stroke-width="1.200"` : ""}/><circle cx="-12.700" cy="-35.700" r=".8" fill="#fff"/></g>`;
  return s; };

const D = { roxy_heureuse1: [116, 106, assise("heureuse", 1, 0)], roxy_heureuse2: [116, 106, assise("heureuse", 0, 1.5)], roxy_attend: [116, 106, coucheeF(0)], roxy_veut: [116, 106, assise("veut", 1) + laisse], roxy_balade: [116, 106, gamelle], roxy_dodo1: [70, 46, dodo(0)], roxy_dodo2: [70, 46, dodo(1.6)] };
for (const k in O) D["o_" + k] = [96, 60, oiseau(k, O[k])];
// ---- ce que voit la caméra de dehors : quelqu'un (jamais reconnaissable, de dos), un objet posé, un chat, un autre animal (des traces)
const visiteur = `<ellipse cx="30" cy="93" rx="21" ry="4" fill="#15241c" opacity=".3"/><path d="M22 60 L20 90 M36 60 L39 90" stroke="#3d4a66" stroke-width="9" stroke-linecap="round"/><path d="M14 91 h9 M36 91 h9" stroke="#4a3026" stroke-width="5" stroke-linecap="round"/>
<path d="M15 66 C13 46 15 32 29 31 C43 32 46 46 44 66 Q29 71 15 66Z" fill="#c9873a" ${L}/><path d="M29 34 V68" stroke="#96602a" stroke-width="1.400"/><path d="M17 38 C10 46 9 54 11 62 M42 38 C49 46 50 54 48 62" stroke="#b87a34" stroke-width="7" fill="none" stroke-linecap="round"/><circle cx="11.500" cy="65" r="3.200" fill="#e0b08c"/><circle cx="47.500" cy="65" r="3.200" fill="#e0b08c"/>
<circle cx="29" cy="20" r="11" fill="#5a4030" ${L}/><path d="M17 19 C16 6 42 6 41 19 Q29 23 17 19Z" fill="#7c3f4e" ${L}/><circle cx="29" cy="7.500" r="3.400" fill="#d8a0a8"/><path d="M18 30 Q29 37 40 30 L41 36 Q29 42 17 36Z" fill="#7c3f4e" ${L}/>`;
const colis = `<ellipse cx="24" cy="35" rx="22" ry="4" fill="#15241c" opacity=".3"/><path d="M4 13 L30 16 V37 L4 32Z" fill="#cf9f66" ${L}/><path d="M30 16 L45 11 V30 L30 37Z" fill="#ad7c48" ${L}/><path d="M4 13 L20 8.500 L45 11 L30 16Z" fill="#e4bd88" ${L}/><path d="M14 14.200 L30 9.500 L34 10 L19 14.800 V21 L14 20.200Z" fill="#f3e2bd"/>`;
const chat = `<ellipse cx="31" cy="51" rx="25" ry="4" fill="#15241c" opacity=".3"/><path d="M44 46 C58 48 62 36 55 28" stroke="${P.t}" stroke-opacity=".6" stroke-width="7.400" fill="none" stroke-linecap="round"/><path d="M44 46 C58 48 62 36 55 28" stroke="#7f8088" stroke-width="5.400" fill="none" stroke-linecap="round"/>
<path d="M18 26 C14 38 13 46 16 51 H45 C49 42 42 28 32 25Z" fill="#8d8e96" ${L}/><path d="M20 30 C18 40 20 46 25 50 C30 44 30 36 28 29Z" fill="#f0ece4"/><path d="M36 32 q5 1 8 5 M38 38 q5 1 8 4" stroke="#62636c" stroke-width="2" fill="none"/>
<path d="M12 14 L13 3 L20 8 H26 L33 3 L34 14 C35 23 29 28 23 28 C17 28 11 23 12 14Z" fill="#8d8e96" ${L}/><path d="M20 9 v4 M23 8.500 v5 M26 9 v4" stroke="#62636c" stroke-width="1.600"/><ellipse cx="23" cy="22.500" rx="5.500" ry="4" fill="#f0ece4"/><path d="M21.500 20 h3 l-1.500 1.800Z" fill="#c87a80"/>${[18, 28].map(x => `<ellipse cx="${x}" cy="16" rx="2.500" ry="2.800" fill="#b8c65a"/><ellipse cx="${x}" cy="16" rx=".9" ry="2.300" fill="#17151a"/>`).join("")}<path d="M17 23 l-7 -1 M17 24.500 l-6 2 M29 23 l7 -1 M29 24.500 l6 2" stroke="#fff" stroke-width=".8" opacity=".8"/>`;
const traces = [[8, 40, 60, .9], [20, 27, 60, .9], [34, 32, 62, .9], [46, 19, 60, .9], [60, 23, 62, .9], [72, 11, 60, .9]].map(a => patte(...a)).join("");
Object.assign(D, { v_personne: [60, 98, visiteur], v_colis: [48, 40, colis], v_chat: [62, 56, chat], v_animal: [84, 50, traces] });
module.exports = D;
if (require.main === module) (async () => {
  const b = await chromium.launch();
  for (const [q, dpr] of [["", 1], ["grand/", 4]]) { require("fs").mkdirSync(`${out}/${q}`, { recursive: true });
    const p = await b.newPage({ deviceScaleFactor: dpr });
    for (const n in D) { const [w, h, s] = D[n]; await p.setViewportSize({ width: w, height: h });
      await p.setContent(`<style>body{margin:0;background:transparent}svg{display:block}</style><svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${s}</svg>`);
      await p.screenshot({ path: `${out}/${q}${n}.png`, omitBackground: true }); } }
  await b.close();
})();
