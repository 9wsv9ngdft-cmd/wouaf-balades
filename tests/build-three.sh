#!/bin/sh
# three.js r128 (le même fichier que cdnjs) pour tests/e2e_v68.py : /tmp/three.min.js
set -e
[ -s /tmp/three.min.js ] && exit 0
rm -rf /tmp/t3 && git clone -q --depth 1 --branch r128 --filter=blob:none --sparse https://github.com/mrdoob/three.js /tmp/t3
cd /tmp/t3 && git sparse-checkout set --no-cone /build/three.min.js && cp build/three.min.js /tmp/three.min.js
