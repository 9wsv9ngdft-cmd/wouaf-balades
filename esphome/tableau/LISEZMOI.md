# 🏠 La maison en coupe (accueil de l'écran 7 pouces)

- `scenes/` : 32 images 800 × 480, `<style>-<moment>-<ciel>.jpg` (monet / livre · matin / jour / soir / nuit · clair / couvert / pluie / neige). L'écran télécharge celle du moment sur le site :
  **changer une image ici suffit, sans réinstaller l'écran** (elle est reprise au prochain changement de moment ou de météo).
- `petits/` : Roxy (contente, attend, veut sortir, en balade, dort) et 21 oiseaux, et `v_*` = ce que voit la caméra de dehors (quelqu'un de dos, objet posé, chat, traces d'un autre animal), fond transparent. Compilés dans le programme : il faut réinstaller l'écran après un changement.
- `atelier/` : tout est dessiné par du code. Refaire les images :

      node atelier/dessiner.js /tmp/base [filtre] && python3 atelier/peindre.py /tmp/base /tmp/peint   # puis PNG → JPEG (ffmpeg -q:v 3)
      node atelier/petits.js /tmp/petits

- La vue « 3D » (la vraie maison d'Eric) n'est **pas ici** : ce dépôt est public. Ses images sont dans son dépôt privé `scan` (`ecran/images/`) et sur le Mac (`~/.ecran-hub/maison3d/`) ; voir `../maison3d.yaml`.
- Règle : ne rien dessiner qu'on ne sait pas. Les fonds ne montrent aucun état d'objet ; un objet relié plus tard = un petit dessin de plus, posé par le script `tableau` de `ecran-brief.yaml`.
