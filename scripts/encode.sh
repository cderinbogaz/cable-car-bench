#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p output/videos
options=(-frames:v 307 -c:v libx264 -pix_fmt yuv420p -preset fast -crf 14 -movflags +faststart)
for model in astra glm; do
  for n in {1..307}; do
    printf -v file 'output/%s/%04d.png' "$model" "$n"
    [[ -s "$file" ]] || { echo "Missing $file" >&2; exit 1; }
  done
  ffmpeg -v error -y -framerate 30 -start_number 1 -i "output/$model/%04d.png" "${options[@]}" "output/videos/$model.mp4"
done
ffmpeg -v error -y -framerate 30 -start_number 1 -i output/astra/%04d.png \
  -framerate 30 -start_number 1 -i output/glm/%04d.png -i media/header.png \
  -filter_complex '[0:v][1:v]hstack=shortest=1,pad=2560:800:0:80[base];[base][2:v]overlay=0:0[v]' \
  -map '[v]' "${options[@]}" output/videos/comparison.mp4
