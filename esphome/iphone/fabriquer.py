#!/usr/bin/env python3
"""Fabrique l'écran de l'iPhone à partir de ../ecran-brief.yaml : mêmes pages, mêmes infos, mais un programme à part, sur le Mac.

  python3 fabriquer.py <dossier>      écrit ecran-iphone.yaml, miroir.h, lowtech.yaml, recettes.yaml, maison3d.yaml et composants/ dans ce dossier

Chaque remplacement doit trouver exactement ce qu'il cherche : si ecran-brief.yaml change trop, la fabrication s'arrête et le dit.
"""

import os
import re
import shutil
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
PORT = os.environ.get("IPHONE_PORT", "8099")

MATERIEL = f"""host:
external_components:
  - source: {{ type: local, path: composants }}
network:
output:
  - platform: template
    id: sortie
    type: binary
    write_action: []
light:
  - platform: binary
    output: sortie
    id: retroeclairage
    name: Allumé
    restore_mode: ALWAYS_ON
display:
  - platform: toile
    id: ecran_7
    auto_clear_enabled: false
    update_interval: never
"""

# ce que le vrai écran tient de Home Assistant arrive par lui (/capteurs), à travers le hub
CAPTEURS = """  - id: capteurs
    mode: single
    then:
      - http_request.get:
          url: http://${mac}:8095/capteurs
          capture_response: true
          on_response:
            then:
              - lambda: |-
                  float t, h, w, k, a, b; unsigned age, debut, fin; int ok, etat;
                  miroir::ha = response->status_code == 200 && sscanf(body.c_str(), "%f %u %f %f %f %d %d %u %u %f %f", &t, &age, &h, &w, &k, &ok, &etat, &debut, &fin, &a, &b) == 11 && ok;
                  if (miroir::ha) {
                    id(t_dehors) = t; id(t_dehors_ms) = millis() - age * 1000; id(hum_abri).publish_state(h); id(lav_w).publish_state(w); id(lav_kwh).publish_state(k);
                    id(lav_etat) = etat; id(lav_debut) = debut; id(lav_fin) = fin; id(lav_e0) = a; id(lav_e1) = b;
                  }
          on_error:
            - lambda: miroir::ha = false;
      - script.execute: machine
      - script.execute: pannes
      - script.execute: tuile_meteo
"""

# personne ne regarde depuis une minute : la copie s'arrête, et ne demande plus rien à Internet ni au Mac
REVEIL = """          miroir::allume = true;
          const bool on = id(retroeclairage).current_values.is_on();
          if (miroir::geste) id(touche) = millis();
          if (on && !miroir::vu_depuis(60000)) id(eteindre).execute();
          if (!on && miroir::vu_depuis(5000)) { id(rallumer).execute(); id(maj_heure).execute(); id(capteurs).execute(); id(aller).execute(millis() - id(touche) >= 300000 ? 12 : id(page)); }
"""


def fabriquer(y):
    def change(avant, apres, n=1):
        nonlocal y
        if y.count(avant) != n:
            sys.exit(f"ecran-brief.yaml a changé : {y.count(avant)} fois au lieu de {n} : {avant[:90]!r}")
        y = y.replace(avant, apres)

    def bloc(motif, apres, n=1):
        nonlocal y
        y, k = re.subn(motif, lambda m: m.expand(apres) if "\\1" in apres else apres, y, flags=re.S)
        if k != n:
            sys.exit(f"ecran-brief.yaml a changé : {k} fois au lieu de {n} : {motif[:90]!r}")

    bloc(r"#<materiel>.*?#</materiel>\n", MATERIEL)
    change("  name: ecran-brief\n  friendly_name: Écran Brief\n", "  name: ecran-iphone\n  friendly_name: Écran iPhone\n  build_path: construction\n")
    change("  includes:\n", "  includes:\n    - reglages.h\n")
    change('  mac: "192.168.1.101"', '  mac: "127.0.0.1"    ')
    bloc(r"\napi:\n  id: ha\n.*?\n\n", "\n")
    bloc(r"platform: homeassistant\n(    id: \w+\n)    entity_id: \S+\n(?:    on_value:\n(?:      .*?\n)+?(?=  - |\n))?", r"platform: template\n\1    update_interval: never\n", 4)
    change("id(ha).is_connected()", "miroir::ha", 3)
    change("platform: sntp", "platform: host")
    change("    on_time_sync:\n      - script.execute: maj_heure\n", "")
    change("  verify_ssl: false\n", "")
    change("\nlogger:\n", "\nlogger:\n  level: WARN\n")
    change("condition: wifi.connected", 'condition: {lambda: "return true;"}', 2)
    change("  touchscreens:\n    - tactile\n", "")
    # la lumière : pas d'heures, pas de bouton « Bonne nuit », l'heure n'éteint rien
    bloc(r"          miroir::allume = .*?millis\(\);\n", REVEIL)
    bloc(r"(  - id: horaires\n    then:\n      - lambda: \|-\n).*?(?=  - id: rallumer\n)", r"\1          return;\n")
    change("              - script.execute: eteindre\n", "              - delay: 1ms\n", 2)
    change("        - button:\n            x: 738\n            y: 10\n", "        - button:\n            hidden: true\n            x: 738\n            y: 10\n")
    # le relevé du thermomètre est envoyé par le vrai écran seulement
    change("lambda: return id(met_n) >= 6;", "lambda: return false;")
    bloc(r"      - script.execute: machine\n      - script.execute: pannes\n      # #<capteurs>.*?#</capteurs>\n", "      - if:\n          condition: { light.is_on: retroeclairage }\n          then:\n            - script.execute: capteurs\n")
    change("\nscript:\n", "\nscript:\n" + CAPTEURS)
    # le chant sort du téléphone, pas du Mac
    bloc(r"            - http_request\.post:\n                url: !lambda return \"http://\$\{mac\}:8095/oiseau/ecouter.*?(?=            - delay: 16s\n)",
         "            - lambda: |-\n                miroir::jouer(id(extrait));\n                for (auto *l : { id(op_e), id(vf_e) }) lv_label_set_text(l, \"Le chant passe sur ton téléphone.\");\n")
    change("      - http_request.post:\n          url: http://${mac}:8095/oiseau/taire\n", "      - lambda: miroir::jouer(0);\n")
    return y


if __name__ == "__main__":
    vers = sys.argv[1]
    os.makedirs(vers, exist_ok=True)
    with open(os.path.join(ICI, "..", "ecran-brief.yaml"), encoding="utf-8") as f:
        y = fabriquer(f.read())
    with open(os.path.join(vers, "ecran-iphone.yaml"), "w", encoding="utf-8") as f:
        f.write(y)
    with open(os.path.join(vers, "reglages.h"), "w") as f:
        f.write(f"#define MIROIR_PORT {PORT}\n")
    for nom in ("miroir.h", "lowtech.yaml", "recettes.yaml", "maison3d.yaml"):
        shutil.copy(os.path.join(ICI, "..", nom), vers)
    shutil.copytree(os.path.join(ICI, "composants"), os.path.join(vers, "composants"), dirs_exist_ok=True)
