#!/bin/sh
# Installe le guetteur (caméra de dehors) sur ce Mac : il démarre tout seul à l'ouverture de session et redémarre s'il s'arrête.
# Désinstaller : launchctl bootout gui/$(id -u)/fr.maison.guetteur ; rm -r ~/.guetteur ~/Library/LaunchAgents/fr.maison.guetteur.plist
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
NOM=fr.maison.guetteur
LA="$HOME/.guetteur"
PLIST="$HOME/Library/LaunchAgents/$NOM.plist"
MODELE=https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx
SHA=427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7
mkdir -p "$LA" "$HOME/Library/LaunchAgents"
chmod 700 "$LA"
# le Python de macOS, comme le hub : il a déjà le droit de parler à la caméra
[ -x "$LA/venv/bin/python" ] || /usr/bin/python3 -m venv "$LA/venv"
"$LA/venv/bin/python" -m pip install -q --only-binary :all: onnxruntime==1.19.2 numpy==2.0.2 pillow==11.3.0
if ! echo "$SHA  $LA/yolox_tiny.onnx" | shasum -a 256 -c - >/dev/null 2>&1; then
  curl -fsSL -o "$LA/modele.tmp" "$MODELE"
  echo "$SHA  $LA/modele.tmp" | shasum -a 256 -c - >/dev/null || { echo "Le modèle téléchargé n'est pas le bon."; exit 1; }
  mv "$LA/modele.tmp" "$LA/yolox_tiny.onnx"
fi
cp "$ICI/guetteur.py" "$ICI/guetteur.html" "$LA/"
# mêmes alertes que les oiseaux : leur adresse secrète reste sur ce Mac et n'est jamais affichée
"$LA/venv/bin/python" - "$HOME/.config/birdnet-go/config.yaml" "$LA" <<'FIN'
import re, sys
sys.path.insert(0, sys.argv[2])
sys.dont_write_bytecode = True
from guetteur import Store
s = Store(sys.argv[2])
if not s.set["ntfy"]:
    try:
        m = re.search(r"\bntfy://([\w.-]+(?::\d+)?/[\w-]+)", open(sys.argv[1], encoding="utf-8").read())
    except OSError:
        m = None
    if m:
        s.set["ntfy"] = "https://" + m[1]
        s.write("reglages.json", s.set)
print("Alertes : " + ("reliées." if s.set["ntfy"] else "adresse pas trouvée."))
FIN
cat > "$PLIST" <<FIN
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NOM</string>
  <key>ProgramArguments</key><array><string>$LA/venv/bin/python</string><string>$LA/guetteur.py</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ProcessType</key><string>Background</string>
</dict></plist>
FIN
launchctl bootout "gui/$(id -u)/$NOM" 2>/dev/null || true
sleep 1
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 8
curl -fsS http://127.0.0.1:8097/ecran.json && echo && echo "Le guetteur marche."
