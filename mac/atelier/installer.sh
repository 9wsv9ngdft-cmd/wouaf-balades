#!/bin/sh
# Installe l'Atelier Végétal sur ce Mac : elle démarre toute seule à l'ouverture de session et redémarre si elle s'arrête.
# Tes recettes sont dans ~/.atelier/carnet.json : une mise à jour n'y touche jamais.
# Désinstaller : launchctl bootout gui/$(id -u)/fr.maison.atelier ; rm ~/Library/LaunchAgents/fr.maison.atelier.plist (~/.atelier garde le carnet)
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.atelier
PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
mkdir -p "$HOME/.atelier/app" "$HOME/Library/LaunchAgents"
chmod 700 "$HOME/.atelier"
cp "$ICI/atelier.py" "$ICI/recettes.json" "$ICI/produits.json" "$HOME/.atelier/"
cp "$ICI"/app/* "$HOME/.atelier/app/"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$HOME/.atelier/atelier.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict></plist>
FIN
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
# macOS met parfois quelques secondes à arrêter l'ancienne
for essai in 1 2 3 4 5; do
  sleep 1
  launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null && break
  [ "$essai" = 5 ] && { echo "L'Atelier n'a pas pu démarrer."; exit 1; }
done
sleep 2
curl -fsS -o /dev/null http://127.0.0.1:8104/atelier/ && echo "La web app marche : http://$(scutil --get LocalHostName).local:8104/atelier/"
