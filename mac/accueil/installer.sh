#!/bin/sh
# Installe la page d'accueil « Maison » sur ce Mac : elle démarre toute seule à l'ouverture de session et redémarre si elle s'arrête.
# La liste des boutons déjà sur le Mac (~/.accueil/applis.json) n'est jamais remplacée.
# Désinstaller : launchctl bootout gui/$(id -u)/fr.maison.accueil ; rm -r ~/.accueil ~/Library/LaunchAgents/fr.maison.accueil.plist
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.accueil
PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
mkdir -p "$HOME/.accueil/app" "$HOME/Library/LaunchAgents"
chmod 700 "$HOME/.accueil"
cp "$ICI/accueil.py" "$HOME/.accueil/"
cp "$ICI"/app/* "$HOME/.accueil/app/"
[ -f "$HOME/.accueil/applis.json" ] || cp "$ICI/applis.json" "$HOME/.accueil/"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$HOME/.accueil/accueil.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardErrorPath</key><string>$HOME/.accueil/erreurs.txt</string>
</dict></plist>
FIN
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
# macOS met parfois quelques secondes à arrêter l'ancienne
for essai in 1 2 3 4 5; do
  sleep 1
  launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null && break
  [ "$essai" = 5 ] && { echo "La page n'a pas pu démarrer."; exit 1; }
done
sleep 2
curl -fsS -o /dev/null http://127.0.0.1:8103/ && echo "La page marche : http://$(scutil --get LocalHostName).local:8103/"
