# Wouaf Balades

Web app (un seul `index.html`) publiée sur GitHub Pages : https://9wsv9ngdft-cmd.github.io/wouaf-balades/

## Mise à jour automatique des téléphones
- `index.html` contient `const APP_VERSION = "…"`. L'app relit sa page sur le serveur et se recharge si ce numéro a changé
  (à l'ouverture / au retour dans l'app ; sinon bandeau « Mettre à jour » ; jamais pendant une balade).
- **Le numéro doit changer à chaque mise en ligne.** Le hook `.githooks/pre-commit` le fait tout seul :
  dans un nouveau clone, lancer une fois `git config core.hooksPath .githooks`.

## Numéro de version et nouveautés
- `APP_NUM` (entier, affiché en bas de l'app) et `NEWS[APP_NUM]` (2–3 lignes) : à augmenter / remplir à chaque nouveauté
  visible par les promeneurs. La fenêtre « Nouveau dans la version N » s'affiche une fois par téléphone (clé `wouaf-vu`).

## Balade automatique (version 9, modifiée en v20)
- À l'ouverture : reprise de la balade en cours (`wouaf-encours`, gardée toutes les 15 s et à la mise en arrière-plan, valable 4 h),
  sinon **écran d'accueil** (v20, choix de l'utilisateur : plus de démarrage automatique) avec le gros bouton
  « ▶️ C'est parti avec Roxy » (balade libre) et « 🗺️ Proposer des parcours ».
- Fin automatique : à < 40 m du départ (1er point GPS précis), après 5 min, 200 m d'éloignement et 60 % du parcours choisi ;
  compte à rebours de 30 s avec « Je continue ».

## Jeu « Points Roxy » (version 10)
- Clé `wouaf-jeu` : `pts` (disponibles), `total` (gagnés, pour les niveaux), `streak`, `claims`, `seen` (cases ~100 m déjà visitées).
- Objets : 🦴1 🎾2 🍖3 ⭐5 ; parcours choisi → semés tous les 350–450 m sur le tracé, ramassés à < 25 m ; balade libre → trouvés tous les 350–450 m,
  ⭐ à 400 m du départ. Objet dans une case jamais visitée ×2 ; +1 par case neuve. Ignoré au-delà de 15 km/h ou précision > 35 m.
- Points = score de jeu seulement (niveaux, coins). Fin (≥ 15 min, sinon rien) : (objets + cases) × durée (1 / 1,25 dès 40 min /
  1,5 dès 55 / 2 dès 85) + 2 retour au départ + 1 série ≥ 3 jours.
- **Argent (v14, décidé le 14/11)** : pas de boutique (glace, écran, ciné… retirés), seulement une tirelire. Chaque balade de
  ≥ 15 min rapporte `walkEuros(min) = 0,35 € × (min/25)^1,5` (15 min 0,16 · 25 min 0,35 · 30 min 0,46 · 45 min 0,85 · 1 h 1,30),
  donc 2 × 15 min < 1 × 30 min (voulu par l'utilisateur : ne pas additionner les petites balades). Toute balade compte (pas
  besoin de revenir au départ). Durée retenue = min(durée, distance marchée / 30 m/min). Plafond 15 €/mois calendaire
  (`game.money["AAAA-MM"]`), **jamais affiché aux promeneurs** (v16 : sinon ils arrêteraient de sortir le chien une fois atteint). Objectif ≈ 10 €/mois pour 25 min par jour. Récap : « 💶 +0,46 € ».
- Bilan de quinzaine (1er–15, 16–fin) proposé au 1er/16 (`game.bilanSeen`) et bouton dans l'onglet 💶 Tirelire ; le bilan
  de fin de mois ajoute le total de la tirelire.
- Propositions : rang bonus pour les lieux en cases neuves, tri final par `newPct` (« 🆕 x % de nouveau »).

## Progrès (version 15, décidé le 14/11)
- 💰 Coffre : 5 € **en plus** du plafond (`game.bonus["AAAA-MM"]`, `game.chests`), seulement en entrant dans une case jamais
  visitée après 5 min de balade ; aucune chance pendant 10 jours après le dernier (1er coffre possible après 5 jours d'usage),
  puis 5 % par case neuve +1,5 %/jour (max 20 %). Écran plein « COFFRE TROUVÉ ! », récap « 💰 coffre +5 € ».
- Saisons de 2 mois (v16 : jan–fév, mars–avr, mai–juin, juil–août, sept–oct, nov–déc ; clé « AAAA-bN ») : album 🦴80 🎾45
  🍖30 ⭐25 (au prorata si la saison a commencé en cours, au moins un quart),
  complet = 🎁 récompense à choisir avec le superviseur (`game.season`, `game.pastSeasons`).
- Niveaux allongés : 0 / 300 / 1 000 / 2 500 / 5 000 pts ; passage de niveau = 🎁 (`game.levelSeen`).
- Trophées permanents (`TROPHIES`, `game.trophies`, `game.stats` : walks, km, early < 8 h, rain via Open-Meteo au 1er point,
  long ≥ 60 min, bestStreak) ; certains avec 🎁.
- Carte du brouillard : cases vues dans 2 km autour de la maison (`game.home` = 1er départ), paliers 25/50/75 % (trophées).
- Accessoires de Roxy (v16) : le chien 🐕 est toujours affiché, les accessoires s'ajoutent dessus (`game.acc` = liste ; 🎀 oreille,
  🧣 cou, 🕶️ museau, 🎩/👑 tête, un seul couvre-chef) ; débloqués à 200/600/1 200/2 500/5 000 pts.
- « Où en sont les autres » : `r.g` (snapshot) dans le lien du récap ; un autre promeneur qui ouvre le lien le garde
  (`wouaf-autres`). Pas de classement (choix de l'utilisateur).
- Récompenses réelles 🎁 : texte générique « à choisir avec le superviseur » (l'utilisateur précisera plus tard).

## Méthode de travail
- On discute d'abord avec l'utilisateur, puis une seule série de modifications une fois validé. Toujours au plus simple.

## Motivation (version 17)
- 🎯 Défi du jour (`DEFIS`, `defiOf` : même défi pour tous, change chaque jour) : +15 pts une fois par jour (`game.defiDone`), balade ≥ 15 min.
- `motivLines()` : série en danger (série ≥ 2 et dernière balade hier), 🔥 coffre chaud (`chestFrom()` passé), défi ; dans la bannière
  de départ et en haut de l'onglet Progrès.
- 🌤️ Créneau météo au 1er point GPS (`weatherTip`, Open-Meteo minutely_15).
- 📸 Album photo : base IndexedDB `wouaf-photos` (photos réduites ~800 px, 60 max), galerie dans Progrès.
- 🏅 Récap de la semaine (lundi–dimanche) à la 1re ouverture d'une nouvelle semaine (`game.weekSeen`, record `game.bestWeek`).

## Rappels (notifications)
- Programme Cloudflare : `worker/wouaf-rappels.js` + `worker/wrangler.jsonc`, déployé automatiquement depuis GitHub
  (Workers Builds, dossier racine `worker`, Worker « wouaf-notifs » sur wouaf-notifs.6fgbcr2vtp.workers.dev (l’ancien « wouaf-rappels » est un Hello World inutile) ; KV `WOUAF`
  créée toute seule, Cron `*/15 * * * *`). Un push dans `worker/` met le programme à jour. Clés VAPID créées par le Worker (KV `vapid`), `GET /key`,
  `POST /register | /state | /test | /unregister` ; abonnés `u:<id>`, envois déjà faits `s:<id>`. Heure de Paris.
- App : `PUSH_API` (URL du Worker ; vide = carte des rappels cachée), `sw.js` (push + clic seulement, pas de cache),
  clé `wouaf-rappels` (id, on, horaires matin/soir par jour, index = getDay()). Il faut l'app sur l'écran d'accueil (iOS 16.4+).
- **Jamais de position envoyée** : seulement prénom, horaires, série, coffre chaud, défis des 8 jours, résumé de la semaine.
- Messages : pas de rappel si déjà sortie aujourd'hui ; soir = série en danger en priorité ; dimanche soir = résumé de la semaine.

## Malus (version 18, décidé le 14/11)
- À partir du lundi 16/11/2026 (et pas avant le 1er jour d'utilisation du téléphone) : jour sans balade ≥ 15 min avec l'app
  = −0,20 € (2 jokers/mois, appliqués dans l'ordre) ; dès la 3e balade < 15 min de la semaine −0,10 € chacune ; semaine
  (lun–dim) avec moins de 4 jours de balade (moins les jours de pause) −0,50 €. Malus même si un autre promeneur est sorti.
- `game.malus` (liste), `game.malusEur["AAAA-MM"]` ; tirelire affichée = `moneyOf(k)` = gains − malus, jamais < 0.
  Calcul à l'ouverture (`processMalus`, rattrape les jours passés), annonce dans une fenêtre ; détail dans l'onglet Tirelire,
  le récap de la semaine, le bilan de quinzaine et le récap (« ⏱️ trop courte −0,10 € »).
- Rappels et bannières : formulation positive (« À gagner : 15 min 0,16 € · 25 min 0,35 € · 45 min 0,85 € · 1 h 1,30 € »),
  jamais de « −0,20 € » ; le négatif seulement dans Tirelire / récaps.
- 🏖️ Pause du superviseur : lien discret « Superviseur » en bas de Progrès (si `PUSH_API`), code = variable secrète `SUPERVISOR_CODE` du
  Worker (pas dans le fichier : le dépôt est public), `GET/POST /pause`, KV `pauses`. Pendant une pause : pas de malus,
  pas de rappels, série conservée (`streakAlive`) ; pause ajoutée après coup = malus remboursés (sauf semaine faible).

## Accueil et Clebsous (version 20, décidé le 14/11)
- Accueil (`renderHome`, `#home`) sous les boutons : tirelire, série, niveau, `motivLines()` (à gagner aujourd'hui / déjà
  sortie, série, coffre chaud, défi), ligne « 👀 » des autres. La carte est cachée sauf en balade, en choix de parcours,
  sur un récap ou après « Proposer des parcours » (classe `hasmap`, retirée à la fin d'une balade).
- 🪙 **Clebsous** : monnaie affichée aux promeneurs, 100 clebsous = 1 € (`fmtCs`), partout dans l'app et les rappels (y compris
  malus et coffre = 500 clebsous). Les données restent en euros, mais **l'équivalent en € est secret** (choix de l'utilisateur : les promeneurs le découvriront après le 1er mois) : aucun « € » à l'écran, récaps et bilans compris (le superviseur divise par 100).

## Monnaie unique (version 21, décidé le 14/11, budget « 1 » ≈ 13 €/mois pour 25 min/jour)
- Plus de « points » pour les promeneurs : tout rapporte des clebsous, versés dans la tirelire (`addMoney`, plafond secret 15 €
  sur `game.money`) à la fin d'une balade ≥ 15 min : durée (`walkEuros`, `res.dur`) + bonus du jeu (`res.total` : objets
  🦴1 🎾2 🍖3 ⭐5 ×2 sur rue neuve, +1 par rue neuve, × durée longue, 🏠 +2, 🔥 +1, 🎯 défi +10). Moins de 15 min : rien.
- `game.total` = clebsous gagnés depuis le début (durée + bonus) → niveaux 0/600/2 000/5 000/10 000 et accessoires
  400/1 200/2 400/5 000/10 000. Tirelire affichée (`moneyOf`) = gains − malus (≥ 0) + coffres du mois.
- Accueil : phrase « tout se transforme en clebsous… à la fin du mois, de vrais sous ». Récap : « 🪙 +136 clebsous » avec le détail.

## Rues neuves = pas faites depuis 15 jours (version 22, décidé le 14/11)
- `game.seen[c]` = numéro du jour (`dayNum`) de la dernière visite (anciennes valeurs 1 converties en « aujourd'hui »).
  `isNewCell` = jamais vue ou vue il y a ≥ `FRESH_DAYS` (15) jours : vaut pour +1 par rue, objets ×2, coffres, tri des parcours.
  Au plus `MAX_NEW_CELLS` (10) rues neuves comptées par balade. Le brouillard compte toutes les cases déjà vues (à vie).

## Accueil v23 (décidé le 14/11)
- Ordre : en-tête Roxy (avec accessoires) « Salut X 👋 », durée, gros bouton « ▶️ C'est parti · 45 min · jusqu'à 85 clebsous + les
  bonus » (`updateGo` ; la balade libre garde `p.min` = durée choisie comme objectif affiché), « 🗺️ Proposer des parcours » ;
  les envies (filtres) n'apparaissent qu'avec la carte (`body.hasmap`).
- Trois tuiles (Tirelire / Série / Roxy) qui ouvrent `sheetMoney` / `sheetStreak` (14 derniers jours) / `sheetRoxy` ;
  missions du jour (`missions()`), puis les autres et la phrase sur les clebsous. Toucher Roxy en haut : saut + « Wouaf ! » puis `sheetRoxy`.
- Logo des Clebsous (v24) : pièce dorée SVG avec un C barré de deux traits (`CSI_SVG`) ; tout « 🪙 » affiché dans la page est
  remplacé automatiquement (`coinify` + MutationObserver). Les notifications et les messages envoyés gardent l'emoji 🪙.
  Gros gain sur le bouton « C'est parti » (`#goGain`).
- Bonus visibles (v25) : `bonusEst(min)` = estimation haute des bonus (objets ×2, trésor, rues neuves, durée longue, retour, défi),
  `gainEst` = durée + bonus. Pas de bonus « retour au départ » (retiré le 14/11 : on revient toujours à la maison). Bouton « jusqu'à N clebsous (X pour la durée + ~Y de bonus) », astuce « 💡 En 45 min : jusqu'à … soit
  N fois plus » (passe à cette durée), et « 🎁 Les bonus ? » (`sheetBonus`, tableau de ce que rapporte chaque bonus).

## Version 26 (décidé le 14/11)
- 💧 💩 Boutons « Pipi / Caca » pendant la balade (`gw.needs`, `needsUI`) → `r.pp` / `r.cc` dans le récap (« · 💧 · 💩 ») et
  sur la page du superviseur. Plus de note « fin loin du départ » (le retour ne compte plus).
- 👋 Tutoriel 3 écrans au premier lancement (`showTuto`, clé `wouaf-tuto`), revoir depuis « 🎁 Les bonus ? ».
- 💶 Jour de paie : 1re ouverture d'un nouveau mois (`offerPayday`, `game.payShown`) : total du mois précédent en clebsous et
  **révélation 100 clebsous = 1 €** (choix de l'utilisateur : secret jusqu'à la 1re paie), envoi « 💶 Paie de … = X € ».
  Onglet Tirelire : mois précédents, « Payé ✓ » avec le code superviseur (`POST /check` du Worker, `game.paid`).
- 📸 « Montre-moi Roxy ! » une fois par balade (`maybeAskPhoto`, entre 6 min et la moitié de la durée) : photo dans les 5 min = +5.
- 🌧️ Bonus courage : il pleut au 1er point GPS → bonus du jeu ×1,5 (`res.rainMult`).

## Version 27 (décidé le 14/11)
- 🌙 Mode poche (`pocketOn/Off`, `#pocket`) : écran noir, GPS et balade continuent ; double toucher pour revenir ; se ferme au coffre,
  au trésor, au retour maison et à la fin.
- 📊 Tableau de bord superviseur : après chaque balade, l'app envoie **seulement des chiffres** (`queueWalk` → `POST /walk`, file
  `wouaf-envois` réessayée à l'ouverture) ; le Worker garde `d:<prénom>` (60 dernières balades + résumé) et `last` (dernière sortie
  de Roxy). Superviseur › code › « 📊 Tableau de bord » (`POST /dash`). Pas de notification « Roxy est sortie » (refusé : WhatsApp suffit).
- 🎉 Jours bonus ×2 (`POST /boost`, KV `boosts`, dans la même fenêtre Superviseur que les pauses) : bonus du jeu ×2 (`res.boostMult`),
  mission et rappel du matin.
- 🥺 Humeur de Roxy (`mood()`) selon les heures depuis sa dernière vraie balade, tous promeneurs (`last` reçu avec `/pause`).
- 🏴‍☠️ Trésor de la semaine (`weekHunt`, `game.hunt`) : même endroit pour toute la maison (tiré avec la semaine), à 0,9–1,8 km de la
  maison, recalé sur le lieu le plus proche (Photon) ; zone de 200 m sur la carte ; +50 au premier (`POST /treasure`), +20 ensuite.
- 📡 Radar (`radar()`) : objet ou trésor à < 150 m (tiède / chaud / brûlant, `haptic(2)`) ; balade libre : prochain objet dans ~X m.
- 📱 « Mon mois avec Roxy » (`monthCard`) : image 1080×1350 (photo, balades, km, temps, clebsous, niveau) à partager, depuis la
  tuile Tirelire et le jour de paie.
- 📳 `haptic(n)` : `navigator.vibrate` sur Android ; sur iPhone (iOS 18+) astuce de l'interrupteur caché (`<input type=checkbox switch>`
  basculé via son label) = petit tic haptique, pas garanti hors geste de l'utilisateur. Appelé par `ding()` (objets, coffre…),
  radar « brûlant » et retour maison.

## Version 28 (décidé le 14/11)
- 💾 Sauvegarde (`backupNow`) : jeu + tirelire + carnet sans tracés → `POST /backup` (KV `b:<prénom>`), après chaque balade et
  toutes les 6 h. Restauration : Superviseur › code › « ♻️ Restaurer un promeneur » (`POST /restore`, remplace le téléphone).
- ✏️ Corrections : Superviseur › « ✏️ Corriger une tirelire » (prénom, ± clebsous, motif) → `POST /adjust` (KV `a:<prénom>`) ;
  le téléphone l'applique à l'ouverture (`applyAdjust`, `game.adj[mois]`, `game.adjDone`) avec une fenêtre « Message du superviseur ».
- 🎄 🎃 🐣 Événements (`seasonEvent`, `EVENT`) : décembre = Noël (🎁 ⛄ 🍪 🌟), 20/10–2/11 = Halloween (🍬 🦇 👻 🎃),
  Pâques ±7 j (🥚 🐣 🍫 🐰) ; mêmes valeurs et même album, déco dans le titre et mission.
- 👯 Balade à deux : bouton 👯 ; les deux touchent pendant la même balade (`POST /duo`, départs à < 45 min) → +15 chacun
  (`DUO_PTS`), vérifié aussi juste après la fin.
- 🎂 Anniversaire de Roxy : `ROXY_BDAY` (« MM-JJ », vide tant que l'utilisateur ne l'a pas donné) → bonus ×3, chapeau 🎉, mission.

## Version 29 : simplification et esthétique (décidé le 14/11)
- 2 onglets : 🏠 Accueil et 🏆 Progrès ; la tirelire détaillée et le carnet s'ouvrent depuis Progrès (`.subnav`, bouton
  « ← Retour aux progrès » `backBtn`). Les vues `shop` / `log` existent toujours.
- Barre de balade : 📷, Terminer, Pipi/Caca ; 🆘 👯 🌙 rangés dans « ⋯ » (`#moreBtn` ; les vrais boutons sont cachés `.hid`).
- Plus de bilan de quinzaine (remplacé par le tableau de bord et le jour de paie ; `sendBilan` reste dans le code, non appelé).
- En-tête sans sous-titre ; crédits repliés dans « À propos » (pied de page `<details>`).
- ✨ « Quoi de neuf » (`startupDigest`) : une seule fenêtre à cartes qui défilent (nouveautés, malus, message du superviseur,
  jour de paie, semaine) ; remplace `showNews` / `showMalus` / `applyAdjust` / `offerPayday` / `offerWeek` à l'ouverture.
