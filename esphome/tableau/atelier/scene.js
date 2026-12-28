// 🏠 La maison en coupe : dessin de base (SVG 800 × 480), avant la peinture (peindre.py).
// Mise en page de la maquette choisie par Eric le 26/12/2026 : jardin à gauche, maison à droite, un objet connecté par endroit.
const rnd = seed => { let a = seed; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
const pick = (r, l) => l[Math.floor(r() * l.length)];
const el = (x, y, rx, ry, c, o = 1, rot = 0) => `<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="${rx.toFixed(1)}" ry="${ry.toFixed(1)}" fill="${c}" opacity="${o.toFixed(2)}"${rot ? ` transform="rotate(${rot.toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})"` : ""}/>`;
const grad = (id, stops, v = 1) => `<linearGradient id="${id}" x1="0" y1="0" x2="${v ? 0 : 1}" y2="${v ? 1 : 0}">${stops.map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join("")}</linearGradient>`;
const rgrad = (id, stops) => `<radialGradient id="${id}">${stops.map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join("")}</radialGradient>`;

const PAL = {
  matin: { sky: ["#8fb3d6", "#f0c9b4", "#fbe6c4"], far: "#a9b3c9", hill: ["#b5bf9a", "#93a878"], field: "#d9c98c", grass: ["#8fb068", "#6d9250"], gl: "#e6dc96", gd: "#4f7448", tree: ["#4d7146", "#6f9554", "#a8bd6a", "#e0d28a"], trunk: "#6a4e40", water: ["#f0cdb8", "#8fa9c0"], path: "#e9d5ae", dim: 0, glow: .0, sun: [250, 262, "#ffe0a0"], cloud: ["#fff1dc", "#d9b3b4"] },
  jour:  { sky: ["#4f94d4", "#93c3e8", "#e4eee6"], far: "#8fabc9", hill: ["#a4bd88", "#7fa364"], field: "#e2cf7e", grass: ["#8dbb55", "#639640"], gl: "#d8df78", gd: "#3f7440", tree: ["#3a6b3c", "#5c9145", "#8fb84f", "#cfdb74"], trunk: "#6b4a38", water: ["#a9d0ea", "#5f93b8"], path: "#ecdcb2", dim: 0, glow: 0, sun: [286, 74, "#fff3c0"], cloud: ["#ffffff", "#b9c9dd"] },
  soir:  { sky: ["#54568f", "#c9819a", "#ffbf80"], far: "#7d75a0", hill: ["#8a8296", "#6b7568"], field: "#c79a6c", grass: ["#71864f", "#4f6b48"], gl: "#d8a868", gd: "#364f44", tree: ["#2f4a40", "#4c6844", "#8a7f4a", "#dc9a5c"], trunk: "#4c3638", water: ["#f0a884", "#6a6496"], path: "#cfa98c", dim: .34, glow: .5, sun: [250, 300, "#ffd08a"], cloud: ["#ffc79a", "#94709a"] },
  nuit:  { sky: ["#0d1a3e", "#1f3868", "#3f5d8c"], far: "#2c4068", hill: ["#2e4664", "#26403f"], field: "#3c5058", grass: ["#2f4e4a", "#223c3a"], gl: "#5f8078", gd: "#162c30", tree: ["#12282e", "#1d3b3a", "#2f5450", "#5b7f86"], trunk: "#2b2a38", water: ["#4a6c9c", "#1a2f58"], path: "#5b6a80", dim: .62, glow: .85, moon: [286, 72], cloud: ["#5a74a4", "#1b2e58"] },
};
const mix = (a, b, t) => "#" + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, "0")).join("");

