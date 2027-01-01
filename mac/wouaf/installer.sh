#!/bin/sh
# Installe « Wouaf Balades à la maison » sur le Mac : sh installer.sh   (à relancer pour mettre à jour : les balades sont gardées)
# Arrêter sans rien effacer : sh installer.sh arreter
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.wouaf; SRV=fr.maison.wouaf-serveur; NODE_V=v26.15.1; DIR="$HOME/.wouaf-maison"
ESSAI=fr.maison.essai-wouaf; VIEUX="$HOME/.essai-wouaf"
arreter(){ launchctl bootout "gui/$(id -u)/$1" 2>/dev/null || true; rm -f "$HOME/Library/LaunchAgents/$1.plist"; }
if [ "${1:-}" = arreter ]; then arreter $NOM; arreter $SRV; echo "Arrêté. Les balades restent dans $DIR."; exit 0; fi
PY=$(command -v python3) || { echo "Python 3 manque sur ce Mac."; exit 1; }
MAC=$(scutil --get LocalHostName | tr 'A-Z' 'a-z').local
mkdir -p "$DIR" "$HOME/Library/LaunchAgents"; chmod 700 "$DIR"
# l'appli elle-même, si tout le dépôt est là (avant d'arrêter quoi que ce soit : si ça rate, rien n'a changé)
if [ -f "$ICI/../../index.html" ]; then "$PY" "$ICI/fabriquer.py" "$ICI/../.." "$DIR/appli"; fi
# Node, dans le dossier de Wouaf seulement (rien d'installé ailleurs) : téléchargé une fois sur nodejs.org, somme vérifiée
if [ ! -x "$DIR/node-$NODE_V/bin/node" ]; then
  A="node-$NODE_V-darwin-$(uname -m | sed 's/x86_64/x64/')"; T=$(mktemp -d)
  curl -fsSL "https://nodejs.org/dist/$NODE_V/$A.tar.gz" -o "$T/$A.tar.gz"; curl -fsSL "https://nodejs.org/dist/$NODE_V/SHASUMS256.txt" -o "$T/sommes"
  (cd "$T" && grep " $A.tar.gz\$" sommes | shasum -a 256 -c -) || { echo "Node : téléchargement abîmé."; rm -rf "$T"; exit 1; }
  mkdir -p "$DIR/node-$NODE_V/bin"; tar xzf "$T/$A.tar.gz" -C "$T"; cp "$T/$A/bin/node" "$T/$A/LICENSE" "$DIR/node-$NODE_V/bin/"; rm -rf "$T"
fi
"$DIR/node-$NODE_V/bin/node" --version
arreter $NOM; arreter $SRV; arreter $ESSAI   # l'essai du 27/12 utilisait les mêmes ports
sleep 1
for p in 8100 8443 8444; do if lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1; then echo "Le port $p est déjà pris."; exit 1; fi; done
# le certificat de l'essai est repris : l'iPhone n'a pas à en installer un autre
if [ ! -f "$DIR/mac.crt" ]; then
  if [ -f "$VIEUX/mac.crt" ]; then cp -p "$VIEUX/ca.crt" "$VIEUX/mac.crt" "$VIEUX/mac.key" "$DIR/"; else sh "$ICI/certificat.sh" "$MAC" "$DIR"; fi
fi
cp "$ICI/serveur.py" "$ICI/maison.mjs" "$DIR/"
if [ -f "$ICI/../../worker/wouaf-rappels.js" ]; then cp "$ICI/../../worker/wouaf-rappels.js" "$DIR/wouaf-rappels.mjs"; fi
service(){   # service <nom> <programme et arguments…>
  P="$HOME/Library/LaunchAgents/$1.plist"; N=$1; shift
  { cat <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$N</string>
  <key>ProgramArguments</key><array>
FIN
    for a in "$@"; do echo "    <string>$a</string>"; done
    cat <<FIN
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardErrorPath</key><string>$DIR/erreurs.log</string>
</dict></plist>
FIN
  } > "$P"
  launchctl bootstrap "gui/$(id -u)" "$P"
}
service $SRV "$DIR/node-$NODE_V/bin/node" "$DIR/maison.mjs" "$DIR/wouaf-rappels.mjs" "$DIR/wouaf.db" 8444
service $NOM "$PY" "$DIR/serveur.py" "$MAC"
sleep 3
curl -fsS --cacert "$DIR/ca.crt" -H "Origin: https://9wsv9ngdft-cmd.github.io" -d '{"tel":"00000000000000000000000000000000"}' "https://$MAC:8443/wouaf/etat" && echo
curl -fsS -o /dev/null "http://$MAC:8100/"
if [ -d "$DIR/appli" ]; then curl -fsS -o /dev/null --cacert "$DIR/ca.crt" "https://$MAC:8443/"; fi
curl -fsS -o /dev/null --cacert "$DIR/ca.crt" "https://$MAC:8443/api/pause"
echo "Prêt : https://$MAC:8443 · page d'aide : http://$MAC:8100"
