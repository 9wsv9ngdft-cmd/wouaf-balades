// node dessiner.js <dossier> [filtre] : les dessins de base en PNG (2×), à donner à peindre.py
const { chromium } = require("playwright"), S = require("./scene"), out = process.argv[2], f = process.argv[3] || "";
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 800, height: 480 }, deviceScaleFactor: 2 });
  for (const st of ["monet", "livre"]) for (const m of ["matin", "jour", "soir", "nuit"]) for (const c of ["clair", "couvert", "pluie", "neige"]) {
    const n = `${st}-${m}-${c}`; if (f && !new RegExp(f).test(n)) continue;
    await p.setContent(`<style>body{margin:0}svg{display:block}</style>` + S.fond(m, c, st === "livre")); await p.screenshot({ path: `${out}/${n}.png` });
  }
  await b.close();
})();
