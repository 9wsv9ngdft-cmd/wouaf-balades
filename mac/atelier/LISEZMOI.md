# L'Atelier Végétal : les recettes de la maison

Page `http://<nom du Mac>.local:8104/atelier/`, servie par le Mac (Wi-Fi de la maison seulement, sans mot de passe, sans Internet).
Recettes, carnet perso, portions, liste de ce qui manque, mode cuisine en grand, minuteurs. Tous les téléphones voient la même recette en cours.

- Installer ou mettre à jour : `sh installer.sh`. Le carnet (`~/.atelier/carnet.json`) n'est jamais touché ; `recettes.json`, si.
- Petit écran OLED : `esp32/atelier_ecran/atelier_ecran.ino` lit `/atelier/ecran` sur le Mac. Rien à reprogrammer pour une nouvelle recette.
- Essais : `python3 tests/atelier_test.py` et `NODE_PATH=$(npm root -g) node tests/page.test.cjs`.
- `recettes.json` : 36 recettes écrites le 28/12/2026 en attendant celles de la page d'origine d'Eric (`atelier_vegetal_esp32.html`).
