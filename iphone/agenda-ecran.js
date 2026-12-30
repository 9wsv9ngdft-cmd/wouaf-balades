// Agenda écran (Scriptable) : envoie les deux semaines à venir au Mac, qui les donne à l'écran.
// Tout reste sur le Wi-Fi de la maison. À lancer par une automatisation Raccourcis, chaque matin.
const MAC = "http://192.168.1.101:8095/agenda";
const JOURS = 14;

const deux = (n) => String(n).padStart(2, "0");
const jour = (d) => `${d.getFullYear()}-${deux(d.getMonth() + 1)}-${deux(d.getDate())}`;

const auj = new Date();
const jours = {};
let total = 0;
for (let i = 0; i < JOURS; i++) {
  const debut = new Date(auj.getFullYear(), auj.getMonth(), auj.getDate() + i);
  const fin = new Date(auj.getFullYear(), auj.getMonth(), auj.getDate() + i + 1);
  const evts = (await CalendarEvent.between(debut, fin, [])).filter((e) => e.startDate < fin && (e.startDate >= debut || e.endDate > debut));
  // 00:00 = toute la journée (aussi pour ce qui a commencé la veille)
  const lignes = evts.map((e) => {
    const h = e.isAllDay || e.startDate < debut ? "00:00" : `${deux(e.startDate.getHours())}:${deux(e.startDate.getMinutes())}`;
    return `${h} ${(e.title || "Sans titre").replace(/\s+|\|\|/g, " ")}`;
  });
  jours[jour(debut)] = lignes.sort();
  total += lignes.length;
}

// le Wi-Fi du téléphone peut dormir : trois essais
let ok = false;
for (let i = 0; i < 3 && !ok; i++) {
  try {
    const r = new Request(MAC);
    r.method = "POST";
    r.headers = { "Content-Type": "application/json" };
    r.body = JSON.stringify({ jours });
    r.timeoutInterval = 6;
    ok = (await r.loadJSON()).ok === true;
  } catch (e) {}
}

if (config.runsInApp) {
  const a = new Alert();
  a.title = ok ? "Agenda envoyé ✓" : "Le Mac ne répond pas";
  a.message = ok ? `${total} rendez-vous sur ${JOURS} jours.` : "Es-tu sur le Wi-Fi de la maison ?";
  a.addAction("OK");
  await a.present();
}
Script.complete();
