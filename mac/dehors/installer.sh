#!/bin/sh
# Installe le passage Tailscale sur ce Mac : les applis de la maison deviennent joignables par les appareils du compte Tailscale.
# La liste des ports déjà sur le Mac (~/.dehors/ports.json) n'est jamais remplacée.
# Tout couper : launchctl bootout gui/$(id -u)/fr.maison.dehors ; rm -r ~/.dehors ~/Library/LaunchAgents/fr.maison.dehors.plist
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.dehors
PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
mkdir -p "$HOME/.dehors" "$HOME/Library/LaunchAgents"
chmod 700 "$HOME/.dehors"
cp "$ICI/passerelle.py" "$HOME/.dehors/"
[ -f "$HOME/.dehors/ports.json" ] || cp "$ICI/ports.json" "$HOME/.dehors/"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>$HOME/.dehors/passerelle.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$HOME/.dehors/journal.txt</string>
  <key>StandardErrorPath</key><string>$HOME/.dehors/journal.txt</string>
</dict></plist>
FIN
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
for essai in 1 2 3 4 5; do
  sleep 1
  launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null && break
  [ "$essai" = 5 ] && { echo "Le passage n'a pas pu démarrer."; exit 1; }
done
sleep 3
tail -n 1 "$HOME/.dehors/journal.txt"
