#!/bin/sh
# Installe le hub de l'écran sur ce Mac : il démarre tout seul à l'ouverture de session et redémarre s'il s'arrête.
# Désinstaller : launchctl bootout gui/$(id -u)/fr.maison.ecran-hub ; rm -r ~/.ecran-hub ~/Library/LaunchAgents/fr.maison.ecran-hub.plist
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.ecran-hub
PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
mkdir -p "$HOME/.ecran-hub/oiseaux" "$HOME/Library/LaunchAgents"
chmod 700 "$HOME/.ecran-hub"
cp "$ICI/hub.py" "$HOME/.ecran-hub/hub.py"
cp "$ICI"/oiseaux/* "$HOME/.ecran-hub/oiseaux/"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$HOME/.ecran-hub/hub.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict></plist>
FIN
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 2
curl -fsS http://127.0.0.1:8095/agenda.json && echo && echo "Le hub marche. Web app Oiseaux : http://$(scutil --get LocalHostName).local:8095/oiseaux/"
