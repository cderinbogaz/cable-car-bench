#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
for model in astra glm; do
  (cd "scenes/$model" && "$B" -b --factory-startup --python-exit-code 1 -P build.py)
  "$B" -b --factory-startup --disable-autoexec "scenes/$model/scene.blend" --python-exit-code 1 -P scripts/metal.py -- "$model"
done