- 🐕 Avatar : photo officielle `roxy.jpg` (envoyée par l'utilisateur le 14/11), remplaçable sur un téléphone depuis l'album (« En faire la photo de Roxy », `wouaf-avatar`) ;
  `roxyHTML` l'utilise partout (accueil, carte, fiches), accessoires par-dessus.
- 🎉 `confetti()` : coffre, trésor, paie, record, fin du tuto, niveau / album / trophée au récap.
- 🧾 Récap façon ticket (grosse somme de clebsous, photo de Roxy), « Le détail » en dessous.
- 🌙 Mode sombre automatique (`prefers-color-scheme: dark`, bloc CSS en fin de `<style>`).
- Icône = vraie tête de Roxy (photo du 14/11) dans un cercle + pièce de clebsous : icon-180/192/512.png (iOS garde l'ancienne icône tant que l'app n'est pas ré-ajoutée).
- 🐾 Dernières sorties (décidé le 14/11, option A : sans trajet) : toucher la ligne d'humeur sous « Salut X » ouvre `sheetOuts`
  (qui, quand, durée, km, 💧💩, tous promeneurs) via `GET /recent` du Worker (fusionné avec le carnet local). Jamais de trajet
  ni de position envoyés ; les trajets restent dans les liens de récap WhatsApp.
- Départ (v30, décidé le 14/11) : « ▶️ C'est parti » ouvre un choix « 🚶 Balade libre » (démarre aussitôt) / « 🗺️ Choisir un
  parcours » (`locate()` → propositions sur la carte, bouton « ▶️ On y va ») ; plus de bouton « Proposer des parcours » visible ;
  bandeau de départ = « 🐾 C'est parti ! » + missions, boutons « 👍 OK » / « ✕ Annuler ».
- 🌫️ Brouillard en direct pendant la balade (`drawWalkFog`, 3 km autour de la maison) : grisé = rues neuves (pas faites depuis
  15 jours = bonus), éclairci au passage ; le brouillard de Progrès reste « à vie ».

## Version 31 : règles d'argent finales (décidé le 14/11)
- **Sortie obligatoire : 1 balade ≥ 20 min par jour** (`MONEY_MIN = 20`). La durée ne paie qu'au-delà : `walkEuros(min) =
  0,35 × ((min/25)^1,5 − (20/25)^1,5)` → 20 min 0 · 30 min 21 · 45 min 60 · 1 h 105 · 1 h 30 214 clebsous. Les **bonus** du jeu
  (objets, rues neuves, défi, trésor, photo, duo…) comptent dès 20 min. Durées proposées : 20/30/45/60/90.
- Plafond doux secret : au-delà de 15 € (gains du mois), chaque gain ÷ 4 ; plafond final 20 € (`MONEY_SOFT`, `MONEY_MAX`, `addMoney`).
  Coffres hors plafond, **seulement si ≥ 4 jours de balade sur les 7 derniers** (`regular()`).
- Malus : jour sans balade ≥ 20 min −30 (1 joker/mois) ; semaine < 6 jours −50 ; 3e balade < 20 min de la semaine −10.
  🏆 Semaine parfaite (7/7, pauses déduites) : +30 (`PERFECT_WEEK`, `game.perfect`), annoncée dans le récap de la semaine.
- Estimation par ado et par mois : rechigne ≈ 0 € · minimum chaque jour ≈ 0–4 € (bonus seulement) · 30 min la plupart des jours
  ≈ 12–16 € · 45 min et plus chaque jour ≈ 20–30 € (coffres compris).
- 🌫️ Brouillard opaque (`fogPolygon`, calque `fog` sous les tracés, ≈ 50 km, opacité .93) pendant la balade (rues faites < 15 j
  visibles) et dans Progrès (toutes les rues déjà vues).
- Balade (v31, retours du 14/11) : carte plein écran au-dessus de la barre du bas (`--wbh` via ResizeObserver), en-tête et accueil
  cachés ; 1er point GPS → centré zoom 17 (`firstFix`) ; bouton 📍 « recentrer » quand on a déplacé la carte ; bandeau de départ
  court (« 🐾 C'est parti pour 45 min ! », disparaît après 8 s) ; météo dans la ligne sous le chrono (plus de pop-up).
- 🐕 Fiche Tamagotchi (v32, `sheetRoxy`, ouverte en touchant Roxy en haut ou la tuile Roxy) : écran avec Roxy animée selon son
  humeur (saute si contente, triste et grise si elle attend), barres ❤️ Bonheur (`mood()`), ⚡ Forme (minutes de la semaine / 3 h 30),
  niveau, 🗺️ Exploration ; cagnotte, série, clebsous pour le prochain niveau ; bouton « ▶️ Sortir Roxy ».

## Version 33 (décidé le 14/11) : accueil allégé, menu ☰, brouillard « lampe », tuto complet
- Fiches (`openSheet`) : contenu dans `.sbody` qui défile seul, derniers `.btns` déplacés dans un pied collé `.sfoot`
  (sauf dans un formulaire), croix ✕ `#sheetX` ; la page derrière est bloquée (`lockBody` / `unlockBody`, classe `body.locked`).
- Accueil : en-tête avec bouton ☰ (`#menuBtn`, `openMenu`), Roxy Tamagotchi + humeur + 🪙 cagnotte du mois (`#purse` → `sheetMoney`),
  durée + « C'est parti », puis **une seule ligne** (`#oneLine`, priorité 🏖️ 🎂 🔥 💰 🎉 🏴‍☠️ 🎯 → `sheetToday`). Plus de tuiles ni d'onglets.
- Menu ☰ : Progrès, Tirelire (vue `shop`), Carte d'exploration, Dernières sorties, Carnet, Album (Progrès › photos), Mes rappels,
  Bonus et règles, Tuto, Changer de prénom, Superviseur (discret). Pages = `body.page` + bouton fixe `#backHome` « ← Accueil ».
- 🌫️ Brouillard « lampe » 100 % opaque : toile `FogCanvas` (L.Canvas modifié : repeint tout en `FOG_COLOR`, puis efface en
  `destination-out`) dans le calque `fog` ; chemins éclairés sur `LAMP_M` = 40 m (épaisseur recalculée au zoom), anciennes cases
  sans chemin = ronds de 55 m ; repeint pendant les glissements. Chemins gardés **seulement sur le téléphone** (`wouaf-traces`,
  `saveTrace` à la fin d'une balade, ~600 Ko max, jamais envoyés). En balade : chemins < 15 jours + chemin en cours en direct.
- 🗺️ Carte d'exploration plein écran (`openExplore`, `body.explore`, barre `#exploreBar`) centrée sur ma position avec Roxy ;
  plus de cercle des 2 km (le % reste calculé sur 2 km).
- Balade : zoom toujours au centre quand la carte suit (`setFollow`), recentrage après zoom ; Roxy placée au 1er point GPS.
  Ligne du chrono et mode poche : « 🪙 +12 · 447 au total » (`liveMoney`).
- 📖 Tuto 8 écrans illustrés (`tutoPages`, `showTuto(step, replay)`), à revoir depuis le menu ou « Les bonus ».

## Version 2.0 (APP_NUM 34, libellé « 2.0 », décidé le 14/11 : PLAN-v2.md)
- 🔑 **Superviseur « Éric », sans code** : le 1er téléphone qui prend le prénom Éric (accents et majuscules ignorés) le réclame
  (`POST /claim`, jeton aléatoire dans KV `admin` et dans `wouaf-sup` sur le téléphone ; refusé sur un autre téléphone). Les routes superviseur
  (`/check /pause /boost /dash /restore /adjust /reset /void`) acceptent le jeton (`supOk`) **ou** `SUPERVISOR_CODE` (toujours valable, 20 essais ratés/jour).
  Le menu ☰ d'Éric montre Pause · Jours bonus, Tableau de bord, Corriger, Restaurer, Annuler une balade, Tout remettre à zéro (`supAuth()`).
- 🧪 **Éric = testeur** (`isTester()` = jeton + prénom Éric) : balades, objets, brouillard et récap marchent, mais pas de tirelire (ni coffre ni trésor),
  pas d'amendes (`processMalus`/`shortMalus`), pas de rappels (menu caché, Worker `isTester` ignore `/register` et le cron). Ses balades sont envoyées
  (cs 0, `sum.test`) donc comptent pour les dernières sorties et l'humeur de Roxy.
- 🧹 **Remise à zéro** (`POST /reset`, double confirmation dans `openReset`) : le Worker efface `d: b: a: t: duo:` et `last`, écrit KV `reset` = date (ms),
  ignore ensuite les `/walk` plus vieux. `GET /pause` renvoie `reset`, `treasure`, `last`. Chaque téléphone (`applyReset`, appelé à l'ouverture, au retour dans
  l'app et à la fermeture d'une fiche) compare à `wouaf-reset-vu` ; attend la fin d'une balade et la fermeture du récap ; efface jeu, carnet, traces, album photo
  (IndexedDB), envois, sorties, tuto… **garde** prénom, rappels, `wouaf-avatar`, jeton superviseur ; `firstUse` = demain (amendes dès demain) ; écran
  « 🎉 Wouaf Balades 2.0, tout repart de zéro ! » (`showWelcome2`, clé `wouaf-welcome2`) puis tuto. Téléphone neuf : pas d'écran, juste le tuto.
- 🏴‍☠️ **Trésor** : à 2–3 km de la maison, **un seul gagnant** : `POST /treasure` (KV `t:<semaine>`) → `first` ou `found`+`by`. Le gagnant reçoit 500 clebsous
  **hors plafond** (`game.bonus`, comme un coffre, `res.hunt`, `gx.h`) ; les autres voient « 🏴‍☠️ X a trouvé le trésor ! » (`hunt.gone`, `syncHunt` via `/pause`).
  Sans réseau, pas de gain décidé tout seul (nouvel essai 30 s). ⭐ et objets inchangés.
- ❌ **Annuler une balade** : tableau de bord › ❌ Annuler › motif → `POST /void` (KV `a:<prénom>`, `type:"void"`, id = fin de balade `e` en secondes ; la balade est
  barrée dans le tableau de bord et `/recent`, `last` est recalculé sans elle). Le téléphone (`applyVoid`, via `fetchAdjust`) retire durée, bonus, défi, trésor,
  coffre, stats, album, série, semaine parfaite grâce à `gx` gardé dans l'entrée du carnet (`saveToLog`), marque `e.void` (« ❌ annulée » dans carnet et sorties,
  exclue de `walkedOn`/`walksBetween`/`lastWalk`). Seule balade ≥ 20 min du jour : amende −30 **sans joker** (`malus k:"void"` ou `game.noJoker[jour]`).
  Fiche « Balade annulée » avec motif à l'ouverture.
- Tests : `tests/worker.test.mjs` (Node : `node --test tests/worker.test.mjs`, KV simulée) et `tests/e2e.py` (Playwright, vraie page, **vrai code du Worker**
  via `tests/serve-worker.mjs` sur le port 8787, `python3 -m http.server 8000` ; Leaflet remplacé par `tests/leaflet-stub.js`, donc la carte n'est pas testée).
- À savoir : prévenir Éric de taper son prénom **avant** que les ados ouvrent l'app (sinon l'un d'eux pourrait prendre « Éric »).
- 🚨 Alerte trésor (décidé le 14/11) : si un promeneur annule sa balade (`cancelWalk`) après avoir trouvé le trésor, personne n'est payé : le téléphone envoie
  `POST /alert` (KV `alerts`) ; le tableau de bord d'Éric l'affiche avec « Redonner 500 » (`POST /alert-resolve`, ajoute une correction `/adjust` de 500) ou « Ignorer ».
- Correctifs du 14/11 au soir : `autoClaim()` à l'ouverture (prénom Éric choisi avant la 2.0 = pas de jeton → demandait le code) ; Éric pris ailleurs
  (autre téléphone, Safari au lieu de l'icône) → Superviseur › « 🔑 C'est mon téléphone » avec le code une fois (`POST /claim` + `code` : nouveau jeton,
  l'ancien ne marche plus, 20 essais/jour) ; « Payé ✓ » sans code sur le téléphone d'Éric ; tableau de bord lisible en mode sombre (`.dash .wk`).
- ✨ Nouvelle version (décidé le 14/11) : **un seul écran** « Nouveau dans la version X » (`showNewsScreen`, `NEWS[APP_NUM]`, 2–3 lignes) avant le reste
  du « Quoi de neuf ». Tuto **court de 3 écrans** (`tutoShort`) au 1er lancement et après la remise à zéro ; le tuto complet (8) reste dans ☰ › Tuto et « Les bonus ».
  Tests : `tests/e2e_claim.py`, `tests/e2e_accueil.py`.
- Libérer le prénom Éric volé ou perdu : fait avec « C'est mon téléphone » (code). Trésor : on garde l'anneau 2–3 km, même endroit pour tous.

## Version 2.1 (APP_NUM 35, décidé le 14/11 : PLAN-v35)
- ⚔️ **Duels** (menu ☰ › Duels, `sheetDuels`, `sheetDuelNew`, `ficheHTML`) : qui, 3 ou 7 jours, 🐾 Balades (plus de balades ≥ 20 min, puis minutes) ou
  🗺️ Guerre des rues, mise 0/25/50/100 (≤ tirelire de chacun : `have` envoyé + `sum.cs` du serveur). Fiche récap identique pour les deux ; 24 h pour répondre ;
  commence le lendemain (journée de l'app, 4 h). Un seul duel ouvert par personne. Annuler = les deux d'accord ; abandon = défaite ; égalité = rien ne bouge.
  Worker : KV `duels` (liste), routes `/duels /duel-new /duel-answer /duel-cancel /duel-quit /duel-map`, `/duel-admin` (superviseur), fin calculée à la lecture
  et par le cron (`getDuels`). Mises = corrections `a:<prénom>` avec `duel:1` (hors plafond, pas de carte « Message du superviseur » à part). Notifications push
  (`pushTo`) : défi reçu, accepté, refusé, rues volées, fin. Éric exclu (403), voit et annule les duels dans le tableau de bord.
- 🗺️ **Guerre des rues** : seulement pendant un duel « streets », l'app ajoute `cells` (cases `cellOf` ≈ 100 m, sans tracé ni horaires) à l'envoi `/walk` d'une balade
  ≥ 20 min ; passer sur une case de l'autre la vole (`lost`). Carte `sheetDuelMap` (rectangles orange / violet, sans brouillard). Cases effacées à la fin du duel.
- 🏅 **Record du mois** : KV `rec:AAAA-MM` (plus longue balade valide, Éric exclu), renvoyé par `/walk` (`record`) et `GET /pause` ; +50 hors plafond (`RECORD_CS`,
  `game.recWins` pour le retirer si la balade est annulée ; `/void` recalcule le record). Affiché dans Progrès, sur l'accueil, et carte « X a battu le record ».
- 💎 Accueil : la ligne importante montre d'abord le duel (`duelLine`), puis les gros lots (`lotsHTML`) : trésor doré tant qu'il n'est pas gagné, coffre (chaud ou pas),
  record, « Lance un duel ». L'accueil remplit l'écran (`main.wrap` en colonne). Retour dans l'app = `startupDigest` (résultats de duel sur les deux téléphones).
- Tests : `tests/duels.test.mjs` (Node) et `tests/e2e_duels.py`. Relancer `tests/serve-worker.mjs` après une modification du Worker (il garde l'ancien code).
- Retours du 14/11 (19 h) : défi sans réponse = expiré au bout de **6 h** (`DUEL_TTL`) ; l'adversaire peut **proposer une autre mise** (`/duel-counter` : l'ancien défi
  devient `countered`, nouveau défi dans l'autre sens avec `counterOf` et `was`) ; celui qui a lancé peut « Retirer » ou « Changer le défi ».
  👀 **Dans son ombre** (`shadowCheck` dans `onFix`, `shadowClear` à la fin) : pendant une balade d'un duel « Guerre des rues » commencé, les rues de l'autre sont en
  violet sur la carte (`/duel-map`, rafraîchi toutes les 10 min) et un toast + petit tic préviennent quand on entre dans l'une d'elles (une fois par rue).
- Retours du 14/11 (19 h 30) : champ prénom lisible en mode sombre (`.sheet input` dans le bloc sombre) ; prénom Éric refusé → champ code dans la fiche du
  prénom (`#whoSup`, « C'est moi ») ; « Quoi de neuf » = **une carte à la fois** (plus de glissement horizontal, qui coinçait sur iPhone) ; messages de la fenêtre
  Superviseur et de la remise à zéro aussi en bandeau (`toast`).
- Retours du 14/11 (20 h) : confettis calés sur le temps (même vitesse à 30/60/120 images/s) et jusqu'en bas de l'écran (7 s max) ; Éric voit ☰ › ⚔️ Duels
  en **aperçu** (`duelPreview`, `duelPrev` : formulaire et fiche avec les vrais prénoms de `/recent`, envoi désactivé) ; tableau de bord : % d'exploration
  (`sum.fog`, un chiffre, aucun trajet) et duel en cours de chaque promeneur.
- 📈 Statistiques d'utilisation (décidé le 14/11, chiffres seulement) : `wouaf-usage` (par jour, 14 j : `o` ouvertures, `s` secondes dans l'app, `p` pages vues =
  titre `<h2>` de chaque fiche + onglets + carte + balade), envoyé par `sendUsage` (`POST /usage`, KV `use:<prénom>`, Éric ignoré) à l'ouverture et quand l'app
  passe en arrière-plan ; tableau de bord : « 📱 7 derniers jours : N ouvertures · X min dans l'app » + 5 pages les plus vues. Effacé par la remise à zéro.
- Retours du 14/11 (20 h 10), les 6 points UX : **une seule fenêtre** à l'ouverture (nouveautés + « Quoi de neuf » empilés, `.dstack`, un bouton ;
  `showNewsScreen` n'est plus appelé à l'ouverture) ; mode sombre relu (album, trophées, accessoires, puces du tuto, sélecteurs) ; tout message `role=status`
  d'une fiche hors de l'écran → bandeau (MutationObserver sur `#sheet`) ; boutons « ❌ Annuler » du tableau de bord plus grands ; tuto court : « rue neuve »
  expliquée ; menu d'Éric : une seule entrée « 🔑 Superviseur » (`sheetSupMenu`).
- 🔒 Statistiques **seulement avec l'accord du promeneur** (`wouaf-stats-ok`, décidé le 14/11) : carte de choix en tête de la fenêtre d'ouverture tant qu'il n'a
  pas répondu (`statsCardHTML`, « ✅ D'accord » / « Non merci »), avec le rappel de ce qui reste privé (`PRIVACY_TXT`) ; changer d'avis : ☰ › 🔒 Vie privée
  (`sheetPrivacy`). Non = rien compté, chiffres effacés sur le serveur.
- Retours du 14/11 (21 h) : gros lots visibles aussi pour Éric (testeur) ; trésor annoncé sur l'accueil même sans maison (avant la 1re balade / après la
  remise à zéro), caché seulement une fois trouvé cette semaine (`wouaf-tresor`).
- 📲 Bouton « Sortir Roxy » (décidé le 14/11 ; un vrai widget iPhone est impossible pour une web app) : lien `#go` (`goFromShortcut`, aussi sur `hashchange`)
  = balade libre tout de suite (durée choisie en dernier) ; ☰ › 📲 Bouton « Sortir Roxy » (`sheetShortcut`) : copier le lien + étapes Raccourcis › « Ouvrir les URL »
  › icône `sortir-roxy.png` (Roxy + ▶️) via « Sur l'écran d'accueil ». **Lien testé par Éric : `webapp://<hôte><chemin>#go`** (ouvre l'app, pas Safari ; la forme avec https ne marche pas). `SHORTCUT_URL` = lien iCloud du raccourci d'Éric (14/11) → bouton « ⬇️ Télécharger le raccourci ». Test : `tests/e2e_go.py`.
  À vérifier sur iPhone : le raccourci doit ouvrir l'app de l'écran d'accueil, pas Safari (stockages séparés).
- 📲 Fenêtre d'ouverture : carte « Sors Roxy en un seul geste » **une fois par téléphone** (`wouaf-sc-tip`, pas pour Éric), bouton « Je l'installe » → `sheetShortcut` ;
  dernière page du tuto court : astuce ☰ › 📲.
- Correctif 14/11 (22 h 30) : intro vue deux fois après la remise à zéro (une mise à jour en attente rechargeait la page en fermant l'écran « tout repart »,
  en plein tuto) → `introRunning` (écran d'accueil + tuto non rejoué) bloque `applyUpdate` et les rechargements de `closeSheet` jusqu'à la fin du tuto.
- ⚔️ **Arène** sur l'accueil (décidé le 14/11, 22 h 30 : « plus ludique, les enjeux, la compétition ») : `arenaHTML` (carte violette, classes `.arena`, `.atag`, `.bet`)
  → défi reçu (VS, pulse), duel en cours (face-à-face « Toi a – b X » avec barres, phrase « Tu mènes ! » / « X mène… » / « Égalité… »), défi envoyé, ou
  « ⚔️ Défier X » (3 adversaires max). À droite, le pari : « 🎲 ± mise 🪙 » (ou « pour la gloire »). En tête des gros lots pendant un duel ou un défi reçu.
  Éric : arène en aperçu. La ligne importante ne montre plus le duel.
- 🎲 **Que des paris** (décidé le 14/11, 22 h 40) : mises 25 / 50 / 100 seulement (`DUEL_STAKES` dans l'app et le Worker, 0 refusé) ; il faut ≥ 25 dans les deux
  tirelires (sinon « Voir la fiche » grisé avec un message) ; contre-proposition parmi les autres mises.

## Version 2.2 (APP_NUM 36, décidé le 14/11 : maquettes « accueil A » et « menu C »)
- 🏠 **Accueil sur un seul écran** (testé à 393 × 760, iPhone sans barres) : en-tête plus fin, humeur sur une ligne (`.moodBtn .mt`), « Combien de temps ? »
  caché, bouton « C'est parti » compact (« jusqu'à N 🪙 clebsous », le détail durée + bonus reste dans « 🎁 Bonus ? »), astuce courte « 💡 1 h : jusqu'à N (×1,5) ».
  Gros lots = **3 tuiles** côte à côte (`.ltiles .lt`, même `data-lot` qu'avant), titre « 💎 Les gros lots », arène raccourcie ; plus de `min-height` sur `main.wrap`.
- ☰ **Menu en tuiles** (`openMenu`) : 4 grosses tuiles (`.mgrid` : Progrès, Tirelire, Duels, Exploration), liste courte (`.mlist` : sorties, carnet, album, bonus,
  🔑 Superviseur pour Éric), réglages en icônes (`.micons` : rappels, raccourci, prénom, vie privée, tuto), pied « Superviseur » discret + « À propos · version »
  (`#muAbout`, fiche avec les crédits du `<footer>`, désormais caché). Mêmes id `mu…` qu'avant.
- Tests : `tests/e2e_accueil.py` vérifie l'accueil et le menu sans défilement.

## Version 2.3 (APP_NUM 37, décidé le 15/11 : « Roxy plus vivante », lot 1 points 2, 3, 4 ; le reste attend)
- 🐶 **Roxy parle** : bulle sous l'en-tête (`#heroSay`, `#sayBtn`, classe `.say`). À l'ouverture et au retour dans l'app, phrase d'accueil (`sayHello` :
  1re balade, « Merci pour tout à l'heure » / « X m'a sortie tout à l'heure » < 3 h, « Je m'ennuie » ≥ 14 h, « Tu me manques » ≥ 24 h), sinon une phrase au hasard
  (`sayPool` : heure du jour, week-end, trésor, coffre chaud, série, duel, record, phrases générales ; `sayNext` évite les 6 dernières). Toucher la bulle = autre phrase.
  L'humeur reste en barre sous « Salut X » (toucher = dernières sorties). Aucune donnée nouvelle envoyée.
- ❤️ **Caresser Roxy** (`bindPet`, accueil et fiche Roxy) : glisser le doigt sur la photo → cœurs (`.heart`), queue qui remue vite (`.petted`), petit tic, phrase contente ;
  un glissement n'ouvre pas la fiche (`petAt`).
- Place gagnée : titre « Les gros lots » retiré (tuiles seules), tuiles un peu plus basses, arène « Qui sortira le plus Roxy ? Mise des clebsous ! ».
- En attente (décidé le 15/11) : rappels « à la voix de Roxy », lot 2 (rythme de la journée, souvenirs, journal), lot 3 (photos par humeur, tenues, anniversaire), lot 4 (balle, réactions en balade).
- 🧭 **Classement des explorateurs** (décidé le 15/11 : « de l'enjeu », **seulement la couronne**, à la semaine) : le Worker calcule, pour la semaine lundi–dimanche
  (journée de l'app, 4 h ; `weekOfDay`, `explorers`), 3 × rues neuves + objets ramassés des balades ≥ 20 min non annulées (Éric exclu), et `GET /pause` renvoie
  `explo = { wk, rank:[{w, r}], prev:{ wk, rank } }` : **seulement les places** (ex aequo = même place), jamais les points. L'app envoie `nc` (rues neuves, `res.cells`)
  et `ob` (objets, `res.got`) avec `/walk`. Accueil : carte `#exploCard` (`exploHTML`, podium 3 premiers, « Toi », astuce « tu passes devant X ») à la place de la ligne
  des missions ; fiche `sheetExplo` (podium, règles) ; lundi : carte dans « Quoi de neuf » (clé `wouaf-explo-vu`). 👑 **Couronne** sur Roxy (`wearCrown` dans `roxyHTML`)
  chez le 1er de la semaine passée, toute la semaine. Pas de clebsous. Test : `tests/explo.test.mjs`, `tests/e2e_explo.py`.
- Les missions du jour passent dans la bulle de Roxy (`sayMission` : pause, anniversaire, jour bonus, défi du jour) et dans le menu (📋 `#muToday` → `sheetToday`).
  Arène sans duel = une ligne (`.arena.slim`, un seul bouton) ; sur l'accueil, pas de phrase sous le face-à-face (`#home .arena .atag`).

## Version 2.4 « Croquette » (APP_NUM 38, décidé le 15/11 entre 0 h 50 et 2 h 20 ; ⚠️ règle : ne coder que sur demande explicite)
- 🏠 **Gros bouton** (`#goCard`) : mini-carte du quartier en canvas (`drawMiniMap` : cases vues, chemins `wouaf-traces`, Roxy à la maison, % exploré, flèche du trésor ;
  toucher = carte d'exploration) qui **prend toute la place restante** (`fitHome`, mesure le bas de `#homeFoot`, jamais de défilement) ; « ▶️ C'est parti ! » / « Encore une ? »
  + gain (`updateGo`) ; objectifs (`#goObj` : défi, trésor, coffre chaud ou place d'explorateur → `sheetToday`) ; durées dans le bouton (étiquette « ×N » sur la durée conseillée,
  `.sug`) ; « où j'en suis » (`#goStat` : ma sortie du jour + dernière sortie de Roxy + 🔥 série → `sheetOuts`). Plus de « Combien de temps ? » ni de ligne « Bonus ? ».
- 🌤️ Météo (`loadWx`, Open-Meteo, coordonnées arrondies de la maison, cache 30 min `wouaf-meteo`) : pastille sous « Salut X » (`wxText`) ; Roxy en parle (`sayWeather`)
  seulement si elle n'est pas sortie depuis ≥ 3 h. L'humeur courte s'affiche s'il n'y a pas de météo.
- Classement des explorateurs sur une ligne (`.explo.one`, l'astuce est dans l'aria-label et la bulle) ; gros lots or / **argent** (coffre) / **bronze** (record) + **4e tuile
  violette « ⚔️ Défier »** quand il n'y a pas de duel en cours (sinon la carte de l'arène complète).
- 🔢 Ligne du bas `#homeFoot` : « v2.4 « Croquette » » (`CODENAMES`) + compteur de la famille (KV `fam` du Worker, `GET /pause` → `wouaf-fam`).
- 🤫 **Secret** : 17 touchers à la suite (< 1,5 s entre deux) sur `#homeFoot` (`EGG_N` = lettres de « Wouaf Wouaf Balades ») → `eggOpen` : Roxy 😎, stats cachées,
  **+500 clebsous hors plafond une seule fois par ado** (`game.egg`, `game.bonus`) ; Éric : pas de gain. Indices dans la bulle (`eggHint`, un par semaine à partir du 16/11).
- 🗺️ **Écran de balade B** : missions en haut (`#wChips` : objets, rues neuves, photo ; cibles selon la durée `walkTargets`), trésor = flèche au bord (`#wTreasure`),
  pas 🐾 tous les ~28 m (`addPaw`, ligne du trajet discrète `TRACK_STYLE`), toucher Roxy → `#roxyMenu` (pipi, caca, photo, ⋯ = duo / alerte) ; en bas gros chiffres
  (`walkNums`), une ligne (`renderWLine` : radar > classement > astuce) et deux boutons : 🌙 Poche et ⏹ **Fini en appui long 1 s** ; la barre se réduit après 10 s
  (`wakeBar`, classe `.mini`) ; objets qui s'envolent vers le compteur (`flyPlus`) ; fête « Sortie validée » à 20 min. Les anciens boutons existent toujours (cachés).
- 👃 **Flair** : toutes les 15 min (au quart d'heure, dès 5 min de balade) une piste fraîche à ~100 m pendant 3 min, +5 (`spawnTrail`, `flairTick`, `trailCheck`),
  bandeau violet `#wFlair`, message en mode poche. Le téléphone envoie `POST /walk-live` (on:1 + heure de départ / on:0), **jamais de position** ; le cron du Worker (`flairs`, KV `live`)
  envoie la notification « 👃 Roxy a flairé quelque chose ! » (tag `wouaf-flair`) ; `/walk` et la remise à zéro effacent l'entrée.
- 💡 Bulles d'aide (`coach`, clé `wouaf-tips`, une fois par sujet : toucher Roxy, flair, barre réduite ; « Garde le doigt » à chaque appui trop court).
- ❓ Menu : « Aide » (`sheetHelp` : tuto complet, bonus et règles, questions fréquentes, revoir les bulles) remplace « Bonus et règles » et l'icône Tuto. Tuto refait (8 + 3 écrans).
- 🐛 Plus de « Bravo ! 0 min » collé sous l'accueil : `setStatus` passe en bandeau en haut hors carte ; balade < 2 min = « Balade trop courte : pas notée ».
- Tests : `tests/e2e_balade.py` (écran de balade, flair, Fini), `tests/e2e_accueil.py` (gros bouton, secret, météo, aide), `tests/explo.test.mjs` (walk-live, flair, fam).
- En attente (idées, pas de feu vert) : échange de balades payé entre ados (règles à trancher), bouton « Signaler un bug » vers un groupe WhatsApp dédié.

## Version 2.5 « Caviar » (APP_NUM 39, décidé le 15/11 entre 2 h 38 et 3 h 09, codé à 3 h 52 sur demande)
- 🌙 **Accueil « nuit » épuré** : classe `body.nuit` (posée par `setNuit`, MutationObserver sur les classes du body) quand on n'est ni en balade, ni sur une page,
  un récap, la carte ou l'exploration ; fond #0b0e13, cartes #141922, ivoire #f3efe6, titres Didot ; `theme-color` suit. Les fiches, la balade et les pages gardent leurs couleurs.
- **Doré seulement pour le gros lot** (choix « B ») : tracés de la mini-carte, contour de Roxy, tirelire et flèche du trésor en ivoire/gris. Le bouton « C'est parti »
  (verre, liseré émeraude) devient doré (`.hot`, ligne `#goLot`) quand le trésor est libre (`huntOpen`) ou que le coffre est chaud.
- 👑 **Couronne** : vraie couronne sur Roxy (`wearCrown`, 1er la semaine passée), sinon **couronne fantôme** grise (`#crownBtn.ghost`) ; toucher = `sheetExplo`.
  Plus de barre de classement sur l'accueil. Petite 👑 qui pulse dans le bouton (`#goCrown`) quand cette balade peut te mettre 1er (2e, ou personne classé). Pas de médaille.
- 🎯 **Une seule icône d'objectifs** en haut à droite de la mini-carte (`#goObj`, pastille = défi + trésor + coffre chaud restants, ✓ quand tout est fait) → `sheetToday`.
- **Petite ligne sous le prénom** (`heroLine`, `#hLine` → `sheetOuts`) : « ☀️ 14° · ✓ sortie ce matin · 🔥 5 » / « attend depuis 6 h » (pas de 🔥 à 0). `#goStat` caché.
- 🐶 **Roxy ne parle que quand on touche sa photo** (`showSay`, bulle 6 s par-dessus la carte ; toucher la bulle = `sheetRoxy`) ; plus de bulle permanente.
- Durées en **pattes 🐾 qui grossissent** (`updateGo` ajoute `<em>`, `.done` / `.on`, étiquette verte « ×N ») + barre émeraude `#durFill`.
- Tuiles du bas pleines, chiffres seuls (or sourd, argent, bronze, violet). Ligne du bas « v2.5 · CAVIAR » + petite ligne famille.
- Tests : `tests/e2e_accueil.py` (nuit, ligne, couronne fantôme, bouton doré, bulle au toucher), `tests/e2e_explo.py` (vraie couronne, 👑 qui pulse).

## Version 2.6 « Croquette » (APP_NUM 40, décidé le 15/11 entre 9 h 09 et 9 h 50 : PLAN-v40-croquette dans le projet)
- 🏷️ Nom de code **toujours « Croquette »** (`CODENAMES`), seul le numéro change.
- 🔍 **Lisibilité** : `--muted` foncé (#4d5549 clair, #bcc6bd sombre, #b6becb sur l'accueil nuit), plus de texte < 12,5 px (12 px → 13 px), moins de textes
  estompés (`opacity`). **Bug corrigé** : les fiches ouvertes depuis l'accueil « nuit » héritaient du texte ivoire (`body.nuit .sheet{color:var(--ink)}`).
  Carte verte de Progrès plus foncée. Audit de contraste automatique (Playwright) sur 13 écrans, clair et sombre.
- 🔍 **La page ne se zoome plus** (bug du 15/11 : pincer zoomait aussi la barre du bas) : viewport `maximum-scale=1, user-scalable=no`, `gesturestart`/
  `touchmove` à 2 doigts bloqués **hors** `.leaflet-container`, `touch-action:manipulation`. Pas de blocage du double-toucher (mode poche, secret).
- 🗺️ Cartes un cran plus loin : balade zoom 16 (au lieu de 17), exploration 15 ; l'exploration ne se recentre plus toute seule quand la position GPS
  arrive si on a déjà touché la carte (`exploreTouched`).
- ☁️ **Trésor = grand nuage doré flou** (`huntCloud`, `HUNT_CLOUD` = 600 m, centre décalé de 150–450 m du trésor, le même pour tous) à la place du cercle
  orange de 200 m. Flèche au bord (`#wTreasure`) = direction et distance du **nuage** (« fouille ! » dedans) ; la toucher = la carte va sur le nuage
  (`cloudBounds`, 📍 pour revenir). Mini-carte : halo doré + « ☁️🏴‍☠️ x km » ; toucher la flèche ou la tuile Trésor = exploration centrée sur le nuage
  (`openExplore(true)`). Le radar (< 150 m) prend le relais.
- ☁️ **Nuage argenté du coffre chaud** (`chestCloud`, `CHEST_CLOUD` = 350 m, `CHEST_CLOUD_X` = ×2) : quand `chestChance() > 0`, un coin peu exploré
  (cases `game.seen` absentes) à 0,7–1,8 km de la maison, tiré chaque jour (`game.chestCloud`) ; chance de coffre doublée dedans. Carte de balade (💰 pâle),
  exploration, mini-carte ; tuile Coffre chaud = exploration centrée dessus (`openExplore("chest")`). Calculé sur le téléphone, rien n'est envoyé.
- 🥣 Rappels de soin sur le récap (`careBox`, sans clebsous, à cocher) : eau (« Il fait X° » si ≥ 25°, `HOT_C`), 🦴 friandise si ≥ 45 min (`TREAT_MIN`).
  Pas de goutte d'eau (ça fait penser au pipi).
- 🐕 **Copains chiens** (`wouaf-copains` sur le téléphone : id, n, c, last, note) : bouton 🐕 dans le menu de Roxy en balade (`sheetCopWalk`, position gardée),
  « Tu as croisé un copain ? » sur le récap (`copRecapBox`), ☰ › Copains (`sheetCopains`, fiche : renommer, note, supprimer).
- 📍 Repères de balade (`addPin` → `gw.pins` : p pipi, c caca, d copain, t trésor) gardés **avec le chemin** (`wouaf-traces` : `w` prénom, `t`, `p`), jamais envoyés.
  Récap : « 💧 Roxy a marqué N territoires ».
- 🔥 **Carte de chaleur** (☰ › Carte de chaleur, `sheetHeat`, carte Leaflet dans la fiche) : seulement les chemins du promeneur (`myTraces` : `w` = prénom,
  ou sans prénom = anciens chemins de ce téléphone), calques 🐾 💧 💩 🐕 🏴‍☠️, période 7 j / 30 j / tout, territoire en km² (cases × 0,0095).
- 🔊 **Sons** (WebAudio) : « cling » (`ding`), aboiement en fin de balade (`bark`), fanfare trésor/coffre (`fanfare`). Bouton pour couper : ☰ › 🔊 Sons et
  ⋯ pendant la balade (`wouaf-son`, 0 = coupé). Le mode silencieux de l'iPhone coupe déjà les sons de la page.
- 💶 **Paie à la semaine** (remplace la paie du mois ; `offerPayday` neutralisé) : `weekPayRoll` à la 1re ouverture d'une nouvelle semaine (journée de l'app) :
  paie = `moneyAll()` (somme des `moneyOf` de tous les mois) − `game.wkBase.cum` ; `game.weeks[AAAA-MM-JJ du lundi]` (clés complétées par `padK`).
  1re fois : base = total − balades de la semaine en cours du carnet. Carte « Jour de paie » dans le « Quoi de neuf » ; **révélation 100 clebsous = 1 €**
  à la 1re paie (`game.reveal`). Envoi `POST /week-pay` → KV `pays` (12 semaines par promeneur) ; tableau de bord : « 💶 Paies de la semaine » avec
  « Versé ✓ » (`POST /pay-mark`, superviseur) ; `/pause` renvoie `paid` → `wouaf-paid` ; Tirelire : « Paies des semaines ». Plafond toujours mensuel.
  Notification du dimanche soir : « Demain, c'est jour de paie ». La remise à zéro efface `pays`.
- 🎒 **Heures de cours** (☰ › Mes rappels : début/fin du lundi au samedi + « 🏖️ Vacances scolaires ») : `rap.cours`, `rap.vac` envoyés avec `/register`
  (`cleanCours`). Worker : aucune notification pendant un cours (`classEnd` dans `run` et `pushTo`, donc flair et duels aussi) ; un rappel prévu pendant
  un cours part à la fin du cours.
- 📊 **Roxy en chiffres** (`roxyNumbers`, en haut de Progrès) : km et « pas de chien » depuis le début (carnet du téléphone), cap atteint (`KM_PLACES`),
  et pour le promeneur : heure préférée, jour le plus actif, mois record.
- ☰ Menu : liste sur deux colonnes (tient sur un écran avec Carte de chaleur et Copains), icône 🔊 Sons.
- Pas dans cette version (décidé le 15/11) : planning et « je ne peux pas » (chaque ado doit sortir Roxy chaque jour : le relais n'a pas de sens).
- Tests : `tests/e2e_v26.py` (navigateur), `tests/worker.test.mjs` (cours, paies). Les tests ouvrent l'app avec `wouaf-vu` = 40.

## Version 2.7 « Croquette » (APP_NUM 41, décidé le 15/11 entre 10 h 17 et 10 h 24 : PLAN-v41-nuages dans le projet)
- 🐛 **Carte d'exploration vide** (écran blanc + barre verte : on croyait que la balade démarrait) : la règle `body:not(.hasmap)… #map{display:none}` la cachait ;
  corrigé par `body.explore #map{display:block !important}`. Touchers mini-carte, Roxy de la mini-carte, tuiles trésor/coffre → exploration visible.
- ☁️ **Nuages** sur les deux cartes (balade et exploration) : `FOG_COLOR` = blanc doux #f3f4f1 ; zones peintes dans la même toile (`FogCanvas._draw`, `fogZones`) :
  **doré** = trésor (`huntCloud`, 600 m), **argenté** = coffre chaud (`chestCloud`, 350 m), dégradé radial ; tout s'efface le long des chemins.
  Plus de cercles à part (halos de la 2.6 retirés). **En balade, tout ce qui a déjà été fait reste visible** (`fogData(false, …)`), comme en exploration.
  Pattes 🐾 avec ombre foncée, trajet en pointillés bruns (lisibles sur le blanc).
- 🐛 **Appui long sur « Fini »** : plus de texte sélectionné sur le récap (`#walkbar` sans sélection, `body.nosel` pendant que le doigt est posé, sélection effacée).
- Tests : `tests/e2e_realmap.py` avec la **vraie** carte Leaflet 1.9.4 (construite par `tests/build-leaflet.sh` : clone GitHub + `bun build`) : mini-carte,
  exploration visible, pixels du nuage (blanc, doré, chemin découvert), tuile trésor, Fini en appui long. Les autres tests gardent le faux Leaflet.

## Version 2.8 « Croquette » (APP_NUM 42, décidé le 15/11 entre 10 h 33 et 10 h 39 : PLAN-v42 dans le projet)
- 👆 **Toucher la mini-carte = « Encore une ? »** (`#miniMap` → `#freeWalk`) : fiche « On part comment ? » avec 3 choix : 🚶 Balade libre · 🗺️ Choisir un parcours ·
  ☁️ **Carte d'exploration** (`#chExplo`, nouveau). La carte d'exploration reste aussi dans le menu ☰.
- 🐾 **Motif du nuage** (choix n° 1 d'Éric) : petites pattes très pâles (`fogPattern`, tuile 64 px, 2 pattes, gris 15 %) peintes par `FogCanvas._draw`
  par-dessus le blanc, le doré et l'argenté ; effacées avec le nuage le long des chemins.
- « Exploré à 0 % » et mini-carte vide : normal après « Tout remettre à zéro » (plus aucune case vue) ; se remplit dès la 1re balade.

## Version 2.9 « Croquette » (APP_NUM 43, décidé le 17/11 en Wouaf 6 : lot 1 = trésor accessible + carte du superviseur)
- 🏴‍☠️ **Trésor plus près** : 0,8–1,5 km de la maison (`HUNT_MIN`, `HUNT_MAX` ; avant 2–3 km, trop loin pour les balades du quotidien).
  Nuage plus petit : `HUNT_CLOUD` = 400 m, centre décalé de 100–300 m. Les anciens trésors de la semaine (sans `v:2`) sont recalculés, sauf s'ils sont déjà trouvés.
- 🛣️ **Toujours sur une voie ouverte** (retour du 16/11 : trésor dans une résidence privée) : `snapHunt` interroge **Overpass** (`OVERPASS`, `HUNT_WAYS`) à 250 puis 600 m
  et pose le trésor sur le point le plus proche (`nearestOnWays`) d'une rue / chemin piéton ; exclus : voies de service (allées, parkings), `access` privé / interdit,
  `foot=no|private`. Photon n'est plus utilisé pour le trésor. Pas de réponse = nouvel essai à la prochaine synchro (`loadPauses`).
- 📌 **Superviseur › 🏴‍☠️ Carte du trésor** (`openHuntAdmin`, carte Leaflet dans la fiche) : maison, trésor, nuage vu par les promeneurs ; toucher la carte ou faire glisser 🏴‍☠️
  puis « Mettre le trésor ici » → `POST /hunt-move` (superviseur, KV `hpos` = { wk, lat, lon, at }) ; « Placement automatique » = `clear`. `GET /pause` renvoie `hpos`
  (→ `wouaf-hpos`) ; `weekHunt` le prend tel quel pour la semaine `wk` (même endroit pour tout le monde, pas recalé, `hunt.moved = at`). Déplacement impossible une fois trouvé.
  La remise à zéro efface `hpos`.
- Tests : `tests/e2e_v43.py` (vraie carte, Overpass simulé), `tests/worker.test.mjs` (/hunt-move).

## Version 3.0 « Croquette » (APP_NUM 44, décidé le 17/11 en Wouaf 6 : lot 2 superviseur)
- 🏠 **Maison de la famille** placée par Éric (Superviseur › 🗺️ Carte du superviseur : toucher la carte + « Maison ici », ou « 📍 Je suis à la maison »,
  confirmation si elle existe déjà) → `POST /home-set` (KV `home`, **arrondie à 0,002° × 0,003° ≈ 200 m** : le dépôt est public, jamais l'adresse exacte).
  `GET /pause` renvoie `home` (→ `wouaf-fhome`) ; `applyFamilyHome` remplace `game.home` de chaque téléphone (et oublie son nuage argenté du jour).
  Changer la maison efface un trésor automatique (`hpos.auto`), jamais un trésor placé à la main. La remise à zéro garde la maison.
- 🏴‍☠️ **Un seul trésor pour tous** : le téléphone d'Éric publie son trésor automatique une fois recalé (`publishHunt` → `/hunt-move` avec `auto:1`) ;
  le Worker ne remplace jamais une position de la même semaine par une automatique. `weekHunt` recalcule si la maison change (`hunt.hk`). Sans publication,
  chaque téléphone calcule le même trésor à partir de la maison commune.
- ☁️ **Nuages argentés** : chaque ado envoie le nuage du jour de son coffre chaud (`sendCloud` → `POST /cloud`, centre d'une zone de 350 m, jamais sa position ;
  `off` quand il n'y en a plus ; clé `wouaf-cl-sent`) → KV `cl:<prénom>` (48 h) ; lus **seulement par Éric** (`POST /clouds`, superviseur). Éric n'envoie rien.
- 🗺️ **Carte du superviseur** (`openHuntAdmin`, remplace « Carte du trésor ») : sans balade ni nuages : maison, trésor (glisser ou toucher + « Trésor ici »),
  nuage doré, nuages argentés avec prénom, résumé en haut. Exploration ouverte au superviseur même sans maison (`openExplore`).
- 🏴‍☠️ 💰 **Fiches des gros lots** (tuiles de l'accueil ; avant, les deux ouvraient `sheetBonus`) : `sheetTreasure` (carte dorée, 500, un seul gagnant, distance
  et direction depuis la maison, temps restant jusqu'à lundi 4 h, « ▶️ J'y vais ! » = `goNow`, « ☁️ Voir le nuage doré ») ; `sheetChest` (carte argentée, chaud /
  dort / se réveille dans N jours, % de chances, règles, « Voir le nuage argenté », « 🎁 Ce que vaut chaque bonus » → `sheetBonus`). Classes `.trez`, `.tz-l`.
- 🐛 Dates sans zéro (`dayKey` / `weekKey` : « 2026-12-7 ») acceptées par `/hunt-move` et `/cloud` (bug de la 2.9 en décembre).
- Tests : `tests/e2e_v44.py`, `tests/worker.test.mjs` (home-set, auto, clouds) ; `e2e.py`, `e2e_realmap.py`, `e2e_duels.py` adaptés.

## Version 3.1 « Croquette » (APP_NUM 45, décidé le 17/11 en Wouaf 6 : lot 3, retours des promeneurs)
- 📷 **Bouton Photo visible** : 3 gros boutons en bas de la balade, `#camBtn` « 📷 Photo » (clique `#photoBtn`) · 🌙 Poche · ⏹ Fini (retour : une personne âgée ne trouvait pas la photo,
  cachée dans le menu de Roxy, qui reste aussi).
- 🌙 **Mode poche : glisser la patte** (`#pkSlide`, `#pkKnob`, pointer events) jusqu'à 85 % du rail pour revenir ; le double toucher est supprimé (il se déclenchait dans la poche).
- 📲 **Groupe WhatsApp « Roxy »** (`WA_GROUP`, `waHint()`) : consigne verte juste au-dessus du bouton « 📩 Envoyer au groupe « Roxy » » du récap et des paies (retour : récap envoyé au
  mauvais contact). Le partage reste le menu Partager de l'iPhone (choix d'Éric).
- Tests : `tests/e2e_v45.py` ; `e2e.py` : la balade de référence de Zoé suit l'horloge du test (`NOW`), plus l'heure réelle (le test échouait après 15 h).

## Version 3.2 « Croquette » (APP_NUM 46, décidé le 17/11 en Wouaf 6 : anti-oubli ; contient aussi la 3.1)
- 😴 **Anti-oubli** (retour du 16/11 : la fin automatique près de la maison a arrêté une balade, la promeneuse a relancé puis oublié → 1 h 30 comptée) :
  `checkForgot` (à chaque tic de `updateWalk`, aussi juste après une reprise) ; `stillSince` = début du groupe de derniers points du trajet à moins de `STILL_R` (60 m,
  ou la précision jusqu'à 120 m) ; immobile depuis `STILL_MIN` (12 min) → bandeau « 😴 Tu ne bouges plus depuis N min. La balade est finie ? » (`askForgot`, mode poche fermé,
  petit tic) « ⏹ Oui, terminer » / « Je continue » (pas de nouvelle question avant 12 min) ; sans réponse en `STILL_WAIT` (3 min) → arrêt automatique.
  Dans les deux cas **`stopWalk(cutAt)` coupe la balade au moment où on s'est arrêté (+1 min)** : trajet tronqué, durée, argent et carnet recalculés ; toast « le temps
  immobile ne compte pas ». Balade de plus de `LONG_MIN` (2 h 30) → même question une fois, sans coupe. La fin automatique près de la maison est inchangée.
- Tests : `tests/e2e_v46.py`.

## Version 3.3 « Croquette » (APP_NUM 47, décidé le 17/11 en Wouaf 6 : historique)
- 📖 **Journal de bord** (`sheetJournal`) : **toucher Roxy sur l'accueil** (`#heroDog`, après le saut ; avant : bulle) ; Roxy parle en haut (`.jhead`, `.jsay`, `sayNow`/`sayNext`) ;
  « Depuis le début, en famille » (balades, km, temps dehors, rues neuves : `fam` du Worker, `fam.min` ajouté) ; pipis / cacas ; « Qui sort Roxy ? » par promeneur
  (cette semaine, 30 jours, dernière, record, km) ; « Mes balades » (carnet du téléphone, cliquables) ; boutons Dernières sorties / Fiche de Roxy.
  Worker **`GET /journal`** (public, chiffres seulement : par promeneur sur ses 60 dernières balades non annulées + `fam`). La bulle (`showSay`) reste pour les autres cas.
- 🗺️ **Revoir une balade** (`sheetWalk(id, back)`) : carte Leaflet du trajet du carnet (`e.line`), 🟢 départ, 🏁 arrivée, repères 💧💩🐕🏴‍☠️ de `wouaf-traces` (trace dont `t` est à
  moins de 20 s de `e.id`), durée, distance, vitesse, clebsous (`recap.eu`), « Refaire ce trajet », « Renvoyer au groupe Roxy », « ← Retour ». Ouvert depuis le journal,
  le carnet (toucher une balade ; avant : tracé sur la carte cachée), les dernières sorties (seulement **mes** balades, classe `.entry.tap`) et Tirelire › Paies des semaines
  (`sheetWeekWalks(wk)` : balades de la semaine). Les trajets ne quittent jamais le téléphone ; Éric voit ceux des autres via les liens des récaps WhatsApp.
- Tests : `tests/e2e_v47.py` (vraie carte), `tests/worker.test.mjs` (/journal) ; `e2e_accueil.py` adapté (toucher Roxy = journal).

## Version 3.4 « Croquette » (APP_NUM 48, décidé le 17/11 en Wouaf 6 : gains du quotidien, express, paie du dimanche)
- 💶 **Budget du mois réparti** : `paceAllowed()` = `MONEY_SOFT` (15 €) × jour / jours du mois + `PACE_SLACK` (2 €) ; si les gains du mois (`game.money`) dépassent ce rythme,
  `addMoney` divise le gain par 2 (`PACE_CUT`), jamais zéro ; puis plafond doux / final comme avant.
- 💰 **Coffres plus fréquents, moins chers** : `CHEST_EUR` = 2 (200 clebsous, avant 5), `CHEST_GAP_DAYS` = 3 (avant 10), chance 8 % + 3 %/jour (max 30 %) ;
  budget coffres `CHEST_MONTH` = 6 €/mois (`game.chestM[mois]`) : au-delà, petits coffres `CHEST_SMALL` = 0,50 € (`chestValue()`), jamais plus de coffre « vide ».
  Toujours hors plafond (`game.bonus`) ; `applyVoid` retire aussi de `game.chestM`.
- 🛣️ **Trajets du quotidien** : `FRESH_DAYS` = 7 (avant 15 : une rue redevient « neuve » au bout d'une semaine) ; objets tous les 260–350 m (avant 350–450).
- ⚡ **Balade express 10 min** (`EXPRESS()`, `p.express`, `isExpress()`) : « On part comment ? » › ⚡ ; pas de jeu (`gameFix`, `huntCheck`, `flairTick` ignorés, pas d'objets),
  pas de clebsous (moins de 20 min), **pas d'amende « balade courte »** (et les express ne comptent pas parmi les courtes), notée dans le carnet (`express:1`) et envoyée
  au serveur ; `body.express` cache missions, trésor, flair, radar. Ne remplace pas la sortie de 20 min du jour.
- 💶 **Paie le dimanche** (`weekPayRoll`) : dès le dimanche `PAY_HOUR` (18 h), la semaine en cours est payée (`wkBase.done`) ; ce qui est gagné ensuite compte pour la semaine
  suivante ; app pas ouverte le dimanche soir = paie à la 1re ouverture suivante. Notification du dimanche soir : « C'est jour de paie : ouvre l'app ! ».
- Tests : `tests/e2e_v48.py` ; `e2e.py` (coffre à 2 €).

## Version 3.5 « Croquette » (APP_NUM 49, décidé le 17/11 en Wouaf 6 : signaler un bug)
- 🐞 **Signaler un bug** (☰ › « Signaler un bug », `sheetBug`, icône coccinelle dessinée `bugIcon`) : une ligne de texte (500 caractères) + **capture d'écran facultative** (`#bugFile`,
  réduite à ~800 px par `shrink`, JPEG < 390 Ko) → `POST /bug` (prénom, texte, version ; **ni position ni notification**). Worker : KV `bugs` (100 derniers, 10 par jour et par promeneur),
  image à part `bugimg:<id>` (JPEG seulement, **gardée 60 jours**, lue seulement par le superviseur).
- 🔑 **Superviseur › 🐞 Bugs signalés** (`sheetBugs`) : liste récente d'abord, « Réglé ✓ » / « Rouvrir » / « Supprimer » (efface aussi l'image), « 📎 Voir la capture » (`POST /bugs`, `/bug-done`, `/bug-img`, jeton ou code).
- Tests : `tests/e2e_v49.py` (navigateur, avec image), `tests/worker.test.mjs` (bugs, captures).
- Prochaines étapes décidées : signalements de la communauté (route barrée, chien agressif…), puis design plus doux et joyeux.

## Version 3.6 « Croquette » (APP_NUM 50, décidé le 18/11 : bug de localisation, balade à 0 m)
- 📍 **GPS surveillé** (`startGps`, `gpsErr`, `gpsCheck`, `gpsProblem`, `gpsHelp`) : retour d'un promeneur (17/11) : sur iPhone, la web app de l'écran d'accueil redemande la
  localisation à chaque ouverture ; sans réponse ou « Refuser », aucun point n'arrivait et la balade finissait à 0 m (gain limité par la distance) sans rien dire.
  Maintenant : position refusée (`code 1`) → **bandeau rouge** tout de suite (`showBanner("gps")`, classe `.wbanner.gps`) avec « 🔄 Réessayer » (relance `watchPosition`)
  et « ❓ Comment faire » (Autoriser, fermer / rouvrir l'app, Réglages › Service de localisation › Sites web Safari « Lorsque l'app est active ») ; pas de 1re position
  après 40 s (`GPS_WAIT`) ou plus rien depuis 90 s (`GPS_LOST`) → même bandeau (contrôle toutes les 15 s avec le chrono ; aussi quand l'appel iOS reste bloqué sans erreur).
  Une position revient → bandeau retiré + « 📍 C'est bon, Roxy te voit ! ». Le retour dans l'app (`visibilitychange`) passe aussi par `startGps`.
- ⏹ **« Fini » à 0 m** (`finishWalk`, appui long et clavier) : balade ≥ 5 min et < 50 m (hors express) → fiche « Roxy ne t'a pas vu bouger » : réessayer le GPS et continuer,
  comment faire, ou terminer quand même. Fin automatique et anti-oubli inchangés.
- Tests : `tests/e2e_v50.py` (faux GPS : refusé, muet, revenu ; Fini à 0 m) ; `e2e_accueil.py` / `e2e_v49.py` passent à 3.6.

## Version 3.9 « Croquette » (APP_NUM 51, décidé le 17–18/11 en Wouaf 6 : cadeaux et gains + trophées ; contient aussi la 3.8)
- 🥈 **Cadeau argenté 250** (`SILVER_CS`, `SILVER_CLOUD` = 350 m) : même principe que le trésor doré (un seul pour tous, **un seul gagnant**, nuage flou), mais **posé à la main par Éric**
  (Superviseur › Carte du superviseur › « 🥈 Cadeau argenté ici » ; « 🗑️ Retirer ») et qui **reste jusqu'à ce qu'on le trouve**. Worker : KV `spos` = `{ id, lat, lon, at }`
  (`POST /silver-set`, superviseur), `POST /silver-found` (public : `sv:<id>` = prénom du gagnant ; Éric testeur ne le prend jamais ; id inconnu = `gone`), renvoyé par `GET /pause`
  (`silver` avec `by`, comme `hpos`). App : `silverSrv` (`wouaf-silver`), `silverLive`, `silverCenter` (nuage décalé de 80–200 m, tiré avec l'id), `silverCheck` (dans `gameFix`, à < 40 m),
  `game.silver` = `{ id, found | gone }`, `gw.silver` / `res.silver` / `gx.sv` (hors plafond dans `game.bonus`, retiré par `applyVoid`), tuile 🥈 sur l'accueil (`data-lot="silver"`),
  `sheetSilver`, radar 🥈, flèche au bord = le nuage le plus proche (doré ou argenté), mini-carte et exploration (`openExplore("silver")`). Annuler la balade après l'avoir trouvé :
  `POST /alert` `kind:"silver"` → tableau de bord « Redonner 250 » (`/alert-resolve`). La remise à zéro efface `spos`, `sv:`.
- 🔥 **Coffre chaud = orange-rouge** (l'argent est réservé au cadeau argenté) : `FOG_ZONE.hot`, `hotCloud`, `.lt.fire`, `.trez.fire`, textes « nuage orange ».
- 💰 **Coffres à 100** (`CHEST_EUR` = 1 ; petits coffres 50 inchangés, budget `CHEST_MONTH` 6 €).
- 🦴 **Objets selon la cagnotte** (`objScale`, `objVal`) : si les gains du mois dépassent le rythme (`paceAllowed`), chaque objet vaut moitié moins (au moins 1, arrondi). La part « objets » du bonus
  (`gw.objPts` → `res.keep`) n'est plus coupée une 2e fois par `addMoney(eur, keepEur)`.
- 🌧️ **« Il pleut des billets »** remplace le bonus pluie ×1,5 (`rainMult` supprimé) : sous la pluie (météo du 1er point GPS), un billet 💶 tombe à 45–75 m devant soi tous les ~160–260 m de marche
  (`billsTick`, `BILL_CS` = 4, `BILL_MAX` = 8, vit `BILL_LIFE` = 4 min, ramassé à < 25 m, `gw.bills`, `gw.billGot` → `res.bills`), valeur ajustée à la cagnotte, ajoutée au bonus du jeu
  (donc dans le budget du mois). Pas en balade express. `res.rain` / `rn` partent avec `/walk` (trophée Courageux).
- Plus de « cadeaux du ciel au hasard » : il n'y en avait pas dans le code (rien à retirer) ; les futurs bonus iront sur les lieux (points d'intérêt).
- 🏆 **Trophées de Roxy du mois** (v3.8) : le Worker calcule, avec les chiffres déjà envoyés par balade (`pp cc nc m min rn du s`, 60 dernières balades par promeneur, Éric exclu),
  le gagnant de 9 trophées : 💩 Roi du Caca · 💧 Maître Arroseur · 🗺️ Explorateur · 🏃 Marathonien (km) · ⏱️ Patient (plus longue balade) · 🔥 Fidèle (jours de sortie ≥ 20 min) ·
  🌧️ Courageux (balades sous la pluie) · 🌅 Lève-tôt (départ avant 8 h) · 🤝 Sociable (balades à deux). Ex æquo = tous gagnants ; valeur 0 = pas de trophée. KV `hon:AAAA-MM`
  (`{ mk, t:{ id:{ w:[prénoms], v } }, fam:{ n walkers m min pp cc nc ob } }`), figé une fois le mois fini (`honorsAll`, aussi au cron) ; `GET /honors` (public, chiffres seulement).
  La remise à zéro efface `hon:`.
- 🎉 App : `honorsCard` = carte « Les trophées de Roxy · Novembre » en tête de la fenêtre d'ouverture le 1er du mois (une fois, `wouaf-hon-vu`, confettis), avec le **résumé drôle**
  (`funnyLines` : km comparés à `KM_PLACES`, cacas, pipis, minutes en films, rues neuves). ☰ › 🏆 **Palmarès** (`sheetPalmares`) : tableau d'honneur de l'année (nombre de trophées par promeneur,
  👑 en tête, couronne de l'année une fois l'année finie ; carte de décembre = « Couronne AAAA »), puis mois par mois. Résumé drôle aussi dans le journal de bord.
- Limite connue : les trophées ne s'appuient que sur les 60 dernières balades de chaque promeneur ; les premiers sont ceux de novembre (balades depuis la remise à zéro du 14/11), publiés le 1er décembre.
- Tests : `tests/v39.test.mjs` (Worker : cadeau argenté, alerte, trophées), `tests/e2e_v51.py` (navigateur). `e2e_v26.py` (attend « 3.4 ») et `e2e_duels.py` échouaient déjà avant.

## Version 3.9.1 « Croquette » (APP_NUM 52, décidé le 18/11 à 18 h 22 : rappel du récap oublié)
- 📩 **Récap pas envoyé au groupe « Roxy »** : la liste des récaps déjà partagés reste **sur le téléphone** (`wouaf-wa-sent`, clé `recapKey` = `s-e`, 80 max) ;
  `shareRecap` appelle `markSent` dès que le menu Partager aboutit (pas sur « Annuler »). 1re fois (`waSentList`) : toutes les balades déjà au carnet comptent comme envoyées.
- En fermant le récap sans l'avoir envoyé (`pendingRecap`, posé par `showRecapSheet`, testé dans `closeSheet`) → fiche « 📩 Tu as oublié le récap ! » (`recapNudge`) :
  « Envoyer maintenant » / « Plus tard » ; si une autre fenêtre est ouverte (record, coffre…), elle attend qu'elle se ferme (toutes les 1,5 s, 1 min max).
- À l'ouverture et au retour dans l'app : carte « Récap pas envoyé » dans le « Quoi de neuf » (`unsentCard`, `unsentRecaps` : mes balades ≥ 2 min des 3 derniers jours, pas annulées,
  3 max) avec un bouton « 📩 Envoyer » par balade et « Pas besoin ». Pas pour Éric (testeur). Toujours possible à la main : ☰ › Carnet / journal › la balade › « Renvoyer ».
- Tests : `tests/e2e_v52.py` ; `e2e.py` marque ses récaps comme envoyés (`markSent`) ; `e2e_v49.py` attend « 3.9.1 ».

## Version 4.0 « Croquette » (APP_NUM 53, décidé le 20/11 entre 11 h 12 et 13 h 45 en Wouaf 6 : lot 1 = Avent + pop-up du jour + amende)
- 🎄 **Page « Événements spéciaux »** (☰ › 🎄, `sheetEvents`) : hors décembre, annonce du calendrier (« arrive le 1er décembre ») ; plus tard Pâques et l'été iront ici.
- 🎄 **Calendrier de l'Avent** (1er–24 décembre, `aventPlan(y)`) : 1 case par jour, **ouverte seulement si l'app a été ouverte ce jour-là**
  (`aventMark` à chaque `startupDigest` / pop-up du jour → `game.avent.seen[d]` ; case ratée = perdue, décidé par Éric). Toucher la case (`aventOpen`) = gain.
  Montants (2026, max **1 500 par promeneur**, décidé par Éric) : cases simples 30, dimanches 110, le 24 = 330 ; 8 cases « défi » (samedis : 1 h ; 5 jours de semaine :
  45 min) **doublées (+30)** si une balade assez longue est faite CE jour-là (`aventDefiCheck`, à l'ouverture et 2,5 s après chaque récap). Gains hors plafond
  (`game.bonus`, + `game.total`) ; Éric (testeur) voit tout sans gagner. Tout le monde a un calendrier (personne âgée comprise). `game.avent = { y, seen, got, bon }`.
  Limite : une balade annulée après coup ne retire pas un défi de l'Avent déjà payé.
- 🎨 **Scène d'hiver générative** (`aventScene`, SVG) : graine = prénom (même scène sur tous les téléphones d'un promeneur, différente d'un promeneur à l'autre) ;
  chaque case ouverte ajoute un morceau (`AV_TYPES` : lune, collines, maisons, sapins, bonhomme de neige, guirlandes…, grand sapin le 23, étoile le 24) à une place
  fixée d'avance ; qualité = plus longue balade du jour (`bestMinOn` : 20 / 45 / 60 min → fenêtres allumées, fumée, couronnes, boules, lumières). Le morceau du jour apparaît
  avec une animation (`.avnew`). Mot de Roxy du jour (`AV_WORDS`) quand on ouvre une case.
- 🗒️ **Pop-up du jour** (`dailyPop`, `dailyPopMaybe` après le « Quoi de neuf », une fois par journée de l'app : clé `wouaf-pop`) : 3 cartes, une à la fois (‹ / Suivant) :
  1) Roxy et les devoirs (sortie du jour faite ou pas, « 20 min avec l'app, sinon amende de X », bouton 📖 journal de bord) ; 2) à gagner aujourd'hui (45 min / 1 h, défi,
  trésor, cadeau argenté, coffre chaud, bouton de la case de l'Avent) ; 3) « Le savais-tu ? » (`POP_TIPS`, une astuce par jour) + une phrase sur le bien-être (`POP_WHY`).
  En se fermant, la fenêtre **se range dans le médaillon de Roxy** (`popToRoxy`, `.popghost`), puis Roxy dit « Touche-moi si tu as besoin d'infos » (3,5 s).
  **Toucher Roxy en haut = rouvre le pop-up du jour** (avant : journal de bord, qui est maintenant dans la carte 1). Pastille rouge sur Roxy (`.heroDog.ping`) tant que la case de l'Avent du jour n'est pas ouverte.
- 💸 **Amende « jour sans balade de 20 min avec l'app » = 150 clebsous à partir du 1er décembre 2026** (`dayFine(iso)`, `FINE_FROM`, `MALUS_DAY_NEW` ; 30 avant, `MALUS_DAY_OLD`),
  y compris l'amende d'une balade annulée ; annoncée dans le pop-up du jour, le tuto et la tirelire.
- Tests : `tests/e2e_v53.py` (horloge simulée : 25/11, 1er et 3 décembre). `tests/e2e_common.py` marque le pop-up du jour comme déjà vu (`NO_POP`) sauf `new_phone(..., pop=True)`.
- Nouveau look : en stand-by (pas définitif) ; rien n'en est repris dans cette version.

## Version 4.1 « Croquette » (APP_NUM 54, décidé le 20/11 à 14 h 31–14 h 32 : « qu'on puisse voir qu'il y aura bientôt un calendrier de l'Avent… dès aujourd'hui »)
- 🎄 **Compte à rebours** à côté du titre (`renderEvDeco`, `#evDeco .evchip`) : en novembre « 🎄 J-11 » (`aventSoon` = jours avant le 1er décembre), toucher = `sheetEvents` (annonce) ;
  en décembre, un sapin 🎄 touchable (pastille rouge si la case du jour n'est pas ouverte). Mis à jour par `renderHome` et après l'ouverture d'une case.
- 🗒️ Pop-up du jour, carte « À gagner » : en novembre, 1re ligne « 🎄 Calendrier de l'Avent dans N jours… ouvre l'app chaque jour pour n'en rater aucune ! ».
- Tests : `tests/e2e_v53.py` (J-6 le 25/11, sapin avec pastille le 1/12).

## Version 4.2 « Croquette » (APP_NUM 55, décidé le 20/11 à 14 h 38)
- 🎅 **Bonnet de Noël sur Roxy** (`xmasHat` : du 20 novembre au 31 décembre ; `SANTA_SVG` dessiné, classe `.a-hat.santa`, posé de côté pour ne pas cacher la couronne fantôme) ;
  pas de bonnet si Roxy porte déjà la couronne, un chapeau ou le chapeau d'anniversaire.
- 🚶🐕 **Marqueur « moi » sur les cartes (balade, exploration) = promeneur qui tient un chien en laisse** (`WALKER_SVG`, `youIcon`, `.youmk`), plus la photo de Roxy
  (Éric : trop de Roxy partout). La mini-carte de l'accueil garde Roxy à la maison.
- 🎄 Compte à rebours plus visible (« on voit pas bien ») : pastille rouge à bord doré, texte blanc 17 px, qui pulse (`.evchip`, `evpulse`).

## Version 4.3 « Croquette » (APP_NUM 56, décidé le 20/11 à 14 h 51 : retours d'Éric sur la 4.2)
- 🎅 Bonnet de Noël **retiré** (« très moche ») : plus de `xmasHat` / `SANTA_SVG`.
- 🐾 **Marqueur « moi » = une patte de chien** (« le promeneur + chien, très dégueulasse… une patte de chien, on sait où on est ») : `PAW_SVG` (patte vert foncé) dans un rond blanc
  avec un halo vert doux qui respire (`youIcon`, `.youmk .halo/.dot`, `youhalo`), en balade et en exploration. **Mini-carte de l'accueil : la même patte** à la place de la photo
  de Roxy (`#miniDog.paw`). `WALKER_SVG` supprimé.
- 🎄 Compte à rebours encore un peu plus gros (19 px).

## Compte superviseur sur plusieurs téléphones (décidé le 20/11 à 15 h 50, codé à 16 h 20 ; pas de nouveau numéro : rien ne change pour les promeneurs)
- 📱 KV `admin` garde maintenant **un jeton par téléphone** (`tokens: [{ t, at }]`, `token` = le 1er pour l'ancien code ; ancien format à un seul `token` toujours lu par `supTokens`).
  `supOk` et `/claim` acceptent n'importe lequel. **Se connecter avec `SUPERVISOR_CODE` ajoute un jeton au lieu de remplacer** : les téléphones déjà connectés le restent
  (`SUP_MAX_PHONES` = 6, le plus ancien sort au-delà).
- `POST /sup-phones` (superviseur) : nombre de téléphones connectés ; `only:1` + jeton = **déconnecter tous les autres** (le code seul est refusé : on ne saurait pas qui garder).
- App : Superviseur › 📱 **Téléphones connectés** (`sheetSupPhones`, double toucher pour « Déconnecter tous les autres ») ; textes « connecter aussi ce téléphone » (`#supMine`, `#wCodeGo`).
  Un 2e téléphone se connecte comme avant : prénom Éric + code. Les vrais comptes (identifiant, code, inscriptions) viendront ensuite.
- Tests : `tests/worker.test.mjs` (2 téléphones, ancien format, 6 max, déconnecter les autres), `tests/e2e_claim.py`.

## Version 4.4 « Croquette » (APP_NUM 57, décidé le 20/11 entre 15 h 22 et 16 h 18, codé à 16 h 30 sur demande : comptes)
- 👤 **Comptes** (Worker) : KV `acc:<identifiant>` = `{ login, key, name, h, salt, at, toks, sup?, nocode? }` ; code (4 chiffres ou mot de passe ≥ 6) **haché** (PBKDF2-SHA256, sel,
  5 000 tours : limite CPU des Workers), jamais en clair ; 10 codes ratés par jour et par identifiant (`ACC_FAILS`). `acck:<clé>` = identifiant ; `names` = `{ slug(clé): { k, n } }`
  (public, sans identifiant), renvoyé par `GET /pause` avec `signup` (inscriptions ouvertes ?).
- 🔑 **Clé ≠ prénom affiché** : la clé = le prénom sous lequel le serveur range tout (`d: b: a: use: pays…`, `profile.walker` sur le téléphone, envoyée partout comme avant) ;
  pour un promeneur d'avant = son prénom actuel (rien à migrer), pour un nouveau = son identifiant. **Elle ne change jamais.** Le prénom affiché (`acc.name`) se change quand on veut
  (`/acc-rename`, refusé s'il est déjà le prénom ou la clé de quelqu'un d'autre, « Éric » réservé). Les notifications remplacent la clé par le prénom (`withNames` dans `pushTo`).
- Routes : `/acc-status` · `/acc-signup` (`key` = prénom actuel du téléphone ; inscriptions fermées = seulement si la clé a déjà des balades ou une sauvegarde) · `/acc-login`
  (`needCode` si le code a été remis à zéro → `newCode`) · `/acc-rename` `/acc-code` `/acc-backup` (jeton du compte) · `/acc-sup-create` (jeton superviseur : crée LE compte
  superviseur, clé = `admin.walker` « Éric », KV `supacc`) · `/acc-sup-me` (autre téléphone superviseur : se rattache) · superviseur : `/acc-list`, `/acc-open` (KV `signup` = "closed"),
  `/acc-reset` (pas pour le compte superviseur).
- 🔐 **Bascule** : une fois `supacc` créé, **`SUPERVISOR_CODE` ne marche plus** (`supOk`, `/claim`) ; les jetons superviseur déjà donnés restent valables ; se connecter au compte
  superviseur (`/acc-login`) donne aussi un jeton superviseur (plusieurs téléphones, voir plus haut). Le code du compte superviseur ne se remet pas à zéro depuis l'app.
- App : `acc` (clé `wouaf-acc` : login, key, name, tok, sup), `namesMap` (`wouaf-names`), `nm(w)` / `escN(w)` = prénom affiché d'une clé (partout où un prénom vient du serveur :
  sorties, journal, explorateurs, duels, trophées, tableau de bord…), `myName()` = mon prénom affiché (Salut, récaps, paies, carte du mois).
- 🚪 **Écran d'entrée** (`accGate`, avant le tuto / le « Quoi de neuf », une fois par téléphone, sans croix : `gateOpen`) : « ✨ Je m'inscris » (`accSignup` : identifiant proposé sans
  accent, ⚠️ « Retiens bien ton identifiant », prénom déjà rempli, code 4 chiffres ou mot de passe + confirmation) / « 🔑 J'ai déjà un compte » (`accLogin`, `accNewCode`,
  `accLoggedIn` : téléphone vide → propose sa sauvegarde `/acc-backup`). Sans réseau : « Continuer sans compte pour l'instant » (redemandé à la prochaine ouverture) pour un
  promeneur d'avant. Inscriptions fermées : « Je m'inscris » grisé (sauf promeneur d'avant). Téléphone superviseur : `accSupCreate` (« Plus tard » = redemandé le lendemain),
  ou rattachement automatique si le compte existe déjà.
- ☰ › 👤 **Mon compte** (`sheetAccount`, remplace « Prénom ») : identifiant, prénom affiché, 🔒 changer de code. Superviseur › 👥 **Comptes** (`sheetAccounts` : interrupteur
  « Inscriptions ouvertes / fermées », liste, « 🔓 Code oublié ») et 🔐 **Créer le compte superviseur** (tant qu'il n'existe pas sur ce téléphone).
- Pas encore fait : « Fusionner deux prénoms » (le doublon de l'ado qui a changé de prénom avant les comptes reste à regrouper).
- Tests : `tests/accounts.test.mjs`, `tests/e2e_v54.py`. `e2e_common.new_phone(..., acc=True)` pour voir l'écran d'entrée ; sinon `wouaf-acc-skip` le saute.

## Version 4.5 « Croquette » (APP_NUM 58, décidé par Éric le 20/11 entre 15 h 06 et 16 h 13, codé à 17 h 03 sur demande : nouvel accueil B + nouveau départ)
- 🚶 **Nouveau départ** (`startQuestion`) : toucher la mini-carte (ou `#freeWalk`, caché mais toujours cliquable) → **une seule question** « Tu gères ta balade, ou je te propose
  un parcours qui peut te faire gagner plus ? » : `#chFree` « Je gère » (balade libre, démarre tout de suite) · `#chRoute` « Propose-moi » · lien discret `#chExpress`
  « ⚡ Juste un petit tour de 10 min ». L'ancienne fiche « On part comment ? » (5 choix) est supprimée.
- 🗺️ **Propose-moi** (`proposeRoutes`, `body.propose` + `hasmap`) : carte plein écran, carte du bas `#propCard` (titre, durée, km, % de nouveau, « jusqu'à N 🪙 ») avec
  ▶️ **J'y vais** (`#propGo`) · **Suivant ›** (`propShow`, tourne en boucle, « 1/5 ») · **🎲 Choisis pour moi** (`#propDice` : tire un parcours, « Roxy a choisi », démarre 1,3 s après) ;
  **✕** en haut à gauche (`propClose`) = retour à l'accueil (on peut revenir en arrière). Messages (localisation, erreur) dans la carte du bas (`propMsg`, via `setStatus`) ;
  sans parcours : « 🚶 Je gère, je pars en libre » (`#propFree`). **Durée proposée** = `propDur()` : moyenne des balades ≥ 20 min des 14 derniers jours × 1,15, arrondie à la
  durée suivante (30/45/60/90 ; 30 sans historique) → un peu plus que d'habitude, de façon croissante. Le sélecteur de durée de l'accueil n'est plus affiché.
- 🏠 **Accueil B** : plus de bouton « C'est parti » (`#freeWalk`, `#durSeg`, `.dbar`, `#goStat`, `#goObj` cachés) ; **« jusqu'à +N aujourd'hui »** sous la cagnotte (`#purseUp`
  → `sheetBonus`) ; mini-carte : **en fluo les rues pas faites depuis 7 jours, en vert discret tes rues habituelles** (chemins `wouaf-traces` coloriés segment par segment avec
  `isNewCell`), légende `#miniLeg`, petite aide « 👆 Touche la carte pour partir » (`#miniTap`, cachée pour les habitués), **☁️** `#miniExplo` = carte d'exploration ;
  **« Ta semaine »** (`#weekBar`, minutes de la semaine sur 3 h 30, comme la Forme de Roxy → `sheetRoxy`).
- **3 tuiles de même taille** (`.btiles .bt`) : or `data-lot="hunt"` (trésor 500, « ✓ Trouvé » sinon) · argent `data-lot="bills"` « Billets » (cadeau argenté 250 + coffre ;
  `sheetBills` → `sheetSilver` / `sheetChest`) · **classement en direct** `data-lot="rank"` (`rankTileHTML` : places des explorateurs, « Toi » en vert, couronne au 1er).
  L'arène reste au-dessus pendant un duel / défi. Tuiles record et « Défier » retirées de l'accueil.
- 🏆 **Fiche du classement** (`sheetRanks(tab)`) : podium + « ⚔️ Défier » + onglets **Semaine** (explorateurs) · **Mois** · **Année** · **Saison** · **🎄** (décembre) ·
  **😂 Rigolo** (chiffres marrants : 💩 💧 🗺️ 📏 ⏱️ 🌅 🌧️ + `funnyLines`). Mois / année / saison / 🎄 = trophées de Roxy comptés sur la période (`countTrophies`).
  Worker : `GET /honors` renvoie aussi **`cur`** = trophées du mois en cours calculés en direct (jamais figés).
- 👑 **La couronne se vole** (`wearCrown`) : le 1er **en direct** de la semaine la porte ; sans classement cette semaine, le champion de la semaine passée. `crownWatch`
  (à chaque `/pause`) : si je l'avais et que quelqu'un passe devant → « 😱 X m'a piqué la couronne ! ». **Plus de couronne fantôme.**
- 🌗 **Mode clair / sombre = réglage du téléphone** : `body.nuit` seulement si `prefers-color-scheme: dark` (suivi en direct) ; mode clair = ancien thème clair + accueil B clair.
- Tests : `tests/e2e_v58.py` ; `e2e_accueil.py`, `e2e_explo.py` (couronne volée), `e2e_v48.py`, `e2e_v49.py`, `e2e_v50.py`, `e2e_v51.py`, `e2e_v53.py` adaptés.
- 🕹️🎄 **Surprises** (décidé par Éric le 20/11 entre 16 h 49 et 17 h 27 ; pas annoncées dans les nouveautés, c'est le but) : overlay plein écran `#surp` (`surpPlay(scenes, kind)` :
  scènes `{ id, bg, ms, cls, html }`, un toucher = fini), thème `surpTheme()` = **Noël en décembre** (rouge / vert / or, neige `spSnow`, cadeaux `spGifts`), **arcade** sinon
  (lignes de vitesse, balayage, contour doré, billets `spBills`) ; les autres événements (Halloween, Pâques) auront leur thème plus tard. Polices du téléphone (aucune police téléchargée).
  - **Ouverture** (`surpOpenMaybe`, fin de `startupDigest` quand il n'y a rien à montrer et que le pop-up du jour est déjà vu) : ~1 fois sur 8, une fois par jour, ~2 s :
    « PRÊTE ? → WOUAF !! » / « HO HO HO… → JOYEUX WOUAF ! ».
  - **Retour de balade** (`surpBackMaybe`, juste après `showRecapSheet`, par-dessus le récap) : balade ≥ 20 min, pas express ; chance 20 % / 34 % dès 45 min / 50 % dès 1 h ;
    K.O. (« HO HO HO ! ») → résultats (km, durée, rues neuves, pipis = « sapins arrosés ») → COMBO ×série (« GUIRLANDE ») si série ≥ 2 → +clebsous de la balade
    (« sous le sapin ») → « Demain… COMBO ×n+1 ? » (« LA CASE n+1 du calendrier ! »). ~15–20 s.
  - **Pop-up du jour** (`popJudge`, appelé par `closeSheet`) : les 3 cartes vues en ≥ 9 s = **bien lu** → « BIEN LU ! » / « LUTIN MODÈLE ! » et **+10 clebsous** (`READ_CS`, `addMoney`,
    une fois par jour, pas pour Éric) ; fermé en < 4 s = **zappé** → juste « Ah non… t'es sûr ? C'est pour Roxy. » (une fois par jour, rien d'autre). Clé `wouaf-surp`.
  - Tests : `tests/e2e_v58_surprise.py` (horloge simulée : 25/11 arcade, 3/12 Noël ; `window.__surpForce` force le hasard).

## Version 4.5.1 « Croquette » (APP_NUM 58, libellé « 4.5.1 », retours d'Éric le 20/11 à 17 h 43, maquette « descendu » A choisie à 17 h 47)
- 🏠 **Accueil descendu** (maquette A) : la mini-carte n'est plus limitée à 420 px (`fitHome`, max 900) → elle remplit l'écran, plus de vide en bas sur les grands iPhone ;
  plus d'air en haut (`body.nuit header` + 18 px, `.hero` 18 px, `#goCard` 16 px) ; `#homeFoot` au-dessus de la barre de l'iPhone (`safe-area-inset-bottom`).
- 🐛 **✕ de « Propose-moi »** : `propClose` vide la liste des parcours (`#props`, `#toolbar`, `#meteo`) ; `locate()` porte un numéro (`locGen`) et ignore une position
  qui arrive après le ✕ (avant : la carte et la recherche revenaient sous l'accueil).
- Tests : `tests/e2e_v58.py` (✕ avant la position, carte qui remplit à 393 × 852) ; `e2e_v49.py` attend « 4.5.1 ».

## Version 4.5.2 « Croquette » (APP_NUM 58, libellé « 4.5.2 », Éric le 20/11 à 18 h 03–18 h 06 : « il ne faut pas pouvoir scroller », barre blanche après ✕)
- 🔒 **Accueil fixe** (`homeFix`, classe `html.homefix` : `overflow:hidden`, `overscroll-behavior:none`) : sur l'accueil seulement (pas en balade, page, récap, carte,
  exploration, « Propose-moi », fiche ouverte) et seulement s'il tient dans l'écran ; `touchmove` bloqué hors carte / fiche / surprise (pas de rebond iPhone).
  Recalculé par `fitHome` et à chaque changement de classe du body (MutationObserver). Avant : on pouvait faire glisser l'accueil → titre dans le flou du haut,
  bande noire (ou blanche après « Propose-moi ») en bas.
- `fitHome` mesure le bas de `main.wrap` (et plus seulement `#homeFoot`) : la carte remplit exactement l'écran, sans les 8–12 px qui faisaient défiler.
- Titre un peu plus haut : `body.nuit header` = zone sûre + 12 px (avant + 18).
- Tests : `tests/e2e_v58.py` (accueil fixe, molette, fiche ouverte puis refermée).

## Version 4.5.3 « Croquette » (APP_NUM 58, libellé « 4.5.3 », Éric le 20/11 à 18 h 25 : « on récupère le flou en haut », « toujours beaucoup de noir en bas »)
- Titre redescendu : `body.nuit header` = zone sûre + 18 px (comme en 4.5.1).
- 📏 **Hauteur d'écran fiable** (`viewH()` = plus grande valeur entre `innerHeight`, `clientHeight` et `visualViewport.height`) dans `fitHome` et `homeFix` : sur iPhone
  (app de l'écran d'accueil), `innerHeight` peut être trop petit à l'ouverture → carte trop courte et noir en bas. `fitHome` est relancé à 0,4 / 1,2 / 2,5 / 5 s après
  l'ouverture, au retour dans l'app, sur `visualViewport` resize, `pageshow` et rotation.
- Moins de noir sous les tuiles : `#homeFoot` = 6 px en haut, `max(6px, zone sûre du bas − 12 px)` en bas (la ligne de version peut frôler la barre de l'iPhone).

## Version 4.5.4 « Croquette » (APP_NUM 58, libellé « 4.5.4 », demandé par Éric le 20/11 à 18 h 38)
- 🕹️ **Superviseur › Voir les surprises** (`sheetSurprises`, entrée `#muSupS` de `sheetSupMenu`) : 8 boutons (arcade / Noël × ouverture, retour de balade, pop-up bien lu,
  pop-up zappé), joués à la demande avec des chiffres d'exemple (`SURP_DEMO`) ; à la fin (ou au toucher), retour à la fiche (`surpEnd`). Rien n'est compté : ni clebsous,
  ni « déjà vu aujourd'hui ». Rappel des fréquences réelles en bas de la fiche.
- Tests : `tests/e2e_v58_surprise.py` (fiche, Noël joué, retour à la fiche, pas de clebsous).

## Version 4.5.5 « Croquette » (APP_NUM 58, libellé « 4.5.5 », lot 1 décidé par Éric le 20/11 entre 19 h 10 et 20 h 38, « go » à 21 h 30)
- 🏆 **Classement qui s'ouvre tout de suite** (« on ne peut plus cliquer sur le classement ») : `sheetRanks` n'attend plus `/honors` ; la fiche s'ouvre avec les trophées
  déjà gardés (`wouaf-honors`), la réponse du serveur arrive ensuite (8 s max, `loadRankHon`) et rafraîchit l'onglet ouvert (sauf Semaine, qui n'en a pas besoin).
  Cause non prouvée sur iPhone (dans le navigateur de test, la tuile répondait) : c'est l'hypothèse la plus probable (attente sans limite = rien ne se passe).
- Tuile du classement : « ⚔️ DÉFIER » (violet) à la place de « EN DIRECT » et de son point rouge.
- Fiche du classement : onglets **Semaine · Mois · Année · 😂 Rigolo** (plus de Saison ni de 🎄 : pas de concurrence à Noël, Éric).
- ☰ **Menu allégé** : plus de grosses tuiles ; Progrès passe en tête de la liste ; retirés : Tirelire (cagnotte de l'accueil › « Voir tout »), Duels (classement › ⚔️ Défier),
  Exploration (☁️ de la mini-carte), Palmarès (onglet Année ; `sheetPalmares` reste ouvert par la carte des trophées du 1er du mois). Textes d'aide mis à jour.
- 📏 **Diagnostic d'écran du superviseur** (`screenDiag`, `#scrDiag`) : pendant 20 s à l'ouverture et au retour dans l'app, seulement sur un téléphone superviseur :
  hauteur de l'écran, `innerHeight`, `clientHeight`, zone visible, zones sûres, position du titre, hauteur de la carte, bas de l'accueil, défilement, et les moments où ça change
  (« ⚡ a changé à… »). Ne bloque pas les touchers, rien n'est envoyé. Superviseur › 📏 pour couper / rallumer (`wouaf-diag`). Sert à corriger le « saut » au pixel.
- Tests : `tests/e2e_lot1.py` ; `e2e_v58.py`, `e2e_v51.py`, `e2e_accueil.py`, `e2e_v49.py`, `e2e_duels.py` adaptés.

## Version 4.5.6 « Croquette » (APP_NUM 58, libellé « 4.5.6 », capture d'Éric le 20/11 à 22 h 27, « oui » à 22 h 35)
- ✅ Éric (22 h 35) : le classement s'ouvre de nouveau ; plus de saut d'écran.
- 📏 Ce que montrait le diagnostic : écran 852, page 793 (l'iPhone retire la barre d'état, 59, à l'app de l'écran d'accueil), zones sûres ↑59 ↓34 ; la page s'arrêtait
  déjà au-dessus de la barre du bas, mais on gardait en plus la marge « zone sûre du bas » (`main.wrap` + `#homeFoot`) → ~80 points de vide sous les tuiles.
- `shortVp()` (appelé par `fitHome`) : app de l'écran d'accueil en portrait dont la page est plus courte que l'écran (≥ 20 points) → `html.shortvp` : marges du bas à 4 px.
  Les 59 points que l'iPhone garde pour lui restent vides (impossible à remplir sans risque). Le diagnostic affiche « page courte ✓ ».
- `miniTapPlace()` (après `drawMiniMap` et `fitHome`) : « 👆 Touche la carte pour partir » monte d'un cran (`.mtap.up`) quand elle touche « ☁️🏴‍☠️ x km » ou « x % ».
- Tests : `tests/e2e_lot1.py` (navigator.standalone et écran 852 simulés).

## Version 4.6 « Croquette » (APP_NUM 59, lot 2 : maquette B2 choisie par Éric le 21/11 à 0 h 54, « go » à 1 h 04)
- Maquettes : https://claude.ai/artifact/Ui8d2A6LU26Hu9rsfc6WoT (Aujourd'hui, A, B, **B2**, fiche Billets).
- 🐶 **Bulle de Roxy** (`.hero` en carte, `html.homeb2`) : photo (toucher = pop-up du jour, caresse), « Salut X » + petite ligne, cagnotte ; 2e étage `#lvlRow`
  (`renderLvl` : « 🐶 Chiot ━━ Fouineuse dans 480 🪙 › »). Toucher la bulle ailleurs que sur la photo / la cagnotte / la petite ligne = `sheetRoxy`.
  La phrase de Roxy (`#heroSay`) s'affiche en haut de la carte.
- 🗺️ **Carte jusqu'en bas, sans mesurer la page** (comme les menus du bas de Bouffe / Souffle / Penderie) : `placeHome()` met `html.homeb2` sur l'accueil
  (pas en balade, page, récap, carte, exploration, « Propose-moi ») et place `#goCard` en `position:fixed` du bas de la bulle (+12) jusqu'au **bas visible** (`visBottom` :
  `visualViewport.offsetTop + height` ; app de l'écran d'accueil en portrait sans décalage : la hauteur de l'écran, car l'iPhone annonce parfois 793 au lieu de 852) − 8.
  Recalé toutes les 300 ms pendant 15 s après l'ouverture / le retour, et sur resize / scroll / changement de classe. `fitHome` ne calcule plus de hauteur en mode B2.
  On garde la barre d'état « black-translucent » (piste 1 : pas d'icône à remettre).
- **Tuiles qui flottent sur le bas de la carte** : `#weekBar`, `#home` (tuiles / arène) et `#homeFoot` sont déplacés dans `#goFloat` (dégradé, ombres) ; la distance du nuage,
  le % et « Touche la carte » remontent au-dessus (`--floatH`).
- ☁️ **Fiche Billets** : « Voir le nuage argenté » (`#blSvCloud` → `openExplore("silver")`) et, coffre chaud, « Voir le nuage orange » (`#blChCloud`), sans passer par la fiche du cadeau.
- Tests : `tests/e2e_lot1.py` (bulle, niveau, carte sous la bulle, tuiles flottantes, iPhone 852 qui annonce 793, fiche Billets) ; tests passés à `wouaf-vu` = 59.

## Version 4.7 « Croquette » (APP_NUM 60, lot 3 : maquettes A et B validées par Éric le 21/11 entre 2 h 24 et 12 h 44, « go » à 12 h 50 ; relu et corrigé à 13 h 06)
- Maquettes : https://claude.ai/artifact/Ui8d2A6LU26Hu9rsfc6WoT (2e rangée) et https://claude.ai/artifact/NuXdDhdPXrgRTus8PJPLok.
- 💧💩 **Pipi / Caca en gros** : `#needP` / `#needC` (déjà là, cachés) en haut de la barre de balade (bleu / marron, avec le nombre), visibles aussi en `.mini`.
  Toucher Roxy sur la carte marche toujours. Textes d'aide / tuto mis à jour.
- 🧭 **Barre d'onglets** `#tabbar` (Accueil · Roxy · Classement · Album · Moi, `tabGo`) à la place du ☰ (`#menuBtn` caché ; Moi = `openMenu`).
  Cachée en balade, récap, carte, exploration, Propose-moi.
- 🧊 **Verre dépoli** (`--glass`) : bandeau du haut (`header` collant) et barre d'onglets : nuit `#1a2130` en mode sombre, bleu glacier `#d6e2f0` en mode clair ;
  page claire `#eef1f5`. **Barre de balade : verre nuit dans les deux modes** (maquette validée).
- 🐛 **Bas de la carte** (`placeHome`) : calé sur **le haut de la barre d'onglets réellement dessinée** − 8 (plus sur la hauteur de l'écran : l'iPhone ne dessine rien sous 793).
- 🫧 **Bulle fine** (avatar 42, niveau en petit) ; 🐷 **tirelire à part** (`.heroRow` : pastille dorée « TIRELIRE » à côté de la bulle) ; petite ligne « ☁️ 9° · ✓ sortie à 19 h 24 »
  (plus le prénom, seulement l'heure).
- 🐶 **Toucher l'avatar = caresses / saut seulement**. **Bulle = menu de Roxy** (`sheetRoxy`) : 📖 Journal de bord en premier (`#rxJournal`), puis 🗒️ Point du jour (`#rxPop`),
  🐾 Dernières sorties, 💬 Parle-moi, stats et progrès.
- 🚶 **Départ** : « ☁️ Explorer la carte » (`#chExplo`) à côté de Je gère / Propose-moi.
- 🎛️ **Superviseur › Options** (`sheetOptions`) : Worker `POST /opts-set` (superviseur ; clés `[a-zA-Z0-9]`, booléens ou nombres 0–100 000), KV `opts`, renvoyé par `GET /pause` (`opts`)
  → `wouaf-opts` sur le téléphone, lu par `opt(k)` (défauts `OPT_DEF`). Branché : surprises (général `surp`, **éteint par défaut**) + `sOpen` `sBack` `sRead` `sJab` ;
  pénalité du pop-up zappé `jabPen` (**éteinte par défaut**) + `jabAmt` (1) ; amende `fine` + `fineAmt` (150, `dayFine`) ; « Ta semaine » `weekMin` (210) ; « Propose-moi » `plus` (15 %).
  **Pas d'option « balade minimum »** : `MONEY_MIN` reste 20 (la changer modifierait les gains et les amendes rattrapées = rétroactif).
- ➖ **Pop-up zappé** (option allumée) : « −1 » dans « Ah non… vraiment ? » et clebsou vraiment retiré (`game.adj[mois]` et `game.total`), une fois par jour, pas pour Éric.
  📖 **Bien lu = 0 clebsou** (plus de pièce, plus d'`addMoney`).
- ⚧ Textes unisexes : « ON Y VA ? » (ouverture), « Ah non… vraiment ? ».
- Pas encore fait : avatar du niveau (la photo reste), « une seule carte » pour Exploration / Consulter la balade, options des montants (trésor, cadeau, coffre, Avent), couronne / défis / pop-up du jour / 📏 dans Options.
- Tests : `tests/worker.test.mjs` (/opts-set), `e2e_v58_surprise.py` (options posées sur le serveur, −1, bien lu = 0, « ON Y VA ? »), `e2e_balade.py` (Pipi / Caca visibles),
  `e2e_lot1.py` / `e2e_v58.py` (bas = barre d'onglets), `e2e_accueil.py` / `e2e_v53.py` (menu de Roxy), `e2e_v52.py` / `e2e_v53.py` (onglet Moi), tests passés à `wouaf-vu` = 60.

## Version 4.8 « Croquette » (APP_NUM 61 : retours d'Éric sur la 4.7 (21/11 13 h 36 → 14 h 28) + lot 4 Noël ; « Code. Go » d'Éric le 24/11 à 8 h 57, sans maquette)
- 🧭 **Barre d'onglets** : Accueil · ⚔️ **Défier** · 🐶 **Roxy** (au milieu, icône plus grosse) · Album · Moi. L'onglet Classement sort de la barre ;
  Défier = `tabDuel()` (`sheetDuels`, aperçu `duelPreview` pour Éric). **Un seul endroit pour défier** : plus de bouton « ⚔️ Défier » (`#rkDuel`) dans la fiche du classement.
- 🔴 **Tuile du podium** : « EN DIRECT » revient (point rouge qui pulse, `.live.red`), garde le top 3, ouvre `sheetRanks("week")`.
- 🔢 **« v4.8 · CROQUETTE »** : `#homeFoot` est déplacé dans `#tabbar` (`placeHome`), en 10 px tout en bas, dans la zone de sécurité sous les onglets
  (`bottom: max(2px, zone sûre − 15px)`, barre au moins 18 px de marge en bas) ; la ligne « km en famille » n'y est plus. Le secret des 17 touchers marche toujours.
- 💬 **« Salut … »** : n'ouvre plus rien (exclu du clic de la bulle) ; plus petit (`.hi.long`, 15 px) dès 8 lettres de prénom. Dessous, **bulle de tchat** `#chatPill`
  « 💬 Demande-moi ••• » → `sheetChat` (aussi « 💬 Parle-moi » du menu de Roxy). **Version simple, tout sur le téléphone, rien n'est envoyé** : questions toutes faites
  (`CHAT_Q`) — « Quelle rue on n'a pas faite ? » / « Un coin pas fait depuis longtemps ? » / « Où on en est ? » / « Ça va, Roxy ? ». `chatSectors()` range les coins vus
  (`game.seen`, 120 m – 2,2 km de la maison) en 8 directions (`DIRS`) : rue = direction avec le plus de coins connus pas faits depuis `FRESH_DAYS` ; coin oublié = direction
  dont la dernière visite est la plus ancienne (sinon une direction jamais faite) ; « où on en est » = semaine / série / place / niveau ; « ça va » = `sayNext()`.
  Réponses en fil de discussion (« … » 0,5 s), boutons « 🗺️ Voir sur la carte » (`openExplore`) et « ▶️ On y va » (`startQuestion`). Pas de vrai tchat IA (vie privée, coût).
- 🎄 **Noël (décembre, `xmasOn()`)** : **guirlande** discrète sous le bandeau du haut (`.garland` dans `header`, SVG en motif, `html.xmas` posé par `renderHome`) ;
  **bonnet de Noël dessiné** sur Roxy (`SANTA_HAT`, `.a-hat.a-xmas`, dans `roxyHTML` : remplace couvre-chef et 👑 ; **petite couronne sur le pompon** si on porte la couronne ;
  le chapeau d'anniversaire passe avant) ; **neige à la place des confettis** (`confetti()` → `snowfall()`, même calque `canvas.confetti`, 7 s).
- Tests : `tests/e2e_v61.py` (barre, pied, EN DIRECT, Défier, Salut, tchat, décembre) ; `e2e_lot1.py`, `e2e_v58.py`, `e2e_accueil.py`, `e2e_v49.py`, `e2e_v53.py`, `e2e_v58_surprise.py` adaptés
  (`wouaf-vu` = 61). `e2e_balade.py` : « flèche du trésor » échoue déjà avant (Overpass injoignable d'ici).

## Version 4.9 « Croquette » (APP_NUM 62 : 🕵️ Les Enquêtes de Roxy ; maquette https://claude.ai/artifact/NkpeJfQfiSMACMF3WDwDeK validée par Éric le 26/11 à 20 h 06, « Code »)
- 🎧 **Série audio qu'on n'écoute qu'en balade** (principe de Zombies, Run!), lue par la voix du téléphone (`enqSpeak` : `speechSynthesis`, fr-FR, voix Thomas / Amélie…,
  vitesse 0,96, repris de **Fediv** `9wsv9ngdft-cmd/FEDIV`). Épisodes dans `ENQ_EPS` : **1 « L'odeur de cannelle »** (réponse B, M. Fermoir) et **2 « Le témoin du nord »** (validé par Éric le 27/11 à 8 h 42 ; réponse A, Mme Tricot ; suite « Les grelots »), **3 « Les grelots »** (B, résidence des Tilleuls), **4 « Le grand salon »** (B, Lucie), **5 « La boîte à musique »** (B), **6 « La liste du 25 »** (B), **7 « Le sapin »** (B), **8 « Le grand final »** (B, bonnet à pompon vert ; `from: "2026-12-24"` → `enqLocked` : pas de dossier avant le 24 décembre, carnet « BIENTÔT ») ; 3 à 8 validés par Éric le 27/11 (9 h 40 et 9 h 51), en ligne en **4.9.1** (APP_NUM 63), saison de Noël sur `ENQ_TOTAL` = 8 ; textes sur la maquette :
  6 passages (`ch` : générique, 3 indices, suspects, « Qui a fait le coup ? »), un passage tous les `enqDur() / 5` minutes (option `enqDur`, 20 min par défaut).
  Textes en « tu », neutres ; `{dir}` / `{rue}` = la piste vers les rues pas faites depuis 7 jours (`enqDir`, calcul de `chatSectors`, option `enqRues`).
- 🚶 **Départ** : dossier kraft en tête de « On y va ! » (`enqCardHTML`, `#enqGo`) → balade libre (objectif ≥ durée de l'épisode) + `enqStart()` **dans le toucher**
  (l'iPhone n'accepte la voix qu'après un geste). Si on rentre avant la fin : `enq.ch` garde le dernier passage, l'épisode reprend dessus à la balade suivante (« On reprend l'enquête »).
- 📅 **Saison à 12 épisodes du 1er au 24 décembre, un tous les 2 jours** (v4.9.2, APP_NUM 64 ; épisodes 7–10 validés par Éric le 27/11 à 13 h 51 ; « Décale pour arriver au 24 » à 14 h 06 ; « il faudrait que ça commence le 1er décembre » à 15 h 37) : 6 « La liste du 25 » (suite « Le ruban volé »),
  7 « Le ruban volé » (A), 8 « L'invitation refusée » (B), 9 « La chorale secrète » (B), 10 « L'étui de Monsieur Gravier » (B), 11 « Le sapin », 12 « Le grand final » ; texte source :
  doc du projet `claude/enquetes-episodes-3-12.py`. Chaque épisode a `from` (1 : 1/12, 2 : 3/12, 3 : 5/12, 4 : 7/12, 5 : 9/12, 6 : 11/12, 7 : 13/12, 8 : 15/12, 9 : 17/12, 10 : 19/12, 11 : 21/12, 12 : 24/12 ; `enqDay` écrit « 1er »). `enqLocked` : avant la date, pas de dossier, sauf un épisode
  **déjà commencé** (`enq.ep === n && enq.ch >= 0`, jamais bloqué). Départ : carte « 🔒 Épisode N · titre : s'ouvre samedi 28 novembre » (`.enqsoon`, sous « La réponse » s'il y en a une) ;
  carnet « S'ouvre … » / BIENTÔT ; réponse lue et verdict annoncent le jour (`enqDay`). Test : `e2e_v62.py` (horloge décalée au 3/12 12 h, `__dOff` ; vérifie aussi que tout est fermé le 27/11).
- 🎚️ **Mode enquête oui / non** (Éric, 27/11 8 h 19) : interrupteur `#enqSw` en haut de « On y va ! » (`enqSwHTML`), retenu sur le téléphone (`enq.mode`, oui par défaut).
  Oui = l'enquête part avec **« Je gère »** (`#chFree`) **et avec « Propose-moi »** (`enqWant` → `enqAfterProp` après `#propGo` / `#propFree` / 🎲 ; `enqUnlock` = phrase muette
  pendant le toucher pour que l'iPhone accepte la voix plus tard) ; non = pas de dossier (`#enqWrap` caché), balade sans enquête. Toucher le dossier = « Je gère » avec l'enquête.
- 🗺️ **Bandeau kraft** dans la barre de balade (`#wEnq`, sous Pipi / Caca) : épisode, n / 6, ⏸ pause (`enqPauseToggle` : rien n'est lu, l'horloge de l'épisode s'arrête),
  toucher le titre = réécouter (`enqReplay`, sert aussi à relancer la voix après un rechargement), barre de progression, « prochain indice dans N min ». Caché en express.
  Horloge propre (`enq.live.t0`, `setInterval` 5 s + `updateWalk`) ; `walkUIEnd` → `enqEnd` (voix coupée).
- 📰 **Extra ! Extra !** (passage marqué `extra`, option `enqLieux`) : vrai lieu à moins de 500 m de la dernière position (`enqNear`) dans **`enquetes-lieux.json`**
  (218 faits de Fediv : `histoire.json` sans Crime / Attentat / Affaire judiciaire, avant 1991, + `local.json` ; [titre, lat, lon, date, rubrique, description]).
  Fichier entier chargé et filtré **sur le téléphone** : rien sur le quartier dans le dépôt, aucune position envoyée. Pièce rangée au carnet (`enq.pieces`).
- 🔎 **Verdict** (`enqVerdict`) à la fin du dernier passage (attend qu'aucune fiche ni le mode poche ne soit ouvert) : 3 choix, « VERDICT SCELLÉ » ; pas choisi = dossier
  « Qui a fait le coup ? » au prochain départ. **Réponse lue au début de la balade suivante** (`enqReveal`) ; bonne réponse = `enqCs` (50) clebsous **hors plafond** (`aventPay`, pas pour Éric).
  Tant que l'épisode suivant n'est pas écrit, le dossier propose seulement « La réponse ».
- 📒 **Carnet d'enquête** (`sheetEnquetes`, ☰ › 🕵️ `#muEnq`, et depuis le verdict) : 8 épisodes avec tampons (NOUVEAU, EN COURS, SCELLÉ, RÉSOLU, RATÉ), pièces trouvées.
- 🎛️ **Superviseur › Options › 🕵️** : `enq` (allumées), `enqLieux`, `enqRues`, `enqDur`, `enqCs`, et **qui écoute** : `enqNo<prénom>` (`enqSlug`, cocher = écoute ; liste tirée de `namesMap`, sans Éric).
- État sur le téléphone : `wouaf-enq` = `{ ep, ch, ans, rev, ok, pieces, wait, live }` (effacé par la remise à zéro).
- ⚠️ Écran verrouillé : l'iPhone coupe la voix d'une page web → garder l'écran allumé (le mode poche 🌙 le fait ; la balade demande déjà le Wake Lock). Non vérifié sur un vrai iPhone.
- Tests : `tests/e2e_v62.py` (voix simulée, horloge décalée avec `enqShift`) ; tests passés à `wouaf-vu` = 62, libellé 4.9 (`e2e_accueil`, `e2e_v49`, `e2e_v61`).
  `e2e_v51.py` (« addMoney … coupée deux fois ») et `e2e_balade.py` (flèche du trésor, Overpass) échouaient déjà avant la 4.9.

## Version 4.9.4 « Croquette » (APP_NUM 64, libellé 4.9.4, « code tout » d'Éric le 1/12 ~3 h 15 : rangement G2–G4)
- 🗺️ **Onglet « Balades »** (`sheetBalades`) : Ta semaine, Chaleur / Exploration / Mon mois, liste unique des balades (carnet, cliquables), lien « sorties de la famille ».
- 📸 **Onglet Album** = fiche (`sheetAlbum`) : photos, trophées, carnet d'enquête, Avent. 🐶 Fiche Roxy : « 🧭 Propose-moi un chemin » + « 🐕 Copains », plus de série ; Missions du jour dans le pop-up (« Point du jour »).
- ☰ Moi allégé : Tirelire, Aide, Bug, Superviseur + réglages. Plus de 🔥 dans la petite ligne.
- 🎛️ Tout ça derrière l'option **`rangement`** (Superviseur › Options › Accueil, allumée par défaut) : l'éteindre rend l'ancien rangement. `window.__OPT` = surcharge pour les tests.
- ↩️ **Revenir en arrière** : tags `v4.9.2` (`3a6ffeb`) et `v4.9.3` (`9bde0b6`) + branche `ancienne-4.9.3` ; ou `git revert` du commit 4.9.4.
- Tests : `tests/e2e_v65.py` ; les anciens tests tournent avec `rangement` éteint (`new_phone(..., legacy=...)`, `NEWMENUS=1` pour l'inverse).

## Version 4.9.5 « Croquette » (APP_NUM 64, libellé 4.9.5, « code la mini-carte, la carte néon, plein écran » d'Éric le 1/12 : reste de la maquette G1)
- 🌃 **Carte néon** (option `neon`) : fond #070b09, rues habituelles sombres, dernière balade en néon (`neonState` : couleur selon la saison, bleu glace l'hiver / vert / jaune / orange ;
  s'éteint doucement de 24 h à 4 jours sans balade, jusqu'à 30 %, se rallume dès qu'une balade est faite), rues pas faites depuis 7 jours en pointillés dorés. Toucher la carte = `startQuestion` (inchangé).
- ⭕ **Mini-carte ronde « Hier »** (option `hier`, `#hierMap`, `renderHier`, `hierDraw`) : la dernière balade (celle d'hier, sinon la dernière) se redessine en boucle (5 s) ; légende « Hier · N min · X km » ; toucher = `sheetBalades`. Rien envoyé.
- 🧭 **Icônes de bord** (option `edgeIco`, `#edTr` `#edSv`, `edgePlace`) : trésor 🏴‍☠️ (flèche seule), cadeau argenté 🥈 (flèche + distance) sur le bord de la carte, dans la direction depuis la maison ; remplacent « ☁️🏴‍☠️ x km ».
- 🌧️ **Météo animée** (option `wxFx`, `#wxFx`, `wxKindNow`) : pluie, neige (la pluie devient neige du 1er décembre au 31 janvier), brouillard ; 30 images/s, seulement sur l'accueil.
- Tout dans Superviseur › Options › Accueil (4 interrupteurs). Pas encore fait : écrans Défier / Album au style G, suppression de la page Progrès, avatar du niveau.
- ↩️ Retour en arrière : branche `ancienne-4.9.4` (= 4.9.4) ; ou éteindre les 4 options.
- Tests : `tests/e2e_v66.py`.

## Version 4.9.6 « Croquette » (APP_NUM 64, libellé 4.9.6, mis en ligne le 1/12 à ~9 h 50 : accueil G1 sans tuiles du bas)
- Option **`tuiles`** (Superviseur › Options › Accueil, **éteinte par défaut**) : éteinte = `html.notiles` : plus de tuiles trésor / billets / classement ni de « Ta semaine »
  en bas ; trésor et cadeau argenté = icônes au bord (`#edTr` → `sheetTreasure`, `#edSv` → `sheetSilver`) ; place de la semaine dans la bulle, à côté de la tirelire
  (`#rankPill`, `renderRankPill` → `sheetRanks("week")`). Allumée = anciennes tuiles. L'arène (duel en cours) reste.
- Le 1/12, la 4.9.6 avait été codée mais pas envoyée sur GitHub (en ligne : 4.9.5, avec les tuiles) : poussée ensuite.
- Tests : `tests/e2e_v66.py` ; les anciens tests forcent `tuiles: true` (`e2e_common.py`).

## Version 4.9.7 « Croquette » (APP_NUM 64, libellé 4.9.7, décidé par Éric le 1/12 entre 10 h 02 et 10 h 07, « Code » à 10 h 07)
- 🗺️ **Accueil comme la maquette G1** (option **`g1`**, allumée ; Superviseur › Options › Accueil) : `html.g1` (posé par `placeHome`). **La carte prend tout l'écran** : `#goCard`
  de 0 jusqu'au haut de la barre d'onglets, sans marges ni coins ; la maison est centrée dans la partie visible sous la carte du haut (`--mapTop`).
  **Une seule carte en haut** (`#g1Top`, `renderG1`, appelée par `renderWho` / `renderBubble` / `renderEnqPill`) : « Salut X » + météo (`19° · neige`, toucher = dernières sorties) ·
  phrase de Roxy avec sa petite photo (`#g1Say` : même texte / action que `#chatPill`) · pastilles tirelire (`#g1Purse` → `#purse`), place (`#g1Rank` → `sheetRanks("week")`),
  dossier d'enquête (`#g1Enq`). L'ancienne bulle (`.heroRow` : grosse photo, barre de niveau, « Demande-moi », « jusqu'à +N ») est cachée ; le niveau et Parle-moi sont dans
  la fiche de Roxy, avec « 🪙 +N à gagner aujourd'hui » (`#tamaGain` → `sheetBonus`). Légende « Hier » à droite du rond.
- 🏴‍☠️ 🥈 **Trésor et cadeau argenté = petite ligne fixe** en bas de la carte (`#lotLine`, `lotLine()` dans `drawMiniMap`) : « 🏴‍☠️ ↘ trésor par là » · « 🥈 ↙ 710 m » (direction
  depuis la maison), toucher = `sheetTreasure` / `sheetSilver`. En g1 : plus d'icônes au bord (`#edTr`, `#edSv`), plus de `#miniTr`, plus de nuages ni d'emoji 🏴‍☠️ 🥈 💰 dessinés sur la carte.
- 👁️ **Superviseur sans brouillard** (`fogClear()` = téléphone avec jeton superviseur et `wouaf-supfog` ≠ 1) : `FogCanvas._draw` ne peint plus le blanc ni le motif, seulement les
  nuages trésor / cadeau / coffre à 45 %. Bouton `#fogBtn` « 👁️ Brouillard » (carte d'exploration et balade, `body.supfog`) = voir la carte comme les promeneurs (retenu sur le
  téléphone). Rien ne change pour les promeneurs.
- Tests : `tests/e2e_v67.py` (vraie carte pour le brouillard : lancer `tests/build-leaflet.sh`) ; anciens tests avec `g1: false` (`e2e_common.py`, `e2e_v61.py`, `e2e_v66.py`).
  `e2e_realmap.py` échouait déjà avant (1er écran).

## Version 4.9.8 « Croquette » (APP_NUM 64, libellé 4.9.8, retours d'Éric le 1/12 entre 11 h 01 et 11 h 04, capture de sa 4.9.7)
- 🫧 **Bande fine en haut** (`#g1Top`, une ligne, `renderG1`) : petite photo de Roxy + sa phrase (`bubbleLine`, « … Tu me parles ? ») → **toucher = parler à Roxy** (`sheetChat`) ;
  on ne part plus depuis là (on touche la grande carte). Au bout : 🪙 tirelire (`#g1Purse`) et 🏆 place (`#g1Rank`), petites mais ≥ 44 × 40 px, puis le dossier d'enquête. Plus de « Salut X » (prénom coupé) ni de météo à part.
- 🌗 **Carte en mode clair** : le néon a une version claire (`nlight` dans `drawMiniMap` : fond #e9ede7, couleurs de saison foncées `neonState().light`, pointillés #c48a0c) ;
  légende, ☁️, %, « Touche la carte », ligne trésor / cadeau, neige en clair aussi. Avant : carte noire sous un haut clair.
- Légende compacte (pastilles sur une ligne) ; « Touche la carte pour partir » sous la légende (`--mapTop` + 96), plus sur la patte de la maison.
- ⭕ Rond « Hier » : km tirés du trajet s'il n'y a pas d'entrée au carnet ; étiquette « Hier » / « Aujourd'hui » / « Le 28/11 » ; minutes et km à droite sur deux lignes.
- Bande vide sous les onglets (zone que l'iPhone garde sous la page) : `#tabbar::after` la peint de la couleur des onglets.
- 🎛️ **Options** : retirés « maquette G1 », « Anciennes tuiles », « Trésor au bord », « Mini-carte noir et blanc » (plus d'effet ; les réglages restent ceux d'avant) ; texte de la phrase de Roxy mis à jour.
  **💰 Montants** (nouveau, à partir de maintenant) : trésor `huntCs` 500 · cadeau argenté `silverCs` 250 · coffre `chestCs` 100 · défi du jour `defiCs` 10 · record `recordCs` 50 ·
  balade à deux `duoCs` 15 · semaine parfaite `perfectCs` 30. `applyOpts()` remplit `HUNT_FIRST`, `SILVER_CS`, `CHEST_EUR`, `DEFI_PTS`, `RECORD_CS`, `DUO_PTS`, `PERFECT_WEEK` (devenus `let`).
  `/alert` envoie le montant réel (`cs`) et `/alert-resolve` le redonne (avant : 500 / 250 en dur).
- Revenir en arrière : branches `ancienne-4.9.7` et `ancienne-4.9.6` sur GitHub.
- Tests : `tests/e2e_v67.py` (bande, tchat, carte claire, options, montants).

## Version 4.9.9 « Croquette » (APP_NUM 64, libellé 4.9.9, « tu peux coder » d'Éric le 2/12 à 15 h 14 ; maquette https://claude.ai/artifact/UMoUzBavFruDsJcvnMyYvu)
- ⚡ **Lancement toujours instantané** (Éric : « peur de 2–3 s d'écran noir ») : le relief de l'accueil est en CSS (0 Ko) ; **three.js r128** (`THREE_URL`, cdnjs, ~150 Ko compressé)
  n'est **jamais chargé au lancement** : `fx3dLoad()` 15 s après le départ d'une balade (si `fxFin` ou `fxCoffre`), le 31/12 en arrière-plan, ou dans les aperçus du superviseur.
  Pas encore là (pas de réseau) = l'écran d'avant, sans attendre (`fx3dOk()`). « Réduire les animations » de l'iPhone = rien ne joue.
- 🌃 **Relief à l'ouverture** (option `fxRelief`, avec la carte néon et une maison) : `#miniTilt` (canvas + patte de la maison) se penche (`rotateX(34deg) scale(1.12)`, origine = la maison)
  en 0,8 s à la 1re ouverture du jour (`wouaf-relief` = `dayKey`), pendant que la dernière balade se trace (`miniTraceP`) ; ensuite la carte reste penchée sans bouger.
  Attend qu'aucune fiche ne soit ouverte (`fxBusy`). Jamais bloquant : la carte se touche pendant l'animation. `reliefTick` appelé à la fin de `drawMiniMap`.
- 🎬 **Scènes 3D plein écran** (`fxPlay` : `#fx3d`, toucher = passer, s'arrête et libère le WebGL à la fin) :
  - 🏁 **Fin de balade** (`fxFin`, `fxWalk`) : le trajet du jour (`track`, simplifié à 6 m, 1 unité = 100 m autour de la maison) se dessine en néon de saison avec une patte orange,
    la caméra s'envole, carte « Balade finie ! » (km, durée, rues neuves, +clebsous), puis le récap habituel (`showAll` dans `stopWalk` : `showRecapSheet` + `surpBackMaybe`). Pas en express ni < 2 min.
  - 💰 🏴‍☠️ 🥈 **Coffre, trésor, cadeau argenté** (`fxCoffre`, `fxChest(kind, gain, test)`, `FX_CHEST`) : le coffre tremble, s'ouvre, 12 pièces volent jusqu'à la tirelire (« +N » en haut à droite) ;
    remplace l'écran « COFFRE TROUVÉ ! » / « TRÉSOR » / « CADEAU ARGENTÉ » (gardé si la 3D n'est pas là). Rien ne change aux gains.
  - 🎆 **« Ton année avec Roxy »** (`fxAnnee`, `fxYear`, `fxYearMaybe`) : 1re ouverture entre le 31/12 et le 6/1, une fois par an (`wouaf-annee`), quand rien n'est ouvert ; MES balades de l'année
    (`myTraces`, `fxYearWalks`, 220 tracés max), **à partir du 1er mois avec une balade** (2026 : novembre–décembre), couleur de la saison, compteur balades / km, puis « N balades · X km · Mois record ».
- 🎛️ Superviseur › Options › **🎬 Animations** (4 interrupteurs, allumés) ; Superviseur › Voir les surprises › **🎬** : 6 aperçus (`fxDemo` : vraies balades du téléphone, sinon balades inventées `fxFake`).
- Rien n'est envoyé : tout est calculé sur le téléphone.
- Tests : `tests/e2e_v68.py` (three.js local : lancer `tests/build-three.sh` → `/tmp/three.min.js`) ; les autres tests n'ont pas three.js (cdnjs refusé) → l'écran d'avant.

## Version 4.9.10 « Croquette » (APP_NUM 64, libellé 4.9.10, demandé par Éric le 2/12 à 15 h 55 : « plein de fausses balades… pour voir la carte réelle »)
- 🧪 **Superviseur › Fausses balades** (`sheetDemo`, `#muSupW`) : **seulement sur un téléphone superviseur et seulement sur ce téléphone** (`demoOn()` = `wouaf-demo` + `supToken()`).
  « Créer 90 fausses balades » (`demoBuild`) : les rues autour de la maison (Overpass, 1,7 km, mêmes filtres que le trésor `HUNT_WAYS`) → graphe, balades au hasard le long
  des **vraies rues** (cap qui dérive, 1,2–5,4 km), retour à la maison par le plus court (Dijkstra depuis la maison), dates sur 11 mois (une hier, surtout les dernières semaines),
  quelques 💧💩. Gardées à part (`wouaf-demo`, `demo:1`) : `getTraces()` les ajoute (carte néon, rond « Hier », exploration, chaleur, « Ton année ») ; `rawTraces()` = les vraies
  (`saveTrace` n'écrit que celles-là). Leurs cases vont dans `game.seen` (copie des vraies dans `wouaf-demo-bak`).
- « Tout effacer » (`demoSet(false)`) : remet les vraies cases + celles visitées depuis (jour ≥ `at`). Pas de sauvegarde serveur (`backupNow`) tant qu'elles sont là. Rien n'est envoyé.
- Tests : `tests/e2e_v69.py` (Overpass simulé par un quadrillage de rues).

## Version 4.9.11 « Croquette » (APP_NUM 64, libellé 4.9.11, « vas-y, commence à coder » d'Éric le 2/12 à 17 h 18 : étape 1 du plan complet ; maquette https://claude.ai/artifact/CcupQMXqBVvYsbZvQWkSDk)
- 🗺️ **Vrai plan du quartier sur l'accueil** (option `plan`, avec la carte néon) : OpenStreetMap via Overpass (`planFetch`, une requête : `highway` 1,4 km, `building` 1,1 km, parcs / verdure / eau 1,4 km)
  → `planPack` (mètres autour de la maison : `roads` [classe, marchable, x, y…], `bld` [hauteur m (étages × 3 + 1, défaut 9)…], `green`, `water`, `wline`) → IndexedDB `wouaf-plan` (+ `wouaf-plan-ok`).
  **Jamais au lancement** : `planLoad` lit le téléphone (50 ms après), puis `planFetchMaybe` 6 s après (pas en balade, un essai par heure, refait tous les `PLAN_DAYS` = 30 jours ou si la maison bouge de 400 m).
  Plan présent mais pas encore lu (`planWait`) : fond seul, pas de cases qui clignotent. Utilisé si la maison est à moins de 600 m de son centre (`planUse`).
- `drawMiniMap` : avec le plan, plus de quadrillage, plus de cases, plus de tracé d'hier (il est dans le rond « Hier ») ; `planDraw` → `planRender` (mis en cache, `planKey`) : eau, parcs (couleur de la saison, arbres `trees`),
  rues (classes 0 grandes / 1 rues / 2 chemins ; mouillées sous la pluie), mes chemins « cette semaine » (bleu `week`) et « pas faits depuis 7 jours » (doré, animé), immeubles en volume (hauteur × 2,2, de l'arrière vers l'avant,
  toits blancs quand il neige `wxKindNow() === "snow"`), puis la lumière du moment (`planPhase` : jour / fin de journée dorée / nuit, lever et coucher calculés à la latitude de la maison). Légende : cette semaine / pas faites depuis 7 jours / jamais faites (`.lg.never`).
- 📏 **% des rues** (`planPct`, à la place du % de cases dans `#miniPct`) : rues marchables (pas autoroute, pas `service`, pas privées) à moins de 1,4 km, coupées en morceaux de 25 m ; un morceau compte si mes chemins (gardés sur le téléphone)
  passent à moins de 15 m de son milieu ET de ses deux quarts (une rue juste croisée ne compte pas). Recalculé seulement quand un chemin s'ajoute.
- 🎞️ **Carte qui vit** (option `planFx`, `#miniFx` au-dessus de `#miniCv`, dans `#miniTilt` donc penchée aussi ; `planAnim` ~25 images/s, seulement sur l'accueil, s'arrête en balade / app cachée / « réduire les animations ») :
  pointillés dorés qui avancent et respirent, étincelle sur une rue pas faite toutes les 4–9 s, fenêtres qui s'allument la nuit (`planFx.win`), 6 petits promeneurs inventés sur le réseau des rues (`PLAN.nodes`), au hasard.
- 🔑 Superviseur › 🗺️ **Plan du quartier** (`sheetPlan`) : nombre de rues / immeubles / espaces verts, date, % des rues, « Recharger maintenant ».
- Pas encore (étapes suivantes décidées le 2/12) : une seule carte partout (exploration, chaleur, revoir une balade, balade en cours) ; rue mystère du jour (une par personne, 10 clebsous, option) ; Propose-moi sur le vrai graphe des rues.
- Tests : `tests/e2e_v70.py` (Overpass simulé : quadrillage, immeubles, parc, rivière ; rien au lancement ; lu au 2e lancement ; %, légende, options).

## Version 4.9.12 « Croquette » (APP_NUM 64, libellé 4.9.12, « une seule carte partout, vas-y, code » d'Éric le 2/12 à 17 h 37 : étape 2 du plan complet)
- 🗺️ **Une seule carte** (option `planMaps`, allumée ; avec `plan`) : le même plan que l'accueil remplace le fond OpenStreetMap sur **toutes les cartes Leaflet** : balade, exploration,
  Propose-moi (`map`), carte de chaleur (`heatMap`), guerre des rues (`duelMap`), carte du superviseur (`huntMap`), revoir une balade (`walkMap`). `planMap(m)` (appelée après la création
  de chaque carte, `planMapsAll` au chargement du plan, après un téléchargement et à chaque changement d'options) ajoute un calque de tuiles `L.GridLayer` (`PlanTilesCls`, classe `planlayer`,
  `planTileDraw`) : eau, parcs (saison, arbres), rues (mouillées), immeubles en léger volume (≤ 8 px), lumière du moment, toits blancs sous la neige (`planWx`, sans dépendre de l'accueil) ;
  index par carrés de 200 m (`planBk`, `planQuery`). Couleurs selon le mode du téléphone (`planDark`). Redessiné quand l'heure / la saison / la météo / le mode changent (vérifié à chaque `moveend`).
- Hors du plan (au-delà de 1,4 km) : la carte habituelle, **atténuée** (`.planmap` : gris pâle en clair, inversée et sombre en mode sombre). Le brouillard, les tracés, les repères et les nuages restent par-dessus, inchangés.
- Tests : `tests/e2e_v71.py` (vraie carte Leaflet `tests/build-leaflet.sh`, Overpass simulé : exploration et carte de chaleur dessinées, option éteinte). `e2e_v47.py` échouait déjà avant (clic qui attend 30 s).

## Version 4.9.13 « Croquette » (APP_NUM 64, libellé 4.9.13, « Fais les 2 » d'Éric le 2/12 : étapes 3 et 4 du plan complet)
- 🔮 **Rue mystère du jour** (option `myst`, montant `mystCs` = 10 ; Superviseur › Options › Accueil et Montants) : `mystToday()` tire, avec `mystHash(prénom|jour)`, une rue du plan
  où l'on peut marcher, d'au moins 70 m, à 250 m – 1 km de la maison, **jamais faite** (aucun de mes chemins à moins de 20 m : `planTraceIdx`, index partagé avec `planPct`).
  Chacun la sienne, la même toute la journée (`game.myst = { d, line, s, hit, done }`, `none` s'il n'y en a pas). Accueil : trait doré épais dans `planRender` + halo qui respire
  et paillettes qui la parcourent dans `planAnim` ; légende « 🔮 rue mystère » ; ligne dans le pop-up du jour (carte « À gagner »). Balade : deux traits dorés (`mystglow`, `mystline`)
  dans `drawItems`. `mystCheck` (dans `gameFix`) : 60 % de ses points (un tous les ~20 m, à < 22 m ; 15 points = 300 m suffisent) → toast, `gw.myst` ; `finishGame` : hors plafond
  (`game.bonus`, `game.total`, `gx.my` retiré par `applyVoid`), même sous 20 min, récap « 🔮 Rue mystère du jour trouvée ». Pas pour le testeur, pas en express. Rien n'est envoyé.
- 🧭 **Propose-moi plus malin** (option `planRoutes`) : avec le plan, `generate` appelle d'abord `planLoops(start, D)` (départ à < 900 m du centre et à < 150 m d'un carrefour) :
  28 essais (8 directions × 3 longueurs d'aller), aller qui préfère la direction, les rues jamais faites et la rue mystère, sans revenir sur ses pas ; retour = Dijkstra (`demoHeap`)
  qui préfère les rues jamais faites (×0,75) et évite l'aller (×3). Gardées : 75–130 % de la durée, 5 au plus, sans doublons (`overlaps`), triées par part de rues jamais faites
  (+ rue mystère). Titres « 🔮 Par la rue mystère », « Rues jamais faites, vers … », « Boucle vers … » ; carte du bas : « ✨ N % de rues jamais faites ». **Aucun service d'itinéraire**
  appelé (calcul sur le téléphone, instantané). Moins de 2 boucles ou sans plan : les parcours d'avant (OSRM / Valhalla / BRouter).
- Tests : `tests/e2e_v72.py` (vraie carte Leaflet, Overpass simulé). `e2e_v61` échoue toujours sur « novembre » (date du jour).

## Version 4.9.14 « Croquette » (APP_NUM 64, libellé 4.9.14, « Code » d'Éric le 2/12 à 21 h 22 ; maquettes https://claude.ai/artifact/XHWHXcTuLYxXqtc7Hk7L94 et https://claude.ai/artifact/6dEv1ybhY9ZyRZyseuNKuC)
- 🗺️ **Carte libre sur l'accueil** (option `carteLibre`, allumée ; `html.cl` posé par `placeHome`) : plus de gros titre en haut (`header` caché), **un seul bandeau** = `#g1Top`
  (Roxy, phrase, tirelire, place, enquête) tout en haut ; « **Wouaf Balades** · v… » en bas sous les onglets (`renderFoot`) ; 🎄 de l'événement déplacé dans le coin haut gauche
  de la carte (`#evDeco` → `#evCorner`, « 🎄 Avent ») ; **légende repliée** « ⓘ Légende » coin haut droit (`#legBtn`, `#goCard.legopen`, se referme après 7 s) ; ☁️ et « Touche la carte » cachés ; % plus petit.
  **Gestes** (`mvInit`, `mv = { dx, dy, z }`, `miniView`) : glisser / pincer (transformation CSS de `#miniTilt` pendant le geste, puis `drawMiniMap` redessine avec la nouvelle vue :
  `mpp = 1700 / W / z`, centre décalé de `dx`, `dy` mètres), molette, zoom 0,6–5, **toucher deux fois = retour à la maison** (`mvHome`), retour seul après 30 s sans toucher ;
  la carte penchée (relief) se pose à plat au premier toucher (`.minimap.free`) ; **toucher une rue** (`mvInfo`) : « ✓ Faite il y a N jours » / « ✨ Pas faite depuis N jours » /
  « 🆕 Jamais faite » / rue mystère (rue du plan la plus proche, mes chemins `planTraceIdx`, `game.seen`). **On part en touchant la patte de la maison** (`#miniDog` plus grosse,
  « Partir », respire ; `role=button`, Entrée) ; toucher ailleurs ne lance plus rien. Option éteinte = ancienne carte (toucher = partir). Tests : `window.__NOCL` (dans `e2e_common`, sauf `cl=True`).
- 🐛 **La carte qui vit ne s'arrêtait plus de bouger** : `planAnim` s'arrêtait dès qu'une fiche s'ouvrait ou que l'app passait en arrière-plan, sans repartir ; `placeHome` relance `planAnimStart`.
- 🌈 **Dégradé des rues pas faites** (`freshTier`, `freshDraw`, `FRESH_STY`) : 7–14 j doré pâle fin, 15–30 j or, > 30 j or orangé épais avec halo (les étincelles préfèrent celles-là) ;
  légende « pas faites : 7 j → 30 j + ». Rien ne change aux gains (Éric : « pas de gains en plus »).
- 🎬 **Trois gros moments en 3D** (Options › 🎬 : `fxQuartier`, `fxMyst`, `fxCouronne` ; aperçus dans Superviseur › Voir les surprises › 🎬) :
  - 🏙️ **Le quartier qui se lève** (`fxQuartier`, `fxTown` : immeubles du plan en `InstancedMesh`, rues, mes rues faites en rubans `fxRibbon`) aux paliers 10/25/50/75/100 % des rues
    (`FX_PALIERS`, `palierOf`, `wouaf-palier` : point de départ posé sans animation à la 1re lecture du %) ; sans 3D : message.
  - 🔮 **La rue mystère qui s'embrase** (`fxMyst`) à la fin de la balade où elle a été trouvée, à la place du tracé du jour (`gw.mystLine` → `res.mystLine`, aussi pour le testeur).
  - 👑 **La couronne** (`fxCrown` : photo de Roxy en médaille, couronne dorée) : prise (`crownWatch`, passage 1er en direct), volée (s'envole vers l'autre, sinon le message d'avant),
    lundi (podium de la semaine passée, une fois : `wouaf-crown-lundi`). File `fxCrownQ` (une après l'autre, quand rien n'est ouvert) ; three.js chargé en arrière-plan (`fxCrownMaybe`), jamais au lancement de l'écran.
  - Fin de balade : `fxAfterWalk` enchaîne rue mystère (ou tracé du jour), palier, puis le récap.
- Tests : `tests/e2e_v73.py` (three.js local `/tmp/three.min.js`) ; `e2e_v58` (message de couronne volée après l'essai 3D), `e2e_v68` (11 aperçus), `e2e_v70` (légende) adaptés.

## Version 4.9.15 « Croquette » (APP_NUM 64, libellé 4.9.15, « Corrige » d'Éric le 2/12 à 22 h 01, après sa vidéo de la carte libre)
- 🗺️ **Plus de bords noirs pendant le geste** : en carte libre, `drawMiniMap` dessine `#miniCv` et `#miniFx` plus grands que l'écran (marge `OV` = 30 % du plus grand côté, tout autour ;
  toile décalée de −`OV` ; dessin en `CW` × `CH` avec le centre `dcx`, `dcy` ; `dpr` limité à 1,75) : glisser ou dézoomer montre déjà la suite avant le redessin.
- 🐾 **La patte garde sa taille pendant le zoom** : `--inv` = 1 / échelle du geste posé sur `#miniTilt`, utilisé par la patte (et son animation `clpaw`).
- 🧭 **On reste dans le plan** : centre de la vue à 1,1 km au plus de la maison avec le plan (1,6 km sans) ; dézoom minimum 0,85 (`MV_ZMIN`, avant 0,6).
- Tests : `tests/e2e_v73.py` (toile plus grande, `--inv`, limites).

## Version 4.9.17 « Croquette » (APP_NUM 64, libellé 4.9.17 ; regroupe les corrections « 4.9.16 », jamais mises en ligne seules ; « Corrige » d'Éric le 2/12 à 22 h 27 puis « Code » à 23 h 02 ; l'accord « Vas-y » d'Éric est demandé avant la mise en ligne)
### Corrections de la carte libre (ex-4.9.16)
- 🐛 **Carte libre sans sauts** (`mvInit`, `drawMiniMap`) :
  - **Pas de redessin pendant un geste** : `mvDown` = heure du dernier événement doigt ; `drawMiniMap` ne fait rien tant qu'un doigt est posé (sinon `reliefTick` remettait `transform-origin` au centre de la maison alors que le geste suppose `0 0` : la carte sautait sous les doigts). Garde-fou : ignoré après 3 s sans événement.
  - **Lâcher sans glissement** : `settle()` garde la classe `gest` (transition : none) pendant qu'on retire le décalage en ligne et qu'on redessine, puis la retire 2 images plus tard (avant : `gest` partait d'abord, et le décalage revenait à zéro en glissant 0,35 s PAR-DESSUS la carte déjà redessinée).
  - **1er toucher sur la carte penchée (3D)** : elle se pose à plat en douceur (classe `free`, transition 0,35 s, sans `gest`) ; le geste ne commence qu'après 340 ms (`flat`, `flatT`) puis repart de zéro sous les doigts (les anciens tests de geste posent d'abord `free`). Un toucher court sur la carte penchée la pose à plat sans afficher d'info de rue (`wasFree` mémorisé à l'appui).
- 🎄 **Guirlande** : elle vivait dans `<header>`, caché en carte libre (4.9.14). Un 2e `.garland.g1gar` est dans `#g1Top` (`html.homeb2.cl.xmas`). Attention : il y a maintenant 2 `.garland` (les tests visent `header .garland`).
- 📐 **Un peu plus bas** : bandeau du haut +8 px (`margin-top: safe-area + 14px`) ; coins à `--mapTop + 15px` ; liste de la légende à +51.
### Nouveautés (« Code » du 2/12 à 23 h 02)
- 🎄 **Avent dans le bandeau** (carte libre) : `#evDeco` est déplacé dans `#g1Top`, avant `#g1Enq` (après la tirelire et la coupe), en icône seule (`🎄`, ou `🎄 J-N` en novembre). Plus de coin Avent. La légende ne bouge pas. **`#miniPct` (« N % des rues ») n'est plus rempli en carte libre.**
- 🧰 **Bouton « Trésors »** (`#lotBtn`, dans `#evCorner`, coin haut gauche ; icône coffre dessinée en SVG, pastille 1 ou 2) : visible s'il y a le trésor pirate et / ou le cadeau argenté. **Plus de lignes du bas** (`#lotLine` vide en carte libre ; `--floatH` rétrécit, donc le rond « Hier » descend). Toucher = `lotShow()` : la carte se pose à plat si besoin, glisse (CSS, 0,8 s, jamais plus que la marge dessinée `OV` : pas de bord vide) vers le nuage du trésor (`#lotGlow.gold`, étiquette `#lotLab` « 🏴‍☠️ Trésor · 1,2 km »), 1,9 s, puis vers le cadeau argenté (`.silver`, « 🎁 Cadeau argenté · … », le 🥈 qui ressemblait à une médaille n° 2 n'y est plus), puis revient à la maison et se repenche. Toucher la carte pendant l'animation l'arrête ; toucher une étiquette ouvre la fiche (`sheetTreasure` / `sheetSilver`). « Réduire les animations » : pas de glissement, seulement la lueur. Hors carte libre, les lignes du bas sont comme avant.
- 🌌 **Rues pas faites « à la Tron »** (carte libre / vrai plan) : traits pleins, fixes, dessinés **une seule fois** dans un calque `#miniTron` au-dessus des immeubles (`freshDraw`, `tronLayer`, `FRESH_STY` : halo large, halo moyen, cœur ; sans `shadowBlur`), qui respire par CSS (`tronBreath`, opacité 0,8 → 1). Dégradé : 7–14 j fin et pâle, 15–30 j plus franc, > 30 j épais, blanc, grand halo ; **blanc lumineux** la nuit, **bleu électrique foncé** en mode clair. La pastille de la légende suit. Plus d'orange / de pointillés qui avancent.
- ✨ **Traînées de lumière** (`planAnim`, `streakChain`, `streakDraw`) : 2 à 4 « motos » (traînée dégradée + point lumineux) suivent des morceaux de rue qui se touchent, de préférence les plus anciennes. **Saccades corrigées** : le calque animé `#miniFx` est à dpr 1 (avant 1,75 sur une toile 30 % plus grande), sans `shadowBlur` (halo de la rue mystère et des promeneurs en cercles), une image par rafraîchissement d'écran (avant 25 / s). La rue mystère reste dorée (récompense).
- Tests : `tests/e2e_v74.py` (sauts de la carte : reproduits sur l'ancien code, verts sur le nouveau ; Avent dans le bandeau, plus de %, bouton Trésors et animation, calque Tron, traînées, mode clair). `e2e_v73` : gestes adaptés (carte posée à plat d'abord), Avent dans le bandeau ; ses parties 3D n'ont pas pu tourner (three.js non téléchargeable le 2/12).

## Version 4.9.18 « Croquette » (APP_NUM 64, libellé 4.9.18, « Code et envoi » d'Éric le 3/12 à 9 h 20)
- 🧰 **Bouton « Trésors » = un choix** (`lotMenu`, `#lotMenu` dans `#goCard`) : deux lignes, trésor de la semaine et cadeau argenté (direction, distance, montant) ; celle qui n'existe pas est grisée. Remplace l'animation qui enchaînait les deux (`lotShow` supprimé).
- 🎯 **La carte va au nuage choisi et le centre** (`lotGo`) : la vue de la carte libre (`mv`) est réellement déplacée sur le nuage (avant : un simple glissement limité à la marge dessinée, le trésor restait au bord, sous le rond « Hier »). Voyage en deux temps (glisser + fondu, redessin, fin du glissement) ; « Réduire les animations » : saut direct ; un doigt pendant le voyage : arrivée immédiate (`lotSkip`). On y reste : lueur dans `#miniTilt` (suit les gestes), étiquette `#lotLab` (→ fiche), bouton `#lotBack` « 🏠 Retour maison » ; rond « Hier » caché (`#goCard.lotview`) ; double toucher ou 30 s = maison (`mvHome` → `lotClear`).
- La limite de 1,1 km (`mvCommit`) reste, sauf quand on est déjà plus loin (trésor lointain) : on peut revenir, pas aller plus loin.
- 🧩 **Rues autour d'un trésor lointain** (`lotFarLoad`) : si le nuage dépasse du plan (1,4 km), rues, parcs et eau à 1,1 km autour de LUI (Overpass), seulement quand on le choisit, gardés en mémoire (rien au lancement), dessinés sur l'accueil seulement, sans immeubles ; le % des rues, la rue mystère et Propose-moi ne changent pas.
- Tests : `tests/e2e_v74.py` (choix, centrage, retour, ligne grisée, trésor lointain et ses rues). ⚠️ Parties 3D de `e2e_v73` non relancées (three.js absent).

## Version 4.9.19 « Croquette » (APP_NUM 64, libellé 4.9.19 ; « Faisons tout le reste » d'Éric le 3/12 ; mise en ligne sur son « Vas-y, mets en ligne » le 3/12 ; ancienne version : branche `ancienne-4.9.18`)
- 🐛 **Recalage au lancement** (`recale`, app de l'écran d'accueil seulement) : fiche invisible ouverte puis fermée (2 images) à l'ouverture et au retour dans l'app,
  contre le décalage image / zones tactiles de l'iPhone (cause probable, non reproduite). Jamais en balade, sous un doigt ni par-dessus une fiche.
- 🧭 **Plus de bouton Accueil** : Balades · Défier · Roxy (au centre) · Album · Moi ; retour par Fermer, ✕ ou « ← Accueil ».
- 🔎 **Pages jamais ouvertes** (`DECOUV`) : tableau de bord (par promeneur ayant accepté les statistiques, à partir de 3 jours mesurés) ; « Tu connais… ? »
  (Montre-moi / Pas pour moi) sur la 3e carte du Point du jour (option `decouvre` ; Éric : aperçu). Aucune nouvelle donnée envoyée ; réponses dans `wouaf-decouv`.
- Tests : `tests/e2e_v75.py`. `e2e_v61.py` échoue toujours sur « novembre » (date du jour).

## Version 4.9.20 « Croquette » (APP_NUM 64, libellé 4.9.20 ; « code-moi ça » d'Éric le 3/12 à 16 h 33 ; maquette https://claude.ai/artifact/WN7mog1mn9CHzwhxEYGSiC ; l'accord « Vas-y » d'Éric est demandé avant la mise en ligne)
- 🎬 **Générique d'ouverture** (option `fxIntro`, allumée ; avec le vrai plan) : 2,8 s **à chaque ouverture** (et au retour dans l'app après 1 min cachée) sur un calque à part `#miniIntro`
  (dans `#miniTilt`, au-dessus de `#miniFx`, même marge `OV`) : fond, eau et parcs en fondu, **les rues se tracent depuis la maison** (cercle qui grandit, `clip`, avec un front lumineux),
  **les immeubles montent** (les plus proches d'abord, petit rebond `backOut`), teinte du moment, **réverbères** puis fenêtres (s'il fait nuit), halo vert de la maison ; puis fondu (0,35 s) sur la vraie carte.
  **Relief gardé avec** : `introPlay` relance la bascule de `#miniTilt` (`tgo`). Un toucher sur la carte le passe (`introFinish`). `introMaybe` : attend qu'aucune fiche ne soit ouverte (25 s au plus) ;
  **pas de générique si le plan n'est pas là en 4 s** (1er téléchargement). « Réduire les animations » : rien.
- 💡 **Lumières à la vraie tombée de la nuit** (option `fxNuit`) : `nightF()` (0 le jour → 1 la nuit, de 15 min avant le coucher à 30 min après ; pareil le matin) à partir de `planSun` (même calcul que `planPhase`,
  date + maison, sur le téléphone). **Réverbères** (`planLamps` : tous les ~46 m le long des rues de classe 0 et 1, de chaque côté à tour de rôle ; seuil `th` différent pour chacun) dessinés par `nightDraw`
  dans `planAnim` : ils s'allument un par un en grésillant (`lampOn`), un sur 41 est « fatigué » et clignote de temps en temps ; trop nombreux à l'écran = un sur deux / trois partout (700 max).
  **Fenêtres** : gardées toute la journée avec un seuil (`w.th`), 1 sur 17 est une télé bleutée qui scintille. Option éteinte = comme avant (fenêtres seulement la nuit).
- ✨ **Surprises dans le ciel** (option `skyFx`) : calque `#miniSky` au-dessus de la carte (pas penché, sans toucher). Une seule par ouverture, après le générique (`skyMaybe`, `skyPick`) :
  le soir (nuit ≥ 0,6) **1 fois sur 5** : décembre (jusqu'au 25) surtout le **🛷 traîneau** qui passe devant **la vraie lune** (`moonDraw` : âge depuis la nouvelle lune du 6/1/2000, 29,53 j),
  sinon 🌠 étoile filante, ✈️ avion, 🥳 fenêtre en fête (`planFx.party`, dessinée par `nightDraw`) ; **🎆 feux d'artifice** le 31/12 dès 18 h, le 1/1 avant 3 h, le 14/7 dès 21 h (6 fois sur 10) ;
  **🔔 cloches** à Pâques ±3 jours, de jour (1 fois sur 5) ; 🌠 mi-août (10–15) 4 fois sur 10 (Perséides). Le jour : rien (sauf Pâques).
- 🎛️ Superviseur › Options › 🎬 : 3 interrupteurs (`fxIntro`, `fxNuit`, `skyFx`). Superviseur › Voir les surprises › **🌆 Le quartier qui s'allume** : 8 aperçus (générique, nuit qui tombe en accéléré
  `nightDemo` / `nfOver`, traîneau, étoile, avion, feux, fête, cloches), joués sur l'accueil.
- Rien n'est envoyé, rien n'est téléchargé (pas de three.js). Les 6 petits promeneurs de la « carte qui vit » (4.9.11) ne changent pas.
- Tests : `tests/e2e_v76.py` (générique au 2e lancement, pas au 1er, toucher = passer, option éteinte ; lumière la nuit / à la tombée / pas le jour ; coucher à Paris ; chaque surprise ; choix du hasard).
  `e2e_accueil`, `e2e_v49`, `e2e_v61` passés à 4.9.20.

## Version 4.9.21 « Croquette » (APP_NUM 64, libellé 4.9.21 ; « Tu codes » d'Éric le 4/12 à 10 h 17, sans maquette ; idées tirées de son document « Wouaf Balades — Conception & Idées » ; l'accord « Vas-y » d'Éric est demandé avant la mise en ligne)
- 🎵 **Boîte à musique** (option `musique`) : interrupteur `#wmMus` dans la fiche de départ (`wmodesHTML`, `wmodesBind`), retenu sur le téléphone (`wouaf-wmodes`), éteint par défaut.
  En balade (`gw.mus`, pas en express) : une note (gamme pentatonique `PENTA`, son de boîte à musique `musBox`, Web Audio, aucun fichier) à chaque nouveau coin (`musStep` dans `gameFix`,
  au plus une toutes les 20 s, heure du point GPS) ; rue neuve = deux notes plus hautes (6 s mini). `gw.mel` → `res.mel` : mélodie rejouée sur le récap (`musReplay`) + bouton
  « 🎵 Réécouter la mélodie » (`#melAgain`). Respecte ☰ › Sons. **Rappel sans pop-up** : ligne `#musTip` « 🎧 Un écouteur · 🌙 Mode poche · n'appuie pas sur le bouton du côté » dans la fiche
  de départ, les 3 premières balades en musique (`wouaf-mus-n`) ; le mode poche affiche « C'est bon, glisse-moi dans la poche… » (`#pocketMus`) ; filet : écran caché > 20 s pendant
  une balade en musique → bandeau tout de suite + `wouaf-mus-lock` → « La dernière fois, l'écran s'est éteint… » au départ suivant.
- ↩️ **Mode Élastique** (option `elast`, montant `elastCs` = 15) : interrupteur `#wmEl` au départ ; `gw.el = { half, turned, out, old, fresh }` (`walkModesInit`) ; demi-tour à la moitié
  de la durée prévue (`elastTick` dans `updateWalk` : 3 notes descendantes, petit tic, bandeau, message en mode poche) ; avant : points de l'aller tous les ~12 m ; après : `elastFix`
  compte le retour « déjà pris » (à < 20 m de l'aller, 120 m devant la porte ignorés) ou « autre rue » ; « Déjà pris à l'aller » au plus toutes les 2 min ; ligne de balade `elastLine`.
  Réussi = retour ≥ 300 m et ≥ 75 % par d'autres rues → bonus hors plafond (`gx.el`, retiré par `applyVoid`), ligne du récap ; sinon « La prochaine fois ! ».
- 🏠 **Dernier crochet** (option `crochet`, montant `crochetCs` = 10, avec le vrai plan) : `crocCheck` (dans `gameFix`) après 10 min, à < 200 m de la maison, après s'en être éloigné
  de 350 m (`maxAway`) : 1 ou 2 rues du plan (40–400 m, milieu ≤ 320 m de la maison, ≤ 250 m de moi) jamais faites (ni `planTraceIdx`, ni la balade en cours) ; une seule fois par balade ;
  2 notes + petit tic + bandeau « 🏠 Avant de rentrer… Un petit détour ? +10 » (« 👍 J'y vais » / « Non, je rentre ») ou bandeau court si un autre est affiché ; rues en bleu sur la carte
  (`crocline`, pas doré). `crocHit` : 60 % des points à < 22 m → +10 hors plafond (`gx.cr`), récap « Dernier crochet réussi ». Rentrer sans le faire : rien.
- Superviseur › Options › **🚶 En balade** : `musique`, `elast` + `elastCs`, `crochet` + `crochetCs`. Pas les « zones à éviter » (Éric, 4/12). Rien n'est envoyé.
- Tests : `tests/e2e_v77.py` ; `e2e_accueil`, `e2e_v49`, `e2e_v61` passés à 4.9.21.

## Version 4.9.22 « Croquette » (APP_NUM 64, libellé 4.9.22 ; « Vas-y, code tout » d'Éric le 4/12 à 13 h 33 ; l'accord « Vas-y » d'Éric est demandé avant la mise en ligne)
- 📲 **Une carte NFC pour partir ET rentrer** (testé par Éric le 4/12 : automatisation Raccourcis › NFC › « Exécuter immédiatement » › raccourci « Sortir Roxy » = « Ouvrir les URL »
  `webapp://…#go`) : `goFromShortcut` : pas de balade → elle démarre (balade libre) ; **balade en cours → `nfcEnd`** : moins de 2 min → toast (double badge au départ), sinon `finishWalk`
  (comme « Fini »), ou `stopWalk(homeAt)` si on est rentré depuis plus de 2 min. **Parade** (`NFC_GUARD` = 10 min après `END_KEY`) : « 🏠 Ta balade est déjà terminée ✓ » + « Repartir quand même »
  (simple bandeau si le récap est ouvert). App fermée pendant la balade : la reprise (`CUR_KEY`) se fait, puis `#go` est traité 1,2 s après (badge du retour).
- 🏠 **Plus de fin automatique devant la maison** (option `homeAuto`, éteinte par défaut ; allumée = ancien compte à rebours `startHome`) : `checkHome` note l'arrivée `homeAt`
  (< 50 m du 1er point, après 5 min et 200 m d'éloignement ; repartir à > 90 m l'efface ; gardé par `persist`) ; `homeTick` (dans `updateWalk`, chaque tic) : **5 min** → petit tic + bandeau
  « 🏠 Tu es rentré ? Badge la carte ou touche Fini » (⏹ Terminer = coupé à l'arrivée / Je continue) ; **10 min** → `stopWalk(homeAt)`, coupé à l'arrivée (+1 min) + toast.
- 🗺️ **Pastille « Propose-moi un parcours »** (`#wProp`, `propPill`) en haut de la balade libre, les 3 premières minutes et à moins de 300 m de la maison : `chooseRoute` (la balade continue,
  chrono gardé ; « Continuer en libre » = `backToWalk`).
- 📲 **Tuto** : ☰ Moi › 📲 **Carte NFC** (`sheetShortcut`, avant « Raccourci ») : « Badger pour partir et rentrer », 4 étapes (télécharger le raccourci, Automatisation › NFC, Exécuter immédiatement),
  lien de secours `#nfcCopy` ; la partie « icône sur l'écran d'accueil » reste en dessous.
- Limite : l'iPhone ne lit la carte qu'écran allumé (pas de « mode Express » comme le passe Navigo) ; chaque promeneur fait l'automatisation sur son téléphone.
- Tests : `tests/e2e_v78.py` ; `e2e_accueil`, `e2e_v49`, `e2e_v61` passés à 4.9.22.

## Version 4.9.23 « Croquette » (APP_NUM 64, libellé 4.9.23 ; « Vas-y, carrément » d'Éric le 4/12 à 14 h 31 ; l'accord « Vas-y » d'Éric est demandé avant la mise en ligne)
- 🐛 **L'iPhone jette le « #go »** du lien `webapp://…#go` (l'app s'ouvre sur l'accueil : départ et retour par la carte NFC ne marchaient pas, 4/12).
- 📲 **Badge par le serveur** : le raccourci « Sortir Roxy » fait **deux actions** : « Obtenir le contenu de l'URL » `<Worker>/badge` (KV `badge` = `{ t, taken }` : ni prénom ni position),
  puis « Ouvrir les URL » `webapp://…`. L'app, à l'ouverture (`badgeTake` après le démarrage, aussi après une reprise de balade) et au retour au premier plan
  (`visibilitychange`, `pageshow`, `startupDone`), appelle `POST /badge-take` : badge de moins de 25 s (`BADGE_MS`) pas encore pris → le premier téléphone le prend →
  `nfcAct()` (= l'ancien `goFromShortcut` sans le #go : part, ou termine avec la parade des 2 min et des 10 min). Sans réseau : l'app s'ouvre seulement. `#go` marche toujours.
- Tuto Moi › 📲 Carte NFC : secours = 2 actions, 2 boutons « Copier le 1er / 2e lien » (`#nfcCopyB`, `#nfcCopy`).
- ⚠️ Éric doit ajouter l'action « Obtenir le contenu de l'URL » à son raccourci partagé : c'est fait, raccourci « Départ balade » (`SHORTCUT_URL` = https://www.icloud.com/shortcuts/f6a5120ccaa84ae097d8b53dbb921717, 4/12 14 h 50 ; tuto NFC renommé).
- Tests : `tests/badge.test.mjs`, `tests/e2e_v79.py`.

## Version 4.9.24 « Croquette » (APP_NUM 64, libellé 4.9.24 ; « Relis le code, trouve les erreurs et optimise » d'Éric le 14/12 ; rien de visible pour les promeneurs ; l'accord « Vas-y » d'Éric est demandé avant la mise en ligne)
- ⚡ **Carnet et chemins relus seulement s'ils ont changé** (`bigGet` : `getLog` = `wouaf-carnet`, `rawTraces` = `wouaf-traces`) : mémoire comparée au texte de `localStorage`,
  on rend une copie de la liste (les objets sont partagés : une entrée modifiée doit être enregistrée, comme aujourd'hui `applyVoid`). Avant, le carnet (trajets compris,
  ~450 Ko pour 140 balades) était relu des dizaines de fois au lancement (amendes jour par jour, Avent, régularité…) : ~90 ms de script au lancement sur ordinateur, 0 maintenant ;
  un dessin de la carte de l'accueil passe de ~4 ms à ~0,4 ms (les chemins étaient relus 2–3 fois par dessin, et à chaque image du relief).
- 🐛 **Badge reçu loin de la maison** (`nfcAct(srv)`) : le badge passe par le serveur, commun à toute la famille ; un téléphone qui revenait au premier plan juste après le badge
  d'un autre (ou après un appel de `/badge` par n'importe qui : le dépôt est public) terminait SA balade. Maintenant, badge pris par `badgeTake` pendant une balade, dernier point GPS
  de moins de 5 min à plus de 250 m du départ ET de la maison → la balade continue (« Badge reçu, mais tu es loin de la maison »). Le lien `#go` (ce téléphone) termine comme avant.
- 🐛 `renderWho()` du début du script plantait en silence (réglages pas encore lus : `PUSH_API`, `opt`, `gainEst`…) : appelé juste après la lecture du script (`queueMicrotask`).
- 🧹 Ménage : deux `bearing` (le 2e gagnait partout : on garde celui-là), clés en double dans `window.__wouaf`, code mort retiré (`offerPayday`, `offerBilan`, `sendBilan`, `bilan`,
  `periodOf`, `showMalus`, `showNews`, `showNewsScreen`, `exploHTML`, `duelLine`, `sheetStreak`, `wxText`, `digestCards` ; ~9 Ko).
- 🕵️ **Épisodes 9 et 10 corrigés** (« Vas-y, fais tout » d'Éric le 14/12) : ép. 9, la farine était sur M. Gravier (qui « n'est jamais venu répéter », ép. 10) et sur Mme Tricot
  (qui « ne sort plus le soir », ép. 2) → « Lucie aussi, sur son bonnet vert. Et même la gardienne des Tilleuls, sur ses lunettes. » ; Gravier « habite à l'autre bout de la ville » (ép. 2) →
  fin de l'ép. 9 : Roxy le **croise au coin de la rue**, l'étui sur le dos (plus de porte ni de paillasson) ; ép. 10, indice 3 : « Monsieur Gravier est passé {dir} il y a cinq minutes, l'étui sur le dos. »
  Texte source `claude/enquetes-episodes-3-12.py` mis à jour avec.
- 🌐 **Worker** : les trophées des mois finis (`honorsAll`) ne se figent plus qu'une fois par jour (cron de 4 h, heure de Paris) au lieu de toutes les 15 min : 2 listes de la KV par passage,
  soit ~190 des 1 000 listes par jour du plan gratuit de Cloudflare (au-delà, les listes échouent). `GET /honors` les fige toujours à la demande.
- Tests : `tests/e2e_v80.py` ; `tests/explo.test.mjs` (« semaine dernière » = 7 jours, 8 tombait deux semaines avant le lundi) ; `e2e_accueil`, `e2e_v49`, `e2e_v61` passés à 4.9.24.
  Connu : `e2e_v76` (coucher du soleil) suppose un navigateur à l'heure de Paris ; `e2e_v61` (novembre) et `e2e_v50` (« 3.9 ») échouent à cause de la date / du numéro.

## 🚿 Suivi Douches hébergé dans le Worker (4/12, demandé par Éric : le Worker à part « suivi-douches » ne se redéployait pas)
- Appli à part (dépôt `suivi-douches`, https://9wsv9ngdft-cmd.github.io/suivi-douches/) ; **rien de commun avec Wouaf** : routes `/douches` (GET état, POST `{ op }`)
  ; push ntfy au superviseur (`cfg.ntfy`, éteint par défaut, `dchPush`) ; seuils `cfg.orange` / `cfg.red` ; coupures d'eau `cuts` gardées par douche ;
  et `/douches/badge?dev=<nom de l'iPhone>` (carte NFC de la porte ; même raccourci pour tous : « iPhone de Léa » → Léa, `dchDevName`, retenu dans `member.dev` ; `?qui=Prénom` marche aussi) et `&eau=on` / `&eau=off` (Siri : « je prends ma douche » / « j'ai fini ma douche »), répond une phrase, données KV sous `dch:` seulement (`dch:cfg`, `dch:act`, `dch:sess`).
  Bloc « SUIVI DOUCHES » juste avant `export default` dans `worker/wouaf-rappels.js`. Pas de clé : prénoms, heures, durées, litres, coût. Test : `tests/douches.test.mjs`.

## 📟 Écran ESP32 (19/12, demandé par Éric : afficher les infos de l'app sur un OLED 128×64)
- Worker `GET /ecran` (public, `ecranTxt`) : texte brut, ASCII sans accents, lignes ≤ 21 caractères ; « #Titre » = nouvel écran : **#Roxy** (dernière sortie : qui,
  il y a combien, durée, humeur), **#Podium** (places des explorateurs de la semaine, jamais les points ; couronne = 1er de la semaine passée), **#Famille** (balades, km,
  heures, trésor de la semaine). Classement et trésor (qui listent la KV) gardés 15 min dans KV `ecran` (`ECRAN_TTL`) : limite de 1 000 listes par jour. Ni position, ni argent.
- Programme Arduino : `esp32/wouaf_ecran/wouaf_ecran.ino` (Wi-Fi à remplir, appel toutes les 5 min, 5 s par écran). Test : `tests/ecran.test.mjs`.

## 🏠 Grand écran tactile 7 pouces (19/12, demandé par Éric : interface à tuiles, maquette https://claude.ai/artifact/6Xbn3DNyqsNZWbKBoMpKUz)
- Carte Waveshare ESP32-S3-Touch-LCD-7 (800 × 480) avec **ESPHome** dans Home Assistant : `esphome/ecran-maison.yaml` (Wi-Fi à remplir en haut ; nom d'appareil `ecran-roxy`).
  Accueil à tuiles (Roxy en grand : vraie photo `roxy.jpg`, anneau d'humeur, pattes qui avancent, podium ; Douches, Météo (température = seulement le Rubicson `sensor.temperature_dehors`, dernier relevé gardé ; plus de météo en haut à droite, Eric 19/12 ; humidité `sensor.thermometre_abrite_humidite` : capteurs 433 MHz par MQTT ; ciel `weather.forecast_home` ; il faut ajouter l’appareil dans HA › ESPHome), Trésor, Famille,
  Ondes = quoi écouter maintenant (page `page_ondes`, script `maj_ondes`, calcul de Kiwi écoute sur l'écran), Agenda / Musique = « bientôt » (fenêtre au toucher) ; pas de Kinect sur l’écran (choix d’Éric le 19/12, bit 4 de `cachees` laissé libre), Réglages : montrer / cacher les tuiles, flèches pour changer leur place (global `ordre`, script `deplacer_tuile`), éteindre l'écran), pages Balades et Douches ; retour à l'accueil après 1 min 30.
- 🌡️ **Page Météo** (toucher la tuile Météo, `page_meteo`, scripts `charger_meteo` / `dessiner_meteo`, décidé par Éric le 19/12) : relevé du Rubicson, min / max du jour, humidité,
  courbe Jour / Semaine / Mois / Année (3 lignes : moyenne, plus bas, plus haut), vent (vitesse, rafales, flèche), pluie des 6 prochaines heures, 3 jours.
  L'écran garde un relevé toutes les 10 min (`met_buf`, 36 au plus) et les envoie par 6 : `POST /meteo` (KV `met` : points de 10 min sur 8 jours + jours sur 400 jours ;
  au plus une écriture toutes les 15 min, sinon 429 et l'écran réessaie) → la courbe revient après une coupure. `GET /meteo.json?r=jour|semaine|mois|annee` : courbe + `ext` =
  Open-Meteo (gratuit, sans compte) autour de la maison de la famille (KV `home`, arrondie), gardé 30 min par Cloudflare. Pas de pluviomètre ni d'anémomètre parmi les capteurs 433 MHz
  (vérifié le 19/12). Test : `tests/meteo.test.mjs`.
- Worker `GET /ecran.json` (public, `ecranJson`) : dernière sortie + humeur, places des explorateurs, couronne, trésor, semaine (`ecranWeek` : balades et km depuis lundi,
  minutes des 7 derniers jours, série de jours ≥ 20 min, toute la famille), compteur famille, douches (`dch:` : qui est dedans, dernière douche, nombre du jour).
  Ni position, ni trajet, ni argent. Partie lente gardée 15 min avec `/ecran` (`ecranCache`, KV `ecran`). Test : `tests/ecran.test.mjs`.
- 1re installation par câble : port **USB** de la carte (le port UART ne répond pas), BOOT maintenu en branchant ; ensuite « Install › Wirelessly ».
- `sdkconfig_options` indispensables : `CONFIG_MBEDTLS_EXTERNAL_MEM_ALLOC` (https), `CONFIG_SPIRAM_XIP_FROM_PSRAM` + caches 64 Ko (image qui ne saute plus), `CONFIG_SPIRAM_TRY_ALLOCATE_WIFI_LWIP` & co (sinon le Wi-Fi ne démarre pas : ESP_ERR_NO_MEM). Wi-Fi tiré des secrets ESPHome (`wifi_ssid`, `wifi_password`). Les ids `j0`, `j1`, `y0`, `y1` sont interdits (math.h).
  Il faut `CONFIG_MBEDTLS_EXTERNAL_MEM_ALLOC` sinon le https échoue (manque de mémoire).

## 🔑 Clé de la maison (22/12, audit points 1–4, « Vas-y » d'Éric)
- Worker : `cleOk(req, env, inBody)` : si le secret **`HOUSE_KEY`** existe dans Cloudflare (Workers › wouaf-notifs › Settings › Variables and Secrets), `/ecran`, `/ecran.json`,
  `/meteo` (POST), `/meteo.json` et `/douches` (GET / POST) exigent la clé : `?k=`, en-tête `X-Cle` (ajouté aux CORS) ou `k` dans le corps (envois de l'appli Douches) ; sinon 401 `{ error: "cle" }`.
  **Sans le secret, rien n'est exigé** (pour mettre les écrans à jour avant). `/douches/badge` reste libre (raccourcis, cartes NFC, Siri de toute la famille).
- `MET_HOME` (coordonnées de secours, ~1 km) retiré : sans maison placée (KV `home`), pas de prévisions. Il reste dans l'historique git.
- Appli Douches (dépôt `suivi-douches`) : réponse « cle » → demande « Code de la maison » une fois (`askKey`, `prompt`), gardé dans `localStorage` (clé `….sync`, comme le champ
  « clé familiale » des Réglages), puis recharge.
- Grand écran (`esphome/ecran-maison.yaml`) : 4 secrets ESPHome : `wouaf_cle` (en-tête `X-Cle` des 3 appels), `api_key` (chiffrement de l'API Home Assistant), `ota_password`,
  `ap_password` (Wi-Fi de secours). Écran OLED : `CLE` en haut du `.ino`, envoyée en `X-Cle`, « Cle refusee » si 401.
- Encore public (décision à prendre) : `GET /pause` (maison arrondie ~200 m, prénoms, options…), lu par l'app sans compte.
- Test : `tests/ecran.test.mjs` (avec et sans `HOUSE_KEY`, badge libre, `/meteo.json` sans maison).

## 📻 Passage pour l'appli Radio (23/12, demandé par Éric : écouter de partout, Mac éteint)
- Appli à part (dépôt `kiwi-ecoute`, https://9wsv9ngdft-cmd.github.io/kiwi-ecoute/) ; **rien de commun avec Wouaf**, aucune donnée KV. Bloc « RADIO » juste avant `export default` dans le Worker.
- Une page https ne peut pas ouvrir les récepteurs publics (`ws://`) : `GET /radio/etat?h=` (place libre ? + `ts` de `/VER`), `/radio/ws?h=&t=&s=son|bande` (WebSocket relié tel quel),
  `/radio/avions` (secours d'airplanes.live). Seulement les hôtes de `RADIO_KIWI` (Europe, plus 26 récepteurs de 10 autres régions du monde depuis le 23/12) / `RADIO_OWRX`, seulement avec l'origine `https://9wsv9ngdft-cmd.github.io`. Test : `tests/radio.test.mjs`.

## Version 4.9.25 « Croquette » (APP_NUM 64, libellé 4.9.25 ; idée d'Éric le 23/12, choix faits le même jour, « code directement » ; l'accord « Vas-y » d'Éric est demandé avant la mise en ligne)
- 📍 **Cachettes du superviseur** : Éric pose à l'avance ~20 cachettes, chacune 🏴‍☠️ dorée ou 🥈 argentée, et n'a plus à repenser au trésor chaque semaine.
  Worker : KV `stash` = `{ list:[{ id, k:"g"|"s", lat, lon, at, r }], gwk, swk, gl, sl }` (`r` = fois tirée, `gwk` / `swk` = semaine du dernier tirage, `gl` / `sl` = dernière tirée) ;
  `POST /stash` (superviseur seulement) : `list` (défaut) · `add { k, lat, lon }` (60 au plus, `STASH_MAX`) · `del { id }` · `draw { k }` (tirer maintenant). **La liste ne quitte jamais le serveur** :
  les téléphones ne reçoivent que la cachette tirée, dans `hpos` (+ `stash: id`) et `spos` comme avant (même code des promeneurs, rien à changer chez eux).
- 🎲 **Tirage du lundi** (`stashTick`, à chaque `GET /pause` et à chaque passage du cron ; une lecture KV tant que la semaine ne change pas) : une dorée au hasard pour le trésor de la semaine,
  sauf trésor déjà posé à la main ou déjà tiré pour la semaine (une position automatique est remplacée ; jamais si le trésor est trouvé) ; cadeau argenté trouvé ou retiré → nouveau tiré
  parmi les argentées **le lundi suivant** (choix d'Éric). `stashPick` : parmi celles tirées le moins de fois, jamais la dernière s'il y a le choix (pas deux fois la même avant que toutes soient sorties) ;
  une nouvelle cachette prend le compte le plus bas de son genre. 1re cachette d'un genre : tirages à partir du lundi suivant (ou « Tirer maintenant »). La remise à zéro garde les cachettes et retire tout de suite.
- App (`openHuntAdmin`) : texte « Tes cachettes : N dorées · M argentées » (`#tmStTxt`) ; ronds dorés / gris sur la carte (plus gros et cerclés de noir = tirée en ce moment) ;
  **« 📍 Poser des cachettes dorées / argentées »** (`#tmMg`, `#tmMs`, `setMode`) : chaque toucher sur la carte en pose une, sans recharger la fiche ; toucher un rond → « 🗑️ Retirer cette cachette » (`#tmCx`) ;
  « 🎲 Tirer le trésor / un cadeau argenté maintenant » (`#tmDg`, `#tmDs`, deux touchers si ça remplace quelque chose). Carte plus haute (56 vh), boutons dans la fiche, seul « ← Superviseur » en bas.
- 🐛 Carte du superviseur : `keyboard:false` (sinon le 1er toucher lui donnait le focus, la fiche défilait sous le doigt et le toucher tombait ailleurs).
- Tests : `tests/stash.test.mjs` (Worker), `tests/e2e_v81.py` (vraie carte : `tests/build-leaflet.sh`). `e2e_v43` / `e2e_v44` remis à jour (écran de compte de la 4.4 et pop-up du jour sautés) : verts.

## ☕ Brief du matin sur l'écran 7 pouces (26/12, demandé par Éric)
- Rien de commun avec Wouaf. Worker `GET /brief.json` (public, `briefMake`) : météo 6 h, saint, soleil, pastilles (Seine, air, pollens, vacances zone C, férié), 12 titres (flux RSS lus en direct),
  « ce jour-là » ; textes déjà mis en forme et limités aux lettres de la police ; KV `brief`, 10 min. Une source en panne = le reste s'affiche.
- 📺 Bouton « franceinfo en direct » : `POST /brief/direct` (clé de la maison si `HOUSE_KEY` existe ; 1 par minute, 30 par jour ; KV `brfdir`) → notification web à tous les abonnés ;
  `POST /brief/abo` (`{ sub, off? }`, KV `brfsub`, 20 au plus, ni nom ni position). Abonnement depuis la page du dépôt `briefing-matinal` (`js/notif.js`, `sw.js`), sans autre appli.
- Écran : `esphome/ecran-brief.yaml` (ESPHome, marche **sans Home Assistant**, aucun secret : Wi-Fi choisi depuis le téléphone par le réseau « Ecran-Brief »). Remplace `ecran-maison.yaml` sur la carte.
- 26/12, 1 h 30 (demandé par Éric) : **onglets** en bas de l'écran ou en glissant (`aller`, `glisser`) : Brief · Journée · Culture (mot rare, énigme, ce jour-là) · Radio · Avions (radar) · Animaux (Roxy + oiseaux).
  `brief.json` : `word`, `quiz` (mêmes tirages que la page, `js/culture-data.js`), `hist`. `GET /brief/avions.json` : 8 avions en vol les plus proches (airplanes.live, rien n'est gardé).
  `POST /brief/direct` `{ q }` : `tv` (défaut), une station de `BRIEF_RADIO` (→ `radio.html?s=` du briefing) ou `ondes` (appli Radio). Une étiquette par envoi : sinon la nouvelle notification remplace l'ancienne sans sonner.
  Oiseaux : lus par l'écran directement sur le Mac (BirdNET-Go, `mac:` en haut du YAML), jamais par le Worker.
- Onglet **Journée** (26/12, 1 h 45) : 🚌 TUVIM Épinettes aux arrêts Émile Duployé et Parc Henri Barbusse, vers Mairie d'Issy (choix d'Éric) : `GET /brief/bus.json` = horaires `data/bus.json` du briefing
  (`scripts/update_bus.py`, refait par son Action) + direct Zenbus (GTFS-RT). 📅 agenda : `mac/hub.py` sur le Mac (port 8095, `mac/installer-hub.sh`), rempli par un raccourci iPhone (`POST /agenda`), lu par l'écran sur le Wi-Fi ;
  **jamais par le Worker** (brief.json est public). 27/12 (Eric : pas de geste chaque matin) : le script Scriptable `iphone/agenda-ecran.js` envoie 14 jours d'un coup (`{ jours }`), le hub les garde ;
  « reçu il y a N jours » dès 2 jours sans envoi. Le Mac n'a pas de compte iCloud, il ne peut pas lire le calendrier lui-même. Le Mac est le hub de la maison ; un autre ordinateur le remplacera peut-être : garder ce qui y tourne dans `mac/`.
- Onglet **Tuiles** (26/12 au matin ; Eric : l'ancien accueil était « un peu morne », Roxy « beaucoup trop gros ») : celles de `ecran-maison.yaml` + Bus, Oiseaux, Avions ; 2 rangées de 4.
  **Seule la rangée du haut bouge** (retour d'Eric, 26/12 à 9 h 15) : une tuile à la fois grossit doucement, toutes les 5 s ; Roxy et Oiseaux toujours dedans, les deux autres selon l'heure
  (script `vitrine`, tableau `H` : matin avant 10 h / journée / soir dès 18 h) ; Roxy pas sortie depuis 8 h = en grand une fois sur deux. **La rangée du bas est fixe** (`B` : agenda, bus, météo, douches) ;
  rappel (`rappels`, 1 bit par tuile : rendez-vous < 60 min, bus < 12 min, douche occupée) = contour orange, sans bouger. Pages 7 à 10 (Douches, Balades, Ondes, Météo) : ouvertes par leur tuile. Sur la page Tuiles, une seule requête toutes les 20 s (une requête fige l'image).
  🐦 Page 11 **Oiseaux** (26/12 à 15 h, demandé par Eric ; ouverte par la tuile Oiseaux ou la carte de l'onglet Animaux) : photo de l'espèce avec son auteur, « Réécouter » (extrait de 15 s gardé par BirdNET-Go),
  « Voir en vrai » (caméra, une image toutes les 2 s environ, fermée après 2 min). Tout passe par `mac/hub.py` (`/oiseau.jpg`, `/oiseau.json`, `/oiseau/ecouter`, `/camera.jpg`), qui met les images à la taille de l'écran avec ffmpeg ; rien sur Internet.
  « Réécouter » devient « Arrêter » pendant le chant (`chant`, `taire_oiseau`), et quitter la page le coupe ; fenêtre du QR code et caméra : toucher n'importe où ferme (Eric, 26/12 : « je peux pas annuler »).
  L'écran n'a pas de haut-parleur : le son sort du Mac mini en attendant une petite enceinte ESP32 près de la fenêtre (idée d'Eric ; `/oiseau.wav?id=` est prêt pour elle).
  Home Assistant facultatif (`api:` sans clé écrite, `reboot_timeout: 0s`) : seulement le thermomètre de dehors ; sans lui, la température d'Internet.
- 🏠 **Accueil = « la maison en coupe »** (26/12 au soir, « Bon, vas-y, code » d'Eric à 21 h 10) : page 12 `p_maison`, tableau peint plein écran (images `esphome/tableau/`, voir LISEZMOI.md), affichée au démarrage et
  après 5 min sans toucher ; les onglets sont cachés dessus, un toucher ouvre les tuiles, glisser vers la gauche ouvre le Brief ; 8e onglet « Maison ». Script `tableau` : heure, image selon le soleil et la météo
  (`fond`, téléchargée du site), Roxy (en balade = `roxy.dehors` de `/ecran.json`, jamais qui ; panier de 22 h à 7 h ; sinon selon `mood`), oiseau de l'espèce reconnue depuis moins de 45 min (arrive en volant),
  écran du Mac allumé s'il répond, fumée s'il fait ≤ 13°, pluie / neige au jardin seulement. 🖌 Monet ↔ livre illustré (`style_tableau`, retenu). 🌙 « Bonne nuit » = éteint l'écran, rien d'autre.
  **Rien d'inventé** : le HomePod est dessiné sans état et sa carte dit « pas encore relié ».
- 🌙 Soir (coucher → lever du soleil) : fond noir, chaque couleur du jour a la sienne (`couleurs`, une nouvelle couleur doit être ajoutée au tableau). Éteint de 23 h à 6 h 30 (`horaires`), un toucher rallume 2 min.
  Le rétroéclairage de la carte n'a pas de réglage (CH422G : tout ou rien).
- 🐦 **Oiseaux, vue d'ensemble** (27/12, demandé par Eric : « plus complet », graphiques, jour / semaine / mois / année) : page 13 `p_vue`, ouverte par la tuile Oiseaux et l'onglet Animaux ; ‹ › = période d'avant / d'après ;
  une ligne par espèce (petit dessin, orange = première fois), une case par heure / jour / mois, plus foncée = plus de chants ; rien n'est dessiné avant le 1er jour d'écoute ni après maintenant.
  Toucher une ligne = fiche (photo, première et dernière fois, heures, « Réécouter »). « En direct » = l'ancienne page 11. Calculs sur le Mac : `mac/hub.py` (`/oiseaux.json?r=&o=`, `/oiseau/bilan.json?sp=`), à partir de BirdNET-Go. Test : `python3 tests/hub_test.py`.
- 🧺 **Machine à laver** (27/12) : watts de la prise Tapo lus dans Home Assistant (`sensor.kessapeutfoot_kessapeutfoot_consommation_actuelle`), jamais commandée. Script `machine` : mêmes seuils que l'alerte (10 W ; 3 min = tourne,
  10 min = arrêtée) ; repart dans l'heure = même cycle. Dessin : linge qui tourne + voyant orange, puis linge posé + voyant vert (6 h au plus) ; toucher = fiche (watts, durée, énergie si le compteur du mois répond).
- 📺 **Télé** (27/12, demandé par Eric) : `http://<mac>:8098/tele/etat.json` (`tele`, `pause` ; télécommande de la maison, sur le Mac), lu toutes les 20 s quand la maison est affichée. Scripts `tele` et `tele_dessin` : paysage qui bouge dans l'écran,
  deux barres en pause, noir sinon ou si le Mac ne répond pas depuis 3 min. Non vérifié : la télé reste peut-être joignable en veille (se corrige côté Mac).
- 📷 **Caméra de dehors** (27/12, « Vas-y et colis et autre animaux ou autre » d'Eric) : `mac/guetteur.py` (port 8097, LaunchAgent `fr.maison.guetteur`, `sh mac/installer-guetteur.sh`) regarde `oiseaux.local/photo.jpg`
  2 fois par seconde depuis le 28/12 à 15 h, en vrai 1,2 à 1,5 image reçue (à 3 demandées : 1,6 à 1,9 seulement et plus chaud ; `EVERY`, essais avec `GUETTEUR_CADENCE` ; analyse une fois par seconde, `LOOK` ; moins si le Wi-Fi peine : le son des oiseaux passe avant), YOLOX-tiny seulement si l'image bouge : personne, chat, chien, oiseau, autre animal ; **« objet déposé » = quelque chose de nouveau et d'immobile
  après le départ d'une personne** (« colis » n'est pas reconnu en tant que tel), « repris » s'il disparaît. Page `http://192.168.1.101:8097` (Wi-Fi de la maison) : photos 7 jours, alertes par sorte, pause, zones masquées (noircies avant l'analyse).
  Alerte ntfy = une phrase, **jamais la photo** ; adresse lue dans les réglages de BirdNET-Go sur le Mac, jamais dans le dépôt. Pas de reconnaissance de visage. Écran : `/ecran.json`, scripts `dehors` et `devant` (personnage 10 min, chat ou traces 15 min,
  objet posé jusqu'à minuit) ; toucher l'allée = fiche. Test : `tests/guetteur_test.py` (numpy, pillow).
- 🔴 **Alertes dessinées dans la maison** (27/12, demandé par Eric : « tous les trucs quand il y a une erreur ») : pastille rouge qui clignote sur l'appareil en panne (script `pannes`), sa fiche dit quoi ; touchée, elle reste rouge sans clignoter.
  Caméra (trop chaude, plus de nouvelles depuis 5 min), Mac, télé (sa télécommande), machine à laver (plus de watts depuis 10 min). **Tout nouvel appareil de la maison est dessiné, animé, et ajouté à `pannes`** (règle d'Eric).
  🔌 Caméra débranchée exprès (27/12) : bouton « Je la débranche » de la page Dehors (`debranchee`) = pas de rouge ; s'efface tout seul quand elle répond de nouveau (ou après 15 min si elle n'a jamais été débranchée).
  Éteint ou arrêté exprès n'est pas une panne ; si tout le Mac se tait, lui seul clignote. Caméra dans l'arbre : reflet qui bouge = elle surveille. Phrases de la caméra : `Guard.camera()` de `mac/guetteur.py`.
- 📺 Toucher la télé = chaîne, heure de fin, émission (`emission` de `/tele/etat.json`) ; seulement « allumée » si la télé ne les donne pas.
- ⏺ **Enregistrer la caméra en un clic** (27/12, demandé par Eric) : page Dehors et fiche de la caméra dans la maison (`filmer`, `POST /filmer`). `Film` de `mac/guetteur.py` : ffmpeg, image + son, zones masquées noircies, 2 min au plus,
  coupé à 80 °C ; `~/.guetteur/videos`, gardées jusqu'à ce qu'on les efface, « Garder » = copie sur l'iPhone. Marche aussi quand la surveillance est arrêtée. Étiquette REC sous la caméra.
  macOS interdit à ffmpeg le réseau de la maison (28/12) : le guetteur lit lui-même la caméra et lui passe le flux par une adresse du Mac (`Relay`). Même règle pour tout autre programme lancé par un service du Mac.
- 🎞️ **Petite vidéo de chaque passage** (28/12, demandé par Eric : « 10 secondes avant, 10 secondes après ») : `Clips` de `mac/guetteur.py`. Faite avec les images **déjà reçues** pour la surveillance (environ 1,4 par seconde, mesuré le 28/12, sans le son), zones masquées comprises :
  rien de plus n'est demandé à la caméra. Les 10 dernières secondes restent en mémoire, jamais sur le disque si personne ne passe ; 90 s au plus ; pas pour « objet déposé » (le geste est dans la vidéo de la personne).
  `~/.guetteur/clips`, `/passage/<id>.mp4`, bouton « ▶ Vidéo » sur la page Dehors, prête environ 20 s après le départ ; effacée avec la photo (7 jours).
- 🌡️ **La caméra ne doit plus chauffer** (27/12 : puce à 113 °C avec un Wi-Fi à -92 dBm, 66 °C une fois rapprochée) : le guetteur lit sa température chaque minute, même à l'arrêt. À 80 °C, il ne regarde plus l'image et envoie une alerte ;
  il ne reprend que si on touche « Reprendre ». Température inconnue depuis 5 min = il ne regarde pas non plus. Le son des oiseaux, lui, continue : si elle reste chaude, il faut la débrancher.
  Wi-Fi de la caméra sous -85 dBm (28/12) : il ne regarde plus l'image non plus, pour laisser la place au son ; reprend tout seul au-dessus de -80. Pastille rouge « Rapproche-la de la box ».
  Caméra qui répond mais n'envoie plus d'image (28/12) : champ `image_ok` de son `/etat` à false = pastille rouge « Débranche-la 10 secondes » (absent = ancien programme de la caméra, rien ne change).
- 📱 **La même chose sur l'iPhone, indépendante** (27/12, Eric : « juste les mêmes infos, déporté sur mon iPhone, pas un accès au WaveShare ») : `http://<mac>:8099`, Wi-Fi de la maison, à mettre sur l'écran d'accueil.
  C'est **le même programme que l'écran** (`ecran-brief.yaml`), fabriqué pour le Mac par `esphome/iphone/fabriquer.py` (écran en mémoire `composants/toile`, envoyé par `miroir.h` : seulement les lignes changées, compressées).
  Rien à dessiner deux fois : **après un changement de l'écran, relancer `sh mac/installer-ecran-iphone.sh`** (la page ouverte se recharge seule). Si un remplacement ne trouve plus son texte, `fabriquer.py` s'arrête et le dit.
  Différences : pas de « Bonne nuit » ni d'heures éteintes, le chant sort du téléphone, relevés météo pas renvoyés ; thermomètre et machine à laver viennent du vrai écran (`/capteurs`, par le hub). Personne ne regarde depuis 1 min = il dort.
- 🔁 **Image de dehors à l'endroit** (27/12, retour d'Eric : gauche et droite étaient échangées) : retournée sur le Mac, **un seul réglage** (`miroir`, allumé), bouton « Retourner l'image » de la page Dehors ; le hub et la web app Oiseaux
  le lisent dans `/ecran.json`. Les zones masquées suivent. **À éteindre le jour où « Miroir » sera activé dans la caméra elle-même**, sinon l'image est retournée deux fois.
- 🪞 **L'écran dans Safari** (27/12, demandé par Eric) : `http://ecran-brief.local:8000`, Wi-Fi de la maison seulement (l'agenda y est visible, jamais par Internet). `esphome/miroir.h`, **à garder à côté de `ecran-brief.yaml`** :
  petit serveur à part dans l'écran, qui envoie la mémoire d'image telle quelle (`/image`, RGB565, 768 Ko, 3 à 5 s par image en Wi-Fi, seulement si quelqu'un regarde ; pause après 10 min) et rejoue toucher / glisser (`POST /geste?x0,y0,x1,y1,ms`, en-tête `X-Ecran`).
  Écran éteint : image assombrie, le premier toucher le rallume (la vraie lumière aussi). Sur ordinateur, l'image vient de `/tmp/fb.raw`.
- 🌿 **Guide low-tech** (28/12, choix d'Eric, préparé par son projet « Low tech ») : `esphome/lowtech.yaml` (`packages:` en haut de `ecran-brief.yaml`, **à garder à côté**), page 14 `p_lowtech` et 5e tuile de la rangée du bas.
  26 projets pas à pas, textes dans l'écran (marche sans Internet), avancement retenu après une coupure, séparé entre l'écran et l'iPhone. Il complète `aller`, `couleurs`, `vitrine` et `p_tuiles` par `!extend`.
  Refabriqué là-bas : refaire ensuite les deux retouches écrites en tête du fichier (tableaux constants, doigt qui glisse).
- 🥕 **Recettes et cuisine** (28/12, demandé par Eric : « sur le Waveshare » à la place du petit OLED, puis « rajouter une cuisine dans la maison, on sait que quelqu'un cuisine ») : `esphome/recettes.yaml` (`packages:`, **à garder à côté**),
  page 15 `p_recettes`. Rien dans l'écran : tout est lu sur le Mac (`mac/atelier/atelier.py`, port 8104 ; `liste.json`, `recette.json`, `ecran.json`, `POST cours`). Recette en cours, étape et minuteurs partagés avec les téléphones.
  Minuteur fini = bandeau rouge sur toutes les pages, écran rallumé ; **pas de son** (l'écran n'a pas de haut-parleur). En cuisine, l'écran reste sur la recette (pas de retour à la maison ni d'extinction).
  Maison : cuisine en bas à droite, machine à laver montée à l'étage, chambre sous le toit ; feu, couvercle, vapeur et four s'animent (`rc_tic`) si `rc_cuit` : recette ouverte et du mouvement depuis moins de 90 min, ou un minuteur (une recette oubliée s'éteint).
  Toucher la cuisine = la recette en cours, sinon la liste ; 5e panne = les recettes du Mac (bit 16). Tuile « Cuisine » dans la rangée du haut, à la place de Musique et Avions (qui ont leur onglet). Images : `tableau/scenes/`, JPEG en **yuvj420p** (l'écran ne lit pas le 4:4:4).
- 🏠 **Vue 3D et volet** (31/12, demandé par Eric : « choisir la visualisation peintre ou 3D », « qu'on y voie aussi le volet roulant ») : `esphome/maison3d.yaml` (`packages:`, **à garder à côté**).
  Le bouton 🖌 ouvre un choix : Monet, livre illustré, « Ta maison en 3D » (`style_tableau` = 2, retenu). La 3D = une image toute faite + une planche de morceaux (volet en 16 pas, télé, machine, cuisine, Mac), lues sur le Mac :
  `mac/hub.py` `/maison3d/*.jpg` (`~/.ecran-hub/maison3d`, fabriquées dans le dépôt privé `scan`, `ecran/`). **Jamais ces images dans ce dépôt, qui est public.** Le Mac ne répond pas = tableau peint en attendant, nouvel essai après 10 min.
  Tout nouvel objet de la maison a donc deux places : tableau peint et 3D (`placer`, et `O[2][6]` dans `pannes`). HomePod (Eric, 1/1 : « dans le salon ») : sur le meuble télé, place supposée.
  Volet du salon : `mac/hub.py` `/volet.json` cherche dans Home Assistant le volet nommé « Volet fenêtre du salon » (lecture seule) ; `absent` = « Pas encore relié », rien n'est dessiné. Mouvement dessiné à sa vraie vitesse (17 s / 18 s).
  **Aucune commande du volet depuis l'écran.** `panne` = 6e pastille rouge (bit 32).
- Test : `tests/brief.test.mjs`.

## Version 4.9.26 « Croquette » (APP_NUM 64, libellé 4.9.26 ; « Ok » d'Éric le 27/12 à 18 h 04 et essai réussi à 18 h 22, avec et sans Internet ; l'accord « Vas-y » d'Éric est demandé avant la mise en ligne)
- 🏠 **Le Mac de la maison garde aussi les balades** (Éric, 27/12 : données chez lui, et ne plus dépendre d'Internet), **en plus** du Worker, qui ne change pas. Seulement sur un téléphone relié :
  Superviseur › 🏠 Mac de la maison (`sheetMac`, adresse `….local` à coller), clé `wouaf-mac` = `{ host, tel, at, n, tr }`. Sans adresse, l'app ne cherche rien : rien ne change pour les autres.
- `macSync` (ouverture, retour dans l'app, 3 s après une balade ; jamais pendant) : demande ce que le Mac a déjà (`/wouaf/etat`), envoie ce qui manque (`/wouaf/garder`) : chemins `wouaf-traces`, carnet **avec les trajets**
  (renvoyé s'il change : balade annulée), jeu et tirelire. Dehors, le Mac ne répond pas : silence, nouvel essai à la prochaine ouverture. `tel` = numéro secret du téléphone ; aucun trajet ne ressort du Mac.
- Mac : `mac/wouaf/serveur.py` (https 8443, page d'aide 8100, SQLite `~/.wouaf-maison/wouaf.db`, LaunchAgent `fr.maison.wouaf`, `sh mac/wouaf/installer.sh`) ; copie chaque jour dans `copies/` (30 jours) et sur une clé USB
  si son nom est dans `~/.wouaf-maison/cle.txt` et qu'elle est branchée. La remise à zéro de l'app n'efface rien sur le Mac.
- 🔐 L'iPhone refuse une page https qui écrit en http : certificat maison (`certificat.sh`), valable pour le seul nom du Mac, clé d'autorité détruite, installé une fois par iPhone. **Celui de l'essai finit le 27/03/2027 :
  en faire un durable avant de passer à la famille.** L'adresse du Mac n'est pas écrite dans l'app (dépôt public).
- Étapes suivantes, chacune avec l'accord d'Éric : la famille (réécrire alors `PRIVACY_TXT`, qui dit que les trajets ne quittent jamais le téléphone), app qui s'ouvre sans Internet, partie Wouaf du Worker sur le Mac ; ne pas éteindre
  le Worker (brief, douches, météo, radio).
- Tests : `tests/wouaf_mac_test.py` (Mac), `tests/e2e_v82.py` (navigateur).

## 🏠 Wouaf entière servie par le Mac (essai, 27/12, demandé par Éric : « Je pensais que tout allait être sur le Mac »)
- But final d'Éric : plus rien de Wouaf sur Internet. Essai **à côté** de l'appli actuelle : `https://<mac>.local:8443/`, icône « Wouaf Mac », vide au départ. L'appli de GitHub et le Worker ne changent pas.
- `mac/wouaf/fabriquer.py` fabrique `~/.wouaf-maison/appli/` à partir de `index.html` (lancé par `installer.sh`, **à relancer après chaque changement de l'appli**) : bibliothèques et polices sur place, `PUSH_API` = `/api` du Mac,
  balades envoyées au Mac d'où vient la page, pas d'amendes pendant l'essai. Un remplacement introuvable arrête tout et le dit.
- `appli-sw.js` : toute l'appli gardée dans le téléphone, **le téléphone d'abord** (l'ouverture n'attend jamais le Mac) ; nouvelle version prise à la maison (`?v=`). Météo, fond de carte et plan du quartier viennent encore d'Internet.
- 🔑 **Partie serveur sur le Mac** (28/12, Éric : « j'ai pas mon compte superviseur ») : `mac/wouaf/maison.mjs` fait tourner **le même `worker/wouaf-rappels.js`** (Node pris sur nodejs.org dans `~/.wouaf-maison`, somme vérifiée ;
  LaunchAgent `fr.maison.wouaf-serveur`, port 8444 sur le Mac seulement) ; sa KV = table `kv` de `wouaf.db`, donc dans la copie de chaque jour. L'appli l'appelle par `/api/…` (`serveur.py` relaie ; douches, brief, météo, écrans et radio refusés : ils restent chez Cloudflare).
  Départ à vide : prénom Éric à la maison = superviseur, sans code. Dehors, `api` abandonne après 5 s. Après un changement du Worker, relancer `installer.sh`.
- Pas encore : comptes (écran sauté, `wouaf-acc-skip`), famille, notifications, reprise de l'historique de l'ancienne adresse, certificat durable.
- Test : `tests/e2e_mac_appli.py` (vrai serveur, vrai https, Mac et Internet coupés).

## 🧺 Machine finie (26/12, demandé par Eric)
- Rien de commun avec Wouaf. `homeassistant/machine-a-laver.yaml` : modèle d'automatisation (blueprint) importé dans Home Assistant par son adresse GitHub ; prise Tapo P110 sur la lavante-séchante Candy (étiquette 1600 W).
  Démarre à > 10 W pendant 3 min, relevé toutes les 30 s ; finie = 10 min sans consommer. Anomalies : arrêt avant 15 min, plus de 10 h de marche (un séchage seul peut dépasser 5 h, vu le 26/12), plus de 2 200 W pendant 2 min, prise injoignable 10 min.
  **Ne coupe jamais la prise** sans l'accord d'Eric. Après une modification, il faut réimporter le modèle dans Home Assistant.
- **Page Maison** (30/12, demandé par Eric) : `mac/accueil/accueil.py` `/machine.json` = état de la machine donné par le hub (`/capteurs`), affiché en haut du mur, watts en petit.
  31/12 (l'écran 7 pouces est souvent débranché) : `mac/hub.py` lit l'historique des watts **directement dans Home Assistant** (`House`, `Washer`, mêmes seuils que l'écran ; mais une machine relancée après l'arrêt est un nouveau cycle, car Eric en enchaîne plusieurs dans l'heure : la règle « repart dans l'heure = même cycle » de l'écran donnait des cycles de 22 h), en lecture seule ; l'écran ne sert plus que
  pour le thermomètre, ou de secours sans clé. Clé d'accès : `~/.ecran-hub/cle-ha` sur le Mac, rangée par `mac/cle-ha.command` (copier la clé puis ouvrir le fichier) ; **jamais dans le dépôt ni dans une discussion**. Test : `tests/hub_test.py`.
  **Regarder seulement** : jamais de bouton ni d'accès à la prise ou à Home Assistant depuis cette page (toute la maison l'ouvre). Test : `tests/accueil_test.py`.
