# Maison : la page d'accueil de toutes les applis

Une seule icône sur l'iPhone, `http://<nom du Mac>.local:8103/`, servie par le Mac (Wi-Fi de la maison seulement, sans mot de passe).
Une fenêtre par appli, allumée quand l'appli répond ; les nuages ont besoin d'Internet.

## Ajouter un bouton (sur le Mac, sans rien relancer)

    python3 ~/.accueil/accueil.py ajouter --id plantes --nom "Plantes" --emoji 🪴 --url 'http://{mac}:8104/' --note "Arrosage"

- `{mac}` = le Mac, quelle que soit son adresse. `{nom}` = son nom en .local, pour une page en https.
- `--internet` si l'appli ne marche pas sans Internet. `--avant oiseaux` pour choisir la place.
- `--sinon 'http://…'` : autre adresse, ouverte si la première ne répond pas (le relais de la caméra change de nom).
- Le même `--id` met le bouton à jour. `liste` montre tout, `retirer --id plantes` enlève.
- La vraie liste est `~/.accueil/applis.json` sur le Mac. `applis.json` ici sert seulement à la première installation : y reporter les ajouts.

Installer ou mettre à jour la page : `sh installer.sh`. Test : `python3 tests/accueil_test.py`.
