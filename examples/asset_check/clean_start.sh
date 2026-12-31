#!/bin/sh
# Usage: sh examples/asset_check/clean_start.sh [ASSETS]   Run it from the workspace root.
#
# Exports an asset folder as a finished game has it, and starts from the export alone: another process, in an empty
# folder, with an empty environment, after the sources are gone. Then it takes one file away and expects to be told.
set -eu
from=${1:-examples/walkers/assets}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
blood build --release asset_check.ship.main -o "$tmp/ship" > "$tmp/build.txt" 2>&1 || { cat "$tmp/build.txt"; exit 1; }
cp -r "$from" "$tmp/sources"
# A list, a material and a text have no baked form, and nobody names them here.
printf '{ "needs": ["look.material.json", "story.txt"] }' > "$tmp/sources/level.list.json"
printf '{ "base_color": [0.5, 0.4, 0.3, 1] }' > "$tmp/sources/look.material.json"
printf 'Once upon a time' > "$tmp/sources/story.txt"
"$tmp/ship" "$tmp/sources" "$tmp/game/assets"
rm -r "$tmp/sources"
mkdir "$tmp/empty"
cd "$tmp/empty"
env -i "$tmp/ship" start "$tmp/game/assets"
rm "$tmp/game/assets/look.material.json"
if env -i "$tmp/ship" start "$tmp/game/assets" > "$tmp/told.txt"; then echo "a missing file was not noticed"; exit 1; fi
grep "look.material.json: is missing. .level.list.json. needs it" "$tmp/told.txt"
echo "clean start: ok"