function fond(moment, ciel, lines) {
  const P = JSON.parse(JSON.stringify(PAL[moment])), night = moment === "nuit", bad = ciel !== "clair", neige = ciel === "neige";
  if (bad) {
    const g = night ? "#26324a" : moment === "soir" ? "#7d7088" : "#a9b2ba", k = ciel === "pluie" ? .72 : .55;
    P.sky = P.sky.map(c => mix(c, g, k)); P.far = mix(P.far, g, .5); P.cloud = [mix(P.cloud[0], g, .3), mix(P.cloud[1], "#5d6878", night ? .2 : .45)]; P.water = P.water.map(c => mix(c, g, .5));
    P.hill = P.hill.map(c => mix(c, g, .3)); P.grass = P.grass.map(c => mix(c, "#5f7468", night ? 0 : .22)); P.gl = mix(P.gl, "#8fa080", .4); P.field = mix(P.field, g, .3);
  }
  if (neige) { const w = night ? "#8fa3c8" : moment === "soir" ? "#d9c0cc" : "#f1f3f6", s = night ? "#5a7098" : "#c3cfde"; P.hill = [mix(P.hill[0], w, .75), mix(P.hill[1], w, .7)]; P.field = w; P.grass = [w, s]; P.gl = w; P.gd = mix(s, "#7f93a8", .4); P.path = mix(w, "#c9b8a8", .35); P.tree = [P.tree[0], mix(P.tree[1], w, .25), mix(P.tree[2], w, .6), w]; }
  const ink = lines ? (night ? "rgba(16,16,30,.75)" : "rgba(58,42,40,.8)") : (night ? "rgba(16,18,34,.35)" : "rgba(80,58,60,.32)");
  let o = "";
  const r = rnd(7);
  // ciel
  o += `<rect width="800" height="480" fill="url(#sky)"/>`;
  if (P.sun && !bad) o += `<circle cx="${P.sun[0]}" cy="${P.sun[1]}" r="150" fill="url(#halo)"/><circle cx="${P.sun[0]}" cy="${P.sun[1]}" r="17" fill="${mix(P.sun[2], "#ffffff", .55)}"/>`;
  if (P.moon) { if (!bad) { for (let i = 0; i < 70; i++) o += el(r() * 800, r() * 230, .7 + r() * 1.3, .7 + r() * 1.3, "#fff6d8", .4 + r() * .6); } o += `<circle cx="${P.moon[0]}" cy="${P.moon[1]}" r="120" fill="url(#halo)" opacity="${bad ? .35 : 1}"/>`; if (!bad) o += `<circle cx="${P.moon[0]}" cy="${P.moon[1]}" r="17" fill="#fdf4d4"/><circle cx="${P.moon[0] - 5}" cy="${P.moon[1] - 3}" r="4" fill="#e6dcbc" opacity=".6"/><circle cx="${P.moon[0] + 5}" cy="${P.moon[1] + 6}" r="3" fill="#e6dcbc" opacity=".5"/>`; }
  // nuages : ventre à l'ombre, sommet éclairé
  const nu = bad ? [[60, 40, 1.5], [200, 95, 1.3], [330, 36, 1.6], [470, 78, 1.2], [620, 34, 1.7], [760, 88, 1.4], [120, 150, 1.1], [300, 170, 1], [20, 100, 1.2], [560, 10, 1.5], [250, 10, 1.5]] : [[92, 138, .8], [356, 58, 1.05], [676, 40, .95], [276, 196, .6], [30, 208, .5], [784, 128, .6]];
  o += `<g filter="url(#b3)">`;
  for (const [x, y, s] of nu) { const q = rnd(x * 7 + y);
    for (let i = 0; i < 9; i++) o += el(x + (q() - .5) * 110 * s, y + 7 * s + q() * 8 * s, (18 + q() * 20) * s, (6 + q() * 6) * s, P.cloud[1], .55);
    for (let i = 0; i < 16; i++) { const u = (q() - .5) * 2; o += el(x + u * 48 * s, y - (1 - u * u) * 14 * s * q(), (11 + q() * 15) * s, (6 + q() * 8) * s, P.cloud[0], .6); } }
  o += `</g>`;
  // lointain : collines, clocher, peupliers
  o += `<path d="M0 306 C70 282 140 292 210 286 C300 276 420 290 540 280 C660 272 740 284 800 278 V420 H0Z" fill="${P.far}"/>`;
  o += `<path d="M0 326 C80 304 170 312 260 318 C420 328 640 300 800 312 V430 H0Z" fill="url(#hill)"/>`;
  o += `<path d="M0 338 C60 326 130 330 200 336 L200 350 C120 344 60 346 0 352Z" fill="${P.field}"/><path d="M210 330 C250 326 290 328 330 332 V344 C290 340 250 340 210 342Z" fill="${mix(P.field, P.hill[1], .4)}"/>`;
  o += `<g fill="${mix(P.far, "#6a6078", .35)}"><path d="M196 312 V292 L201 274 L206 292 V312Z"/><path d="M206 312 V300 L216 294 L228 300 V312Z"/><path d="M180 312 v-8 l8 -5 l8 5 v8Z"/></g><path d="M206 300 L216 294 L229 300Z M179 304 l9 -6 l9 6Z" fill="${mix("#b8694e", P.far, .4)}"/>`;
  for (const [x, h] of [[236, 60], [250, 74], [263, 66], [277, 82], [290, 70], [786, 64], [798, 78], [4, 44], [14, 52]]) { const q = rnd(x);
    for (let i = 0; i < 34; i++) { const t = q(); o += el(x + (q() - .5) * 9 * Math.sin(Math.PI * (t * .9 + .08)), 332 - t * h, 2.6 + q() * 2.6, 4 + q() * 4, q() < .35 ? mix(P.tree[2], P.far, .3) : mix(P.tree[1], P.far, .35), .85); } }
  // prairie
  o += `<path d="M0 356 C80 342 190 346 330 356 L800 356 V480 H0Z" fill="url(#grass)"/>`;
  const q = rnd(21);
  for (let i = 0; i < 520; i++) { const y = 352 + Math.pow(q(), .8) * 126, k = (y - 340) / 140; o += el(q() * 800, y, (4 + q() * 9) * k + 2, (1.2 + q() * 2) * k + .8, pick(q, [P.gl, P.gd, P.grass[0], P.grass[1], P.gl]), .3 + q() * .35, (q() - .5) * 30); }
  // allée de la porte vers l'avant
  o += `<path d="M744 408 C742 430 690 436 600 442 C500 450 420 462 380 482 H520 C560 464 640 456 720 448 C780 442 792 424 790 408Z" fill="${P.path}"/>`;
  for (let i = 0; i < 60; i++) { const t = q(); o += el(760 - t * 330, 424 + t * 46 + (q() - .5) * 14, 4 + q() * 8, 1.5 + q() * 1.5, pick(q, [mix(P.path, "#ffffff", night ? .1 : .4), mix(P.path, "#8a6f7a", .35)]), .5); }
  // mare aux nymphéas
  o += `<path d="M-6 440 C30 420 120 418 200 426 C280 434 318 450 300 468 C290 480 260 486 240 490 H-6Z" fill="url(#water)"/>`;
  o += `<g clip-path="url(#mare)">`;
  for (let i = 0; i < 150; i++) o += el(q() * 310, 424 + q() * 60, 8 + q() * 20, .9 + q() * 1.5, pick(q, [P.water[0], P.water[1], P.sky[2], P.tree[1], P.sky[0]]), .3 + q() * .3);
  if (!neige) for (const [x, y, s] of [[40, 446, 1], [66, 452, .8], [120, 440, .7], [150, 462, 1.2], [182, 456, .9], [226, 444, .7], [250, 464, 1.1], [88, 470, 1.2], [18, 466, 1.1]]) { o += el(x, y, 13 * s, 4 * s, mix(P.tree[1], P.water[1], .2)) + el(x - 3 * s, y - 1, 8 * s, 2 * s, P.tree[2], .8); if (s > .85) { const c = night ? "#a99ac4" : "#f2b7c6"; o += el(x + 2, y - 4 * s, 4.4 * s, 3 * s, c) + el(x + 2, y - 5.4 * s, 2.4 * s, 2 * s, night ? "#d8cfe8" : "#fff0ee"); } }
  o += `</g>`;
  o += `<path d="M-6 440 C30 420 120 418 200 426 C280 434 318 450 300 468" fill="none" stroke="${P.gd}" stroke-width="3" opacity=".5"/>`;
  // roseaux, iris au bord
  if (!neige) for (let i = 0; i < 46; i++) { const x = i < 26 ? 270 + q() * 46 : q() * 40, y = i < 26 ? 470 : 446, h = 14 + q() * 26; o += `<path d="M${x} ${y} q${(q() - .5) * 8} ${-h * .6} ${(q() - .5) * 14} ${-h}" stroke="${pick(q, [P.tree[1], P.tree[2], P.gd])}" stroke-width="1.8" fill="none"/>`; if (q() < .4) o += el(x + (q() - .5) * 8, y - h, 3, 3.6, night ? "#6a6ab0" : "#7c6cc8"); }
  // l'arbre et sa branche (caméra)
  o += `<path d="M84 388 C90 350 88 320 82 288 C78 268 70 250 58 234 M85 312 C92 290 106 276 122 264 M83 296 C84 262 92 232 100 210" stroke="${P.trunk}" stroke-width="11" fill="none" stroke-linecap="round"/><path d="M80 384 C84 350 83 324 79 296" stroke="${mix(P.trunk, P.tree[3], .45)}" stroke-width="3" fill="none"/>`;
  o += `<path d="M74 390 C80 384 94 384 104 392Z" fill="${P.trunk}"/>`;
  const f = rnd(55), cl = [[56, 206, 34], [98, 178, 40], [140, 202, 34], [38, 236, 26], [84, 222, 36], [128, 232, 28], [160, 228, 20], [66, 170, 24], [120, 158, 24]];
  for (let k = 0; k < 4; k++) for (const [x, y, s] of cl) for (let i = 0; i < (k === 0 ? 24 : 20); i++) { const a = f() * 6.28, d = Math.sqrt(f()) * s; const lx = -.45, ly = -.8, L = (Math.cos(a) * lx + Math.sin(a) * ly) * d / s; if (k > 1 && L < .05 + k * .1) continue; o += el(x + Math.cos(a) * d, y + Math.sin(a) * d * .85, 4 + f() * 5, 3 + f() * 4, P.tree[Math.min(3, k + (f() < .2 ? 1 : 0))], .9, f() * 180); }
  o += `<path d="M112 270 C130 266 160 268 206 262" stroke="${P.trunk}" stroke-width="6" fill="none" stroke-linecap="round"/><path d="M116 268 C132 264 160 266 200 261" stroke="${mix(P.trunk, P.tree[3], .4)}" stroke-width="1.6" fill="none"/>`;
  for (let i = 0; i < 16; i++) o += el(196 + f() * 24, 254 + f() * 14, 4 + f() * 3, 2.4 + f() * 2, pick(f, [P.tree[1], P.tree[2]]), .95, f() * 180);
  if (neige) o += `<path d="M118 265 C140 261 170 263 204 258" stroke="${P.gl}" stroke-width="3.4" fill="none" stroke-linecap="round"/>`;
  // caméra à oiseaux
  o += `<rect x="124" y="246" width="26" height="18" rx="4" fill="${night ? "#9aa3b4" : "#f2eee4"}" stroke="${ink}" stroke-width="1.2"/><circle cx="139" cy="255" r="6" fill="#27313f"/><circle cx="137" cy="253" r="1.8" fill="#9fc0dc"/><path d="M122 246 h30 l-4 -5 h-22Z" fill="${night ? "#6f5a50" : "#b98a62"}"/>`;
  // la pluie tombe dehors, derrière la maison
  const pl = rnd(12);
  if (ciel === "pluie") for (let i = 0; i < 240; i++) { const x = pl() * 830, y = pl() * 470, l = 10 + pl() * 16; o += `<path d="M${x} ${y} l${-l * .28} ${l}" stroke="${night ? "#9fb4d8" : "#eef4f8"}" stroke-width="1" opacity="${(.16 + pl() * .28).toFixed(2)}"/>`; }
  // ---- la maison
  o += maison(P, moment, neige, ink, lines);
  // massifs au pied de la maison et grimpants
  const m = rnd(91), fl = night ? ["#7a5f98", "#8a5a78", "#6f7fb0", "#a89ab8"] : neige ? [P.gl, P.gl, P.gd] : ["#e0526a", "#f08aa0", "#f7d2d8", "#c86ab0", "#f2c14a", "#fff3e6"];
  for (let i = 0; i < 330; i++) { const x = 304 + m() * 430, h = m(); o += el(x, 418 - h * 15 * (x < 330 ? 2 : 1) + m() * 5, 3 + m() * 4, 2 + m() * 3, pick(m, [P.tree[0], P.tree[1], P.tree[2]]), .95, m() * 180); }
  for (let i = 0; i < 190; i++) { const x = 304 + m() * 430; o += el(x, 414 - m() * 16, 1.8 + m() * 2, 1.6 + m() * 1.8, pick(m, fl), .95); }
  for (let i = 0; i < 260; i++) { const t = m(), w = 13 * (1 - t * .55); o += el(320 + (m() - .5) * 2 * w, 406 - t * 218, 3 + m() * 3.4, 2.4 + m() * 2.6, m() < .26 ? pick(m, fl) : pick(m, [P.tree[0], P.tree[1], P.tree[2]]), .95, m() * 180); }
  for (let i = 0; i < 110; i++) { const x = 560 + m() * 230; if (x > 726) continue; o += el(x, 426 + m() * 5 - (x - 560) * .02, 1.2 + m(), 4 + m() * 3, pick(m, night ? ["#4f4c88", "#6a62a0"] : ["#8d78c8", "#a894dc", "#6f5ab0"]), neige ? .25 : .85, (m() - .5) * 26); }
  if (!neige && !night) for (let i = 0; i < 90; i++) { const x = 130 + m() * 200, y = 372 + m() * 42; o += el(x, y, 1.6 + m() * 1.5, 1.5 + m(), pick(m, ["#e2452f", "#f0664a", "#fff3e0", "#f2c14a"]), .9); }
  return svg(o, P, moment, ciel);
}

