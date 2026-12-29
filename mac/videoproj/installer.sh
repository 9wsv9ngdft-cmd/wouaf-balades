#!/bin/sh
# Installe la télécommande du vidéoprojecteur sur ce Mac : elle démarre à l'ouverture de session et redémarre si elle s'arrête.
# Désinstaller : launchctl bootout gui/$(id -u)/fr.maison.videoproj ; rm -r ~/.videoproj ~/Library/LaunchAgents/fr.maison.videoproj.plist
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.videoproj
PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
if [ ! -f "$PLIST" ] && lsof -nP -iTCP:8105 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Le port 8105 est déjà pris par un autre service : rien n'a été installé."; exit 1
fi
mkdir -p "$HOME/.videoproj/app" "$HOME/Library/LaunchAgents"
chmod 700 "$HOME/.videoproj"
cp "$ICI/videoproj.py" "$HOME/.videoproj/"
cp "$ICI"/app/* "$HOME/.videoproj/app/"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$HOME/.videoproj/videoproj.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict></plist>
FIN
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
# macOS met parfois quelques secondes à arrêter l'ancienne
for essai in 1 2 3 4 5; do
  sleep 1
  launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null && break
  [ "$essai" = 5 ] && { echo "La télécommande n'a pas pu démarrer."; exit 1; }
done
sleep 2
curl -fsS -o /dev/null http://127.0.0.1:8105/ && echo "La page marche : http://$(scutil --get LocalHostName).local:8105/"
