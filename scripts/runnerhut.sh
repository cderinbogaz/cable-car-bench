#!/usr/bin/env bash
# Example only. No upload or paid job unless --submit is passed.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# -lt 3 || $# -gt 4 || ( $# -eq 4 && $4 != --submit ) ]]; then
  echo "Usage: bash scripts/runnerhut.sh astra|glm 229|1-307 MAX_USD [--submit]" >&2
  exit 2
fi
model=$1
frames=$2
cap=$3
[[ $model == astra || $model == glm ]] || exit 2
[[ $frames =~ ^([1-9][0-9]{0,2})(-([1-9][0-9]{0,2}))?$ ]] || exit 2
first=${BASH_REMATCH[1]}
last=${BASH_REMATCH[3]:-$first}
(( first <= last && last <= 307 )) || exit 2
[[ $cap =~ ^[0-9]+([.][0-9]+)?$ ]] || exit 2
dest="output/runnerhut/$model-$frames"
cmd=(runnerhut render "$dest/$model.blend" --frames "$frames" --max-usd "$cap" --resolution 100 --samples 256 --output "$dest/frames")
printf '%q ' "${cmd[@]}"
printf '\n'
if [[ ${4:-} != --submit ]]; then exit 0; fi
[[ -f "scenes/$model/scene.blend" ]] || { echo "Run scripts/build.sh first" >&2; exit 1; }
mkdir -p output/runnerhut
mkdir "$dest" || { echo "Check your existing job with runnerhut render status before resubmitting" >&2; exit 1; }
cp "scenes/$model/scene.blend" "$dest/"
"${cmd[@]}"
