# L'Atelier Végétal : les recettes de la maison

Page `http://<nom du Mac>.local:8104/atelier/`, servie par le Mac (Wi-Fi de la maison seulement, sans mot de passe, sans Internet).
Recettes, carnet perso, portions, liste de ce qui manque, mode cuisine en grand, minuteurs. Tous les téléphones voient la même recette en cours.

- Installer ou mettre à jour : `sh installer.sh`. Le carnet (`~/.atelier/carnet.json`) n'est jamais touché ; `recettes.json`, si.
- « Avec ce que j'ai » : on coche ce qu'il y a à la maison (enregistré dans le carnet), les recettes faisables passent devant, celles qui finissent les vieux produits frais d'abord. Repris en plus simple de l'appli Bouffe : ni codes-barres, ni quantités, ni planning. `produits.json` dit quels mots d'ingrédient reconnaître (`jours` = tient au frais, `base` = coché d'office, `plus` = son absence n'empêche pas de cuisiner). Une recette livrée avec un ingrédient inconnu fait échouer les essais.
- Écran Waveshare : `/atelier/liste.json`, `/atelier/recette.json?id=…&pers=…` et `/atelier/ecran.json` (format en tête de `atelier.py`) ; ordres par `POST /atelier/cours`.
- Essais : `python3 tests/atelier_test.py` et `NODE_PATH=$(npm root -g) node tests/page.test.cjs`.
- `recettes.json` : les 36 recettes de la page d'origine d'Eric (`atelier_vegetal_esp32.html`, 28/12/2026), étapes recopiées telles quelles, puis nos ajouts (`"ajout": true`, avec `source` quand une recette précise a servi de base). Celles de source « Bouffe » sont ses dîners, rendus véganes et détaillés.
