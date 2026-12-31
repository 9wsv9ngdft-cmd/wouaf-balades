#!/bin/sh
# Range la clé d'accès de Home Assistant sur ce Mac, pour que le hub lise la machine à laver sans l'écran du salon.
# La copier dans Home Assistant, puis ouvrir ce fichier : rien à taper, la clé ne s'affiche pas et le presse-papiers est vidé.
# Pour l'enlever : rm ~/.ecran-hub/cle-ha (et supprimer la clé dans Home Assistant, profil > Sécurité).
HA=${HUB_HA:-http://192.168.1.12}
ICI="$HOME/.ecran-hub"
CAPTEUR=sensor.kessapeutfoot_kessapeutfoot_consommation_actuelle
clear
CLE=$(pbpaste | tr -d '[:space:]')
if ! printf %s "$CLE" | grep -Eq '^[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}$'; then
  echo "❌ Ce que tu as copié n'est pas la clé."
  echo "Dans Home Assistant, copie la longue clé, puis ouvre ce fichier une nouvelle fois."
  exit 1
fi
CODE=$(printf 'header = "Authorization: Bearer %s"\n' "$CLE" | curl -s -m 10 -o /dev/null -w '%{http_code}' -K - "$HA/api/states/$CAPTEUR")
case "$CODE" in
  200) ;;
  401) echo "❌ Home Assistant refuse cette clé. Crée-en une nouvelle et recommence."; exit 1 ;;
  404) echo "❌ La clé est bonne, mais Home Assistant ne trouve pas la prise. Dis-le à Claude."; exit 1 ;;
  *) echo "❌ Home Assistant ne répond pas ($CODE). Dis-le à Claude."; exit 1 ;;
esac
mkdir -p "$ICI" && chmod 700 "$ICI"
umask 077
printf %s "$CLE" > "$ICI/cle-ha.tmp" && mv "$ICI/cle-ha.tmp" "$ICI/cle-ha" || { echo "❌ La clé n'a pas pu être rangée."; exit 1; }
printf '' | pbcopy
echo "✅ C'est bon : la clé est rangée sur ce Mac."
echo "Tu peux fermer cette fenêtre. La machine apparaît dans Maison d'ici une minute."
