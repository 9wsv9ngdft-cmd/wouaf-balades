#!/bin/sh
# Installe la page PS4 sur ce Mac : elle démarre à l'ouverture de session et redémarre si elle s'arrête.
# Désinstaller : launchctl bootout gui/$(id -u)/fr.maison.ps4 ; rm -r ~/.ps4 ~/Library/LaunchAgents/fr.maison.ps4.plist
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.ps4
PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
if [ ! -f "$PLIST" ] && lsof -nP -iTCP:8106 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Le port 8106 est déjà pris par un autre service : rien n'a été installé."; exit 1
fi
mkdir -p "$HOME/.ps4/app" "$HOME/Library/LaunchAgents"
chmod 700 "$HOME/.ps4"
cp "$ICI/ps4.py" "$ICI/box.py" "$ICI/relier.command" "$HOME/.ps4/"
cp "$ICI"/app/* "$HOME/.ps4/app/"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$HOME/.ps4/ps4.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict></plist>
FIN
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
# macOS met parfois quelques secondes à arrêter l'ancienne
for essai in 1 2 3 4 5; do
  sleep 1
  launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null && break
  [ "$essai" = 5 ] && { echo "La page PS4 n'a pas pu démarrer."; exit 1; }
done
sleep 2
curl -fsS -o /dev/null http://127.0.0.1:8106/ && echo "La page marche : http://$(scutil --get LocalHostName).local:8106/"
[ -f "$HOME/.ps4/box.json" ] || echo "Pour relier le bouton à la box : open ~/.ps4/relier.command"
