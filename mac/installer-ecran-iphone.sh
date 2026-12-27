#!/bin/sh
# Installe sur ce Mac la copie de l'écran pour l'iPhone (http://<mac>:8099) : mêmes pages, sans toucher au vrai écran.
# À relancer après chaque changement de esphome/ecran-brief.yaml ou miroir.h ; la page ouverte sur le téléphone se recharge toute seule.
# Il faut ESPHome (ESPHOME=/chemin/esphome), les outils de développement d'Apple et openssl (Homebrew).
# Désinstaller : launchctl bootout gui/$(id -u)/fr.maison.ecran-iphone ; rm -r ~/.ecran-iphone ~/Library/LaunchAgents/fr.maison.ecran-iphone.plist
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.ecran-iphone
LA="$HOME/.ecran-iphone"
PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
ESPHOME=${ESPHOME:-esphome}
mkdir -p "$LA" "$HOME/Library/LaunchAgents"
chmod 700 "$LA"
python3 "$ICI/../esphome/iphone/fabriquer.py" "$LA/source"
(cd "$LA/source" && "$ESPHOME" compile ecran-iphone.yaml)
PROG=$(find "$LA/source" -type f -name program -perm -u+x | head -1)
[ -n "$PROG" ] || { echo "Programme introuvable après la compilation."; exit 1; }
cp "$PROG" "$LA/ecran-iphone.tmp" && mv "$LA/ecran-iphone.tmp" "$LA/ecran-iphone"
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$LA/ecran-iphone</string></array>
  <key>EnvironmentVariables</key><dict><key>TZ</key><string>Europe/Paris</string></dict>
  <key>WorkingDirectory</key><string>$LA</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>/dev/null</string>
  <key>StandardErrorPath</key><string>/dev/null</string>
</dict></plist>
FIN
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
sleep 1
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 5
curl -fsS -o /dev/null http://127.0.0.1:8099/ && echo "La copie de l'écran marche."
