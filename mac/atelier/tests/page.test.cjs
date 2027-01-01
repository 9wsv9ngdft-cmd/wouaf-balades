// NODE_PATH=$(npm root -g) node tests/page.test.cjs [dossier pour les images] : la vraie page et le vrai programme, dans un iPhone et un ordinateur simulés
const {chromium, devices} = require("playwright"), {spawn} = require("child_process"), assert = require("assert"), fs = require("fs"), os = require("os"), path = require("path");
(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "atelier-")), photos = process.argv[2], port = 18104;
  const mac = spawn("python3", [path.join(__dirname, "../atelier.py")], {env:{...process.env, ATELIER_PORT:port, ATELIER_CARNET:dir + "/carnet.json"}, stdio:"ignore"});
  const url = `http://127.0.0.1:${port}/atelier/`, api = async p => (await fetch(url + p)).json();
  let b;
  try {
    for (let i = 0; i < 50; i++) { try { await fetch(url); break; } catch { await new Promise(r => setTimeout(r, 100)); } }
    b = await chromium.launch();
    const erreurs = [], ouvre = async o => { const p = await (await b.newContext(o)).newPage(); p.setDefaultTimeout(8000); p.on("pageerror", e => erreurs.push(e.message)); await p.goto(url); await p.waitForSelector(".liste .rec"); return p; };
    const tel = await ouvre({...devices["iPhone 13"], defaultBrowserType:undefined}), ordi = await ouvre({viewport:{width:1280, height:800}, colorScheme:"dark"});
    const photo = (p, n) => photos && p.screenshot({path:path.join(photos, n + ".png")});
    const large = p => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
    assert.equal(await tel.locator(".liste .rec").count(), JSON.parse(fs.readFileSync(path.join(__dirname, "../recettes.json"))).length); assert(await large(tel)); await photo(tel, "1-liste"); await photo(ordi, "1-ordi");
    // l'écran Waveshare reçoit les mêmes quantités et les mêmes durées que la page
    for (const r of (await api("recettes.json")).recettes) for (const n of [1, 3, r.pers]) {
      const f = await api(`recette.json?id=${r.id}&pers=${n}`);
      assert.deepEqual({i:f.ingredients, d:f.etapes.map(e => e.durees), p:f.portion}, await tel.evaluate(([r, n]) => ({i:r.ingredients.map(i => ligne(i, n / r.pers)), d:r.etapes.map(durees), p:portion(r, n)}), [r, n]), r.id);
    }
    await tel.fill("#cherche", "curry, epinard, coco"); assert.equal(await tel.locator(".liste .rec").count(), 1);
    await tel.click(".liste .rec"); assert(await large(tel)); assert.match(await tel.textContent(".ing"), /250 g pois/);
    await tel.click("#plus"); await tel.click("#plus"); assert.match(await tel.textContent(".ing"), /415 g pois.*1¾ oignon/s); await photo(tel, "2-fiche");
    await tel.click("#fav"); await tel.waitForSelector("#fav[aria-pressed=true]");
    await tel.click("#cuisiner"); await tel.waitForSelector("#cuisine:not([hidden])"); await photo(tel, "3-ingredients");
    await tel.click("#cApres"); await tel.waitForSelector("[data-lancer=\"4\"]"); assert.equal(await tel.locator("[data-lancer]").count(), 2); await tel.click("[data-lancer=\"4\"]"); await tel.waitForSelector("#minuteurs .min"); const stop = await tel.locator("#minuteurs button").boundingBox(); assert(stop.x + stop.width <= tel.viewportSize().width); await photo(tel, "4-etape");
    // l'ordinateur voit la même recette, au même endroit
    await ordi.waitForSelector("#reprendre"); await ordi.click("#reprendre"); assert.match(await ordi.textContent("#texte"), /Étape 1 sur 4/);
    await ordi.waitForSelector("#minuteurs .min"); await ordi.keyboard.press("ArrowRight"); await tel.waitForFunction(() => /Étape 2/.test(document.querySelector("#texte").textContent)); await photo(ordi, "4-ordi");
    // un minuteur court sonne sur les deux
    await fetch(url + "cours", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({minuteur:1, nom:"Pâtes"})});
    await tel.waitForSelector("#minuteurs .sonne"); await ordi.waitForSelector("#minuteurs .sonne"); await photo(tel, "5-sonne");
    await tel.click("#minuteurs .sonne button"); await tel.waitForFunction(() => !document.querySelector(".sonne"));
    for (let i = 0; i < 2; i++) { await tel.click("#cApres"); await tel.waitForFunction(n => document.querySelector("#texte").textContent.includes("Étape " + n), i + 3); }
    assert.equal(await tel.textContent("#cApres"), "C'est prêt !"); await tel.click("#cApres"); await tel.waitForSelector("#mot:not([hidden])"); await tel.click("#cApres");
    await tel.waitForSelector("#cuisine", {state:"hidden"}); await ordi.waitForSelector("#cuisine", {state:"hidden"}); assert.equal((await api("etat.json")).cours, null);
    // mon frigo : ce qu'on a, ce qu'on peut faire, ce qui est fini
    await tel.click("#retour"); await tel.click("#versFrigo"); await tel.waitForSelector("#puces button"); assert.equal(await tel.getAttribute("[data-p=sel]", "aria-pressed"), "true"); await photo(tel, "7-choix");
    for (const p of ["pates", "courgette", "oignon", "ail"]) { await tel.click(`[data-p=${p}]`); await tel.waitForSelector(`[data-p=${p}][aria-pressed=true]`); }
    await tel.fill("#chercheP", "tomates en"); assert.equal(await tel.locator("#puces button").count(), 1); await tel.click("[data-p=tomates-boite]"); await tel.waitForFunction(() => /[1-9]\d* complète/.test(document.querySelector("#voir").textContent));
    assert(await large(tel)); await tel.click("#voir"); await tel.waitForSelector(".part"); await photo(tel, "8-frigo"); assert(await large(tel));
    await ordi.waitForFunction(() => /sans rien acheter/.test(document.querySelector("#versFrigo").textContent)); await ordi.click("#versFrigo"); await ordi.waitForSelector(".part"); await photo(ordi, "8-ordi");
    await tel.click(".rec:has-text('Pâtes aux légumes du frigo')"); assert.equal(await tel.locator(".ing input:not(:checked)").count(), 0);
    await tel.click("#cuisiner"); await tel.waitForSelector("#cuisine:not([hidden])"); assert.equal(await tel.locator("#texte input:checked").count(), 0);
    for (let i = 0; i < 4; i++) { await tel.click("#cApres"); await tel.waitForFunction(n => document.querySelector("#texte").textContent.includes("Étape " + n), i + 1); }
    await tel.click("#cApres"); await tel.waitForSelector("#vides [data-p=courgette]"); await photo(tel, "9-fini"); await tel.click("#vides [data-p=courgette]"); await tel.waitForSelector("#vides [data-p=courgette]", {state:"detached"});
    assert.equal((await api("frigo.json")).produits.find(p => p.id === "courgette").la, false); await tel.click("#vidOk"); assert.equal(await tel.locator(".ing input:not(:checked)").count(), 1);
    await tel.click("#retour"); await tel.waitForSelector(".part");
    // écrire, modifier, supprimer
    await tel.click("#retour"); await tel.click("[data-f=perso]"); await tel.fill("#cherche", ""); await tel.click("#nouv");
    await tel.fill("#fNom", "Crêpes de <Mamie>"); await tel.fill("#fIng", "250 g de farine\n1/2 citron\n1½ c. à s. sucre\nsel"); await tel.fill("#fEta", "Mélanger.\nLaisser reposer 1 h 30."); await photo(tel, "6-ecrire");
    assert(await large(tel)); await tel.click("#garde"); await tel.waitForSelector("#modif");
    const r = (await api("recettes.json")).carnet[0];
    assert.deepEqual(r.ingredients, [{nom:"de farine", q:250, u:"g"}, {nom:"citron", q:.5}, {nom:"sucre", q:1.5, u:"c. à s."}, {nom:"sel"}]); assert.deepEqual(r.etapes, [{texte:"Mélanger."}, {texte:"Laisser reposer 1 h 30.", min:90}]);
    assert.equal(await tel.textContent(".titre h2"), "Crêpes de <Mamie>");
    await tel.click("#suppr"); await tel.click("#suppr"); await tel.waitForSelector(".vide");
    fs.writeFileSync(dir + "/x.json", JSON.stringify([{title:"Soupe", time:"25 min", servings:2, ingredients:["2 carottes"], steps:["Couper.", {text:"Cuire", timer:12}]}, {title:"Vide", steps:[]}]));
    await tel.setInputFiles("#fich", dir + "/x.json"); await tel.waitForSelector(".liste .rec"); assert.match(await tel.textContent("#mot"), /1 ajoutée, 1 illisible/); assert.equal((await api("recettes.json")).carnet[0].etapes[1].min, 12);
    assert.deepEqual(erreurs, []); console.log("page : tout est bon");
  } finally { if (b) await b.close(); mac.kill(); fs.rmSync(dir, {recursive:true}); }
})().catch(e => { console.error(e); process.exit(1); });