function svg(body, P, moment, ciel) {
  const hc = moment === "nuit" ? "#c8dcff" : P.sun ? P.sun[2] : "#ffffff";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="480" viewBox="0 0 800 480"><defs>${grad("sky", [[0, P.sky[0]], [.38, P.sky[1]], [.68, P.sky[2]]])}${grad("hill", [[0, P.hill[0]], [1, P.hill[1]]])}${grad("grass", [[0, P.grass[0]], [1, P.grass[1]]])}${grad("water", [[0, P.water[0]], [1, P.water[1]]])}${rgrad("halo", [[0, hc, .9], [.18, hc, .5], [1, hc, 0]])}${rgrad("lamp", [[0, "#ffd890", 1], [.5, "#ffb860", .5], [1, "#ff9a40", 0]])}${grad("jourin", [[0, "#fff8e0", .5], [1, "#fff8e0", 0]], 0)}
<clipPath id="mare"><path d="M-6 440 C30 420 120 418 200 426 C280 434 318 450 300 468 C290 480 260 486 240 490 H-6Z"/></clipPath><filter id="b3"><feGaussianBlur stdDeviation="2.4"/></filter><filter id="b8"><feGaussianBlur stdDeviation="7"/></filter></defs>${body}</svg>`;
}

function maison(P, moment, neige, ink, lines) {
  const night = moment === "nuit", soir = moment === "soir", r = rnd(33); let o = "";
  const wall = night ? "#75727f" : soir ? "#d3a88c" : "#ecd9b8", wall2 = night ? "#565768" : soir ? "#a97f78" : "#c9ad8c", roof = night ? ["#4a3c50", "#38304a", "#5d4a5c"] : soir ? ["#a5533f", "#8a4440", "#c97a50"] : ["#c9694a", "#a9503c", "#e09468"];
  const vitre = night ? "#22335c" : soir ? "#e8a27c" : P.sky[1], bois = "#8a6244", bois2 = "#6a4632", S = `stroke="${ink}" stroke-width="${lines ? 1.5 : 1}" stroke-linejoin="round" stroke-linecap="round"`;
  o += `<ellipse cx="545" cy="412" rx="250" ry="9" fill="#1c2a30" opacity=".28"/>`;
  // cheminée, toit
  o += `<rect x="640" y="78" width="26" height="60" fill="${wall2}" ${S}/><rect x="636" y="72" width="34" height="9" fill="${roof[1]}" ${S}/>`;
  o += `<path d="M294 190 L545 66 L796 190 L782 196 L545 82 L308 196Z" fill="${roof[0]}" ${S}/>`;
  for (let i = 0; i < 230; i++) { const t = r(), g = r() < .5 ? -1 : 1, y = 72 + t * 118; o += el(545 + g * (t * 244 + (r() - .5) * 8), y + r() * 7, 5, 2.4, pick(r, roof), .8, g * 26); }
  if (neige) o += `<path d="M294 188 L545 62 L796 188 L786 184 L545 76 L304 184Z" fill="${P.gl}"/>`;
  // grenier : charpente, malles, lucarne
  o += `<path d="M316 192 L545 84 L774 192Z" fill="${night ? "#3f3742" : soir ? "#a07a62" : "#d2b088"}" ${S}/><path d="M545 84 L774 192 H545Z" fill="#3a2418" opacity=".12"/>`;
  o += `<g stroke="${bois}" stroke-width="5" fill="none"><path d="M545 88 V188 M440 140 H650 M400 190 L545 104 M690 190 L545 104"/></g><g stroke="#e8c79a" stroke-width="1.2" opacity=".35" fill="none"><path d="M542 90 V188 M440 138 H650"/></g>`;
  o += `<circle cx="545" cy="122" r="12" fill="${vitre}" stroke="${bois2}" stroke-width="3"/><path d="M545 111 V133 M534 122 H556" stroke="${bois2}" stroke-width="1.6"/>`;
  o += `<path d="M462 188 v-14 q12 -12 24 0 v14Z" fill="#7f8f9e" ${S}/><rect x="494" y="176" width="18" height="12" fill="#a8574a" ${S}/><circle cx="430" cy="180" r="8" fill="#c9a24e" ${S}/>`;
  // la chambre, sous le toit
  o += `<g transform="translate(-58 -91)"><path d="M622 280 V240 q14 -9 28 0 V280Z" fill="${bois}" ${S}/><path d="M632 280 v-20 q0 -5 6 -5 h82 q10 0 12 8 v17Z" fill="#f7f0e6" ${S}/><path d="M656 256 q24 -8 66 -1 q10 2 10 12 v12 h-76Z" fill="#6f8fb8" ${S}/><path d="M660 262 q24 -7 66 0 M660 270 q24 -6 70 1" stroke="#a9c0dc" stroke-width="2" fill="none"/><rect x="634" y="248" width="24" height="12" rx="6" fill="#ffffff" ${S}/></g>`;
  o += `<rect x="682" y="174" width="15" height="15" fill="${bois}" ${S}/><rect x="685" y="168" width="9" height="6" rx="1.5" fill="#c8603c"/><path d="M400 188 q18 -4 24 -1 v2 h-24Z" fill="#c98494"/>`;
  if (P.dim) o += `<path d="M316 192 L545 84 L774 192Z" fill="${night ? "#4a4468" : "#a07a78"}" opacity="${P.dim}" style="mix-blend-mode:multiply"/>`;
  // murs
  o += `<rect x="318" y="184" width="454" height="226" fill="${wall}" ${S}/>`;
  for (let i = 0; i < 420; i++) { const x = 320 + r() * 448, y = 186 + r() * 222; o += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${(6 + r() * 9).toFixed(1)}" height="${(3 + r() * 3).toFixed(1)}" rx="1.5" fill="${pick(r, [wall2, mix(wall, "#ffffff", night ? .08 : .35), mix(wall2, wall, .5)])}" opacity=".55"/>`; }
  // pièces : [x, y, l, h, mur, plinthe]
  const W = { bureau: [334, 194, 202, 94, "#c9d3c0", "#aebda6"], buanderie: [548, 194, 210, 94, "#c3d9e2", "#a3bfcc"], salon: [334, 300, 222, 100, "#f0d29a", "#d9b072"], cuisine: [568, 300, 190, 100, "#f1d3bd", "#d9b39c"] };
  for (const k in W) { const [x, y, w, h, c, c2] = W[k];
    o += `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}" ${S}/>`;
    if (k === "bureau") for (let i = 0; i < 14; i++) o += `<rect x="${x + 4 + i * 14.4}" y="${y}" width="5" height="${h - 12}" fill="${c2}" opacity=".45"/>`;
    if (k === "buanderie") for (let a = 0; a < 17; a++) for (let b = 0; b < 4; b++) if ((a + b) % 2) o += `<rect x="${x + a * 12}" y="${y + 40 + b * 11}" width="${Math.min(12, w - a * 12)}" height="11" fill="#eef4f4" opacity=".55"/>`;
    if (k === "cuisine") for (let a = 0; a < 15; a++) for (let b = 0; b < 2; b++) o += `<rect x="${x + 36 + a * 7.4}" y="${y + 38 + b * 7.4}" width="6.6" height="6.6" fill="${(a + b) % 2 ? "#fbf4e8" : "#e9efe6"}" opacity=".9"/>`;
    o += `<rect x="${x}" y="${y}" width="${w}" height="8" fill="#3a2a30" opacity=".16"/><rect x="${x}" y="${y}" width="9" height="${h}" fill="#3a2a30" opacity=".12"/><rect x="${x}" y="${y + h - 10}" width="${w}" height="10" fill="${k === "buanderie" || k === "cuisine" ? "#b9a58e" : bois}"/><rect x="${x}" y="${y + h - 10}" width="${w}" height="2" fill="#f2cf9c" opacity=".5"/>`;
    for (let i = 0; i < w / 22; i++) o += `<path d="M${x + i * 22 + 6} ${y + h - 8} l-4 8" stroke="${bois2}" stroke-width="1" opacity=".5"/>`; }
  const fen = (x, y, w, h, c) => { let s = `<rect x="${x - 3}" y="${y - 3}" width="${w + 6}" height="${h + 6}" fill="#f4ead8" ${S}/><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${vitre}"/>`; s += `<path d="M${x} ${y + h * .72} q${w / 4} -7 ${w / 2} -2 t${w / 2} -2 V${y + h} H${x}Z" fill="${P.hill[1]}"/><path d="M${x + w / 2} ${y} v${h} M${x} ${y + h / 2} h${w}" stroke="#f4ead8" stroke-width="2.6"/>`; s += `<path d="M${x - 9} ${y - 7} H${x + w + 9}" stroke="${bois2}" stroke-width="2.4"/><path d="M${x - 8} ${y - 6} q7 ${h * .5} 0 ${h + 12} h10 q5 -${h * .6} 0 -${h + 12}Z M${x + w + 8} ${y - 6} q-7 ${h * .5} 0 ${h + 12} h-10 q-5 -${h * .6} 0 -${h + 12}Z" fill="${c}" ${S}/>`; return s; };
  const cadre = (x, y, w, h, a, b, c) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#c49a4e" ${S}/><rect x="${x + 2.5}" y="${y + 2.5}" width="${w - 5}" height="${h - 5}" fill="${a}"/><path d="M${x + 2.5} ${y + h * .62} q${w / 4} -5 ${w / 2} 0 t${w / 2 - 5} -1 V${y + h - 2.5} H${x + 2.5}Z" fill="${b}"/><circle cx="${x + w * .68}" cy="${y + h * .36}" r="1.8" fill="${c}"/>`;
  // bureau : fenêtre, bibliothèque, table, écran et Mac mini
  o += fen(402, 212, 34, 36, "#7f9cae");
  o += `<rect x="345" y="212" width="42" height="68" fill="${bois}" ${S}/><path d="M348 232 h36 M348 250 h36 M348 266 h36" stroke="${bois2}" stroke-width="2.4"/>`;
  for (const y of [231, 249, 265]) { let x = 349; while (x < 381) { const w = 2.4 + r() * 3; o += `<rect x="${x.toFixed(1)}" y="${y - 9 - r() * 5}" width="${w.toFixed(1)}" height="13" fill="${pick(r, ["#b84a3c", "#3f6f8e", "#d8a63c", "#5f8a5a", "#efe3c8", "#6a4a72"])}"/>`; x += w + .5; } }
  o += cadre(506, 206, 22, 18, "#f2c9a0", "#5a7fa8", "#e8603c");
  o += `<path d="M412 259 H526" stroke="${bois2}" stroke-width="5"/><path d="M412 257 H526" stroke="#c99a68" stroke-width="1.6"/><path d="M418 262 V280 M520 262 V280" stroke="${bois2}" stroke-width="4"/><rect x="496" y="262" width="22" height="16" fill="${bois}" ${S}/>`;
  o += `<rect x="446" y="222" width="50" height="31" rx="2.5" fill="#2b3038" ${S}/><rect x="448.5" y="224.5" width="45" height="26" fill="#454f5e"/><path d="M448.5 224.5 h20 l-13 26 h-7Z" fill="#fff" opacity=".12"/><path d="M468 253 h6 v4 h6 v1.6 h-18 v-1.6 h6Z" fill="#c6cad0"/>`;
  o += `<rect x="418" y="249" width="22" height="7.4" rx="2" fill="#dfe2e6" ${S}/><path d="M503 256 l2 -10 h8 l2 10Z" fill="#4f8a78"/><path d="M509 246 q-8 -8 -5 -14 M509 246 q0 -10 3 -15 M509 246 q8 -5 9 -11" stroke="#5f9a52" stroke-width="2.6" fill="none"/>`;
  o += `<path d="M452 280 v-13 q0 -5 5 -5 h14 q5 0 5 5 v13" fill="#b35a48" ${S}/>`;
  // salon : télé, HomePod, canapé, tapis, plante
  o += `<rect x="350" y="310" width="86" height="50" rx="3" fill="#20242e" ${S}/><rect x="353" y="313" width="80" height="43" fill="#343c4a"/><path d="M353 313 h34 l-22 43 h-12Z" fill="#fff" opacity=".1"/>`;
  o += `<rect x="346" y="368" width="104" height="22" rx="2" fill="${bois}" ${S}/><path d="M381 370 v18 M416 370 v18" stroke="${bois2}" stroke-width="1.6"/><path d="M346 368 h104" stroke="#d8a872" stroke-width="2"/><path d="M384 360 v6 h18 v-6" fill="#20242e"/>`;
  o += `<rect x="456" y="358" width="20" height="32" fill="${bois2}" ${S}/><rect x="458" y="338" width="16" height="20" rx="7" fill="#f2f1ee" ${S}/><ellipse cx="466" cy="340.5" rx="5" ry="1.8" fill="#b9bcc4"/><path d="M460 346 h12 M460 350 h12 M460 354 h12" stroke="#cfcfd2" stroke-width="1"/>`;
  o += fen(506, 314, 34, 34, "#c8603c");
  o += `<path d="M482 390 v-20 q0 -8 9 -8 h46 q9 0 9 8 v20Z" fill="#a8483c" ${S}/><path d="M488 390 v-10 h52 v10Z" fill="#c4604c"/><rect x="494" y="367" width="15" height="13" rx="3" fill="#e8b84e" ${S}/><path d="M479 392 v-14 q0 -5 5 -5 q5 0 5 5 v14Z M539 392 v-14 q0 -5 5 -5 q5 0 5 5 v14Z" fill="#b8523f" ${S}/>`;
  o += `<ellipse cx="440" cy="395" rx="52" ry="4" fill="#b84a4a"/><ellipse cx="440" cy="395" rx="38" ry="2.4" fill="#e8c890"/>`;
  // buanderie, à l'étage : machine à laver sur la prise, étagère, linge qui sèche sous la fenêtre
  o += `<g transform="translate(-20 -112)">`;
  o += `<rect x="588" y="334" width="60" height="57" rx="4" fill="#f6f4ee" ${S}/><rect x="588" y="334" width="60" height="11" rx="3" fill="#dde2e4"/><rect x="592" y="336.5" width="16" height="6" rx="1.5" fill="#fff"/><circle cx="632" cy="339.6" r="3" fill="#c3c9ce"/><circle cx="641" cy="339.6" r="1.6" fill="#8a929a"/><circle cx="618" cy="367" r="19" fill="#c4ccd4" ${S}/><circle cx="618" cy="367" r="14.5" fill="#4b5966"/><path d="M609 360 q6 -8 15 -5" stroke="#dbe8f0" stroke-width="2.4" fill="none" opacity=".8"/>`;
  o += `<path d="M648 356 C664 352 668 372 690 366" stroke="#6d747c" stroke-width="2" fill="none"/><rect x="686" y="354" width="17" height="20" rx="4" fill="#fbfaf6" ${S}/><circle cx="694.5" cy="364" r="4.6" fill="#dfe2e4"/><path d="M693 364 h.1 M696.4 364 h.1" stroke="#555" stroke-width="1.6" stroke-linecap="round"/>`;
  o += `<path d="M656 391 l-4 -20 h28 l-4 20Z" fill="#c99e62" ${S}/><path d="M653 377 h26 M654 384 h24" stroke="#8a6238" stroke-width="1.2"/>`;
  o += `</g><path d="M632 224 H692" stroke="${bois}" stroke-width="4"/>`;
  for (const [x, w, h, c] of [[635, 9, 16, "#e8a84a"], [647, 11, 13, "#f7f3ea"], [661, 8, 18, "#6a9ac0"], [672, 17, 9, "#d88a7a"]]) o += `<rect x="${x}" y="${222 - h}" width="${w}" height="${h}" rx="2" fill="${c}" ${S}/>`;
  o += fen(711, 211, 30, 30, "#7f9cc0");
  o += `<path d="M696 279 L716 256 M716 279 L696 256 M732 279 L752 256 M752 279 L732 256 M692 256 H756" stroke="#e9e6e0" stroke-width="2.2" fill="none"/>`;
  for (const [x, w, h, c] of [[697, 11, 15, "#e8a0a0"], [711, 7, 11, "#f7f3ea"], [721, 13, 17, "#6f9ac0"], [738, 6, 9, "#e8c46a"], [746, 7, 12, "#8fb07a"]]) o += `<path d="M${x} 255 h${w} v${h} h${-w}Z" fill="${c}" ${S}/>`;
  // cuisine : frigo, évier sous la fenêtre, plan de travail, four et casserole (le feu et la vapeur sont posés par l'écran quand quelqu'un cuisine), porte
  o += `<rect x="574" y="320" width="29" height="71" rx="3" fill="#e4efe6" ${S}/><path d="M574 344 h29" stroke="${ink}" stroke-width="1"/><path d="M598.5 330 v8 M598.5 350 v14" stroke="#8a929a" stroke-width="2" stroke-linecap="round"/><rect x="580" y="327" width="6" height="7" fill="#f2c14a"/><circle cx="582" cy="353" r="2" fill="#d8573c"/>`;
  o += `<rect x="609" y="311" width="27" height="25" fill="#f4ead8" ${S}/><rect x="611.5" y="313.5" width="22" height="20" fill="${vitre}"/><path d="M611.5 328 q6 -4 11 -1 t11 -1 V333.5 H611.5Z" fill="${P.hill[1]}"/><path d="M622.5 313 v21" stroke="#f4ead8" stroke-width="2"/><path d="M607 311 h31 v5 q-4 4 -8 0 q-4 4 -8 0 q-4 4 -8 0 q-4 4 -7 0Z" fill="#c8603c" ${S}/>`;
  o += `<rect x="605" y="356" width="105" height="35" fill="#6f9a8a" ${S}/><path d="M607 372 h32 M623 358 v32 M693 358 v32" stroke="#4f7668" stroke-width="1.4"/><path d="M618 365 h3 M625 365 h3 M688 365 h3 M695 365 h3" stroke="#f2d9a0" stroke-width="2"/><rect x="603" y="351" width="108" height="6" rx="1.5" fill="#efe2cc" ${S}/>`;
  o += `<path d="M622 351 v-9 q0 -4 4 -4 q4 0 4 4" stroke="#a9b0b6" stroke-width="2.4" fill="none"/>`;
  o += `<rect x="642" y="352" width="38" height="39" rx="2" fill="#eceae4" ${S}/><rect x="642" y="352" width="38" height="8" fill="#3a3f49"/><g fill="#f2d9a0"><circle cx="649" cy="356" r="1.7"/><circle cx="657" cy="356" r="1.7"/><circle cx="665" cy="356" r="1.7"/><circle cx="673" cy="356" r="1.7"/></g><rect x="646" y="367" width="30" height="19" rx="2" fill="#2b3038" ${S}/><path d="M647 364 h28" stroke="#8a929a" stroke-width="2"/><path d="M649 369 h9 l-6 15 h-3Z" fill="#fff" opacity=".12"/>`;
  o += `<path d="M656 300 h10 v13 l12 9 v5 h-34 v-5 l12 -9Z" fill="#c9ced2" ${S}/>`;
  o += `<path d="M649 337 h24 v9 q0 4 -4 4 h-16 q-4 0 -4 -4Z" fill="#d0452f" ${S}/><path d="M645 340.5 h4 M673 340.5 h4" stroke="#8a2c20" stroke-width="2.6" stroke-linecap="round"/><path d="M652 341 v5" stroke="#f3a08a" stroke-width="2" stroke-linecap="round"/>`;
  o += `<path d="M684 324 H711" stroke="${bois}" stroke-width="3.4"/>`;
  for (const [x, w, h, c] of [[685, 7, 9, "#e8a84a"], [694, 7, 11, "#8fb07a"], [703, 7, 8, "#f7f3ea"]]) o += `<rect x="${x}" y="${322.5 - h}" width="${w}" height="${h}" rx="1.5" fill="${c}" ${S}/>`;
  o += `<path d="M688 326 v9 M696 326 v7 M704 326 v10" stroke="#8a929a" stroke-width="1.6"/><circle cx="688" cy="337" r="2.6" fill="#8a929a"/><rect x="702" y="335" width="4.5" height="6" fill="#8a6244"/>`;
  o += `<path d="M686 344 q3 -7 6 0 M698 344 q-1 -8 5 -5" stroke="#5f9a52" stroke-width="2.4" fill="none"/><path d="M690 351 l-3 -8 h5Z M695 351 l-2 -8 h5Z" fill="#ee8a35"/><circle cx="702" cy="345" r="4" fill="#d8573c" ${S}/><path d="M684 351 l-1 -5 h25 l-1 5Z" fill="#c99e62" ${S}/>`;
  o += `<rect x="716" y="314" width="38" height="77" fill="#5f8a94" ${S}/><rect x="721" y="320" width="28" height="26" fill="${vitre}" ${S}/><path d="M735 320 v26" stroke="#5f8a94" stroke-width="3"/><rect x="721" y="354" width="28" height="30" fill="#4f7680"/><circle cx="722" cy="351" r="2.2" fill="#e8c46a"/>`;
  // lumière : le jour entre par les fenêtres, le soir la maison est tiède (décor, pas une lampe connectée)
  if (!P.dim) for (const [x, y] of [[402, 212], [706, 211], [506, 314]]) o += `<path d="M${x} ${y + 36} l-30 40 h44 l24 -40Z" fill="#fff4cc" opacity=".28"/>`;
  else { for (const k in W) { const [x, y, w, h] = W[k]; o += `<g style="mix-blend-mode:multiply"><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${night ? "#4a4468" : "#a07a78"}" opacity="${P.dim}"/></g><clipPath id="c${k}"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath><g clip-path="url(#c${k})" style="mix-blend-mode:soft-light"><circle cx="${x + w / 2}" cy="${y + 18}" r="${w * .56}" fill="url(#lamp)" opacity="1"/></g><g clip-path="url(#c${k})" style="mix-blend-mode:screen"><circle cx="${x + w / 2}" cy="${y + 14}" r="${w * .5}" fill="url(#lamp)" opacity="${P.glow * .55}"/></g>`; } }
  // montants repeints par-dessus
  o += `<path d="M326 293 H764" stroke="${bois2}" stroke-width="3" opacity=".5"/>`;
  return o;
}
module.exports = { fond, PAL, mix, el, rnd, pick };
