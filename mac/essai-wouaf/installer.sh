#!/bin/sh
# Essai « l'iPhone parle au Mac » : sh installer.sh     Tout enlever : sh installer.sh enlever
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.essai-wouaf; DIR="$HOME/.essai-wouaf"; PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
if [ "${1:-}" = enlever ]; then
  launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
  rm -rf "$DIR" "$PLIST"; echo "Essai enlevé."; exit 0
fi
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
MAC=$(scutil --get LocalHostName | tr 'A-Z' 'a-z').local
mkdir -p "$DIR" "$HOME/Library/LaunchAgents"; chmod 700 "$DIR"
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
for p in 8100 8443; do if lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1; then echo "Le port $p est déjà pris."; exit 1; fi; done
[ -f "$DIR/mac.crt" ] || sh "$ICI/certificat.sh" "$MAC" "$DIR"   # gardé si déjà là : l'iPhone n'a pas à le réinstaller
cp "$ICI/essai.py" "$DIR/essai.py"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$DIR/essai.py</string><string>$MAC</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict></plist>
FIN
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 2
curl -fsS --cacert "$DIR/ca.crt" -H "Origin: https://9wsv9ngdft-cmd.github.io" "https://$MAC:8443/etat" && echo
curl -fsS -o /dev/null "http://$MAC:8100/"
echo "Prêt : http://$MAC:8100"
