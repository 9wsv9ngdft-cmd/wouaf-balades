#!/bin/sh
# Installe « Wouaf Balades à la maison » sur le Mac : sh installer.sh   (à relancer pour mettre à jour : les balades sont gardées)
# Arrêter sans rien effacer : sh installer.sh arreter
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.wouaf; DIR="$HOME/.wouaf-maison"; PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
ESSAI=fr.maison.essai-wouaf; VIEUX="$HOME/.essai-wouaf"
arreter(){ launchctl bootout "gui/$(id -u)/$1" 2>/dev/null || true; rm -f "$HOME/Library/LaunchAgents/$1.plist"; }
if [ "${1:-}" = arreter ]; then arreter $NOM; echo "Arrêté. Les balades restent dans $DIR."; exit 0; fi
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
MAC=$(scutil --get LocalHostName | tr 'A-Z' 'a-z').local
mkdir -p "$DIR" "$HOME/Library/LaunchAgents"; chmod 700 "$DIR"
# l'appli elle-même, si tout le dépôt est là (avant d'arrêter quoi que ce soit : si ça rate, rien n'a changé)
if [ -f "$ICI/../../index.html" ]; then "$PY" "$ICI/fabriquer.py" "$ICI/../.." "$DIR/appli"; fi
arreter $NOM; arreter $ESSAI   # l'essai du 27/12 utilisait les mêmes ports
sleep 1
for p in 8100 8443; do if lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1; then echo "Le port $p est déjà pris."; exit 1; fi; done
# le certificat de l'essai est repris : l'iPhone n'a pas à en installer un autre
if [ ! -f "$DIR/mac.crt" ]; then
  if [ -f "$VIEUX/mac.crt" ]; then cp -p "$VIEUX/ca.crt" "$VIEUX/mac.crt" "$VIEUX/mac.key" "$DIR/"; else sh "$ICI/certificat.sh" "$MAC" "$DIR"; fi
fi
cp "$ICI/serveur.py" "$DIR/serveur.py"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$DIR/serveur.py</string><string>$MAC</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardErrorPath</key><string>$DIR/erreurs.log</string>
</dict></plist>
FIN
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 2
curl -fsS --cacert "$DIR/ca.crt" -H "Origin: https://9wsv9ngdft-cmd.github.io" -d '{"tel":"00000000000000000000000000000000"}' "https://$MAC:8443/wouaf/etat" && echo
curl -fsS -o /dev/null "http://$MAC:8100/"
if [ -d "$DIR/appli" ]; then curl -fsS -o /dev/null --cacert "$DIR/ca.crt" "https://$MAC:8443/"; fi
echo "Prêt : https://$MAC:8443 · page d'aide : http://$MAC:8100"
