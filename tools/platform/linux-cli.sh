#!/bin/sh
# A narrow end-to-end check of the Linux author's commands. All output goes to a new private folder.
# Usage from the workspace root: sh tools/platform/linux-cli.sh /absolute/new-folder
set -eu
case "${1:-}" in /*) ;; *) echo "give an absolute, new folder" >&2; exit 2 ;; esac
[ ! -e "$1" ] || { echo "the check needs a new folder" >&2; exit 2; }
repo=$(pwd -P)
mkdir -p "$1"
work=$(cd "$1" && pwd -P)
export BLOODSACK="$repo" SDL_VIDEODRIVER=offscreen SDL_AUDIO_DRIVER=dummy
export XDG_DATA_HOME="$work/data"
blood build --dev sack_tool.main -o "$work/sack"
"$work/sack" new "$work/demo"
cd "$work/demo"
"$work/sack" run --offscreen --frames 3 --dump "$work/first.json"
"$work/sack" run --offscreen --frames 3 --dump "$work/second.json"
cmp "$work/first.json" "$work/second.json"
echo 'PASS sack run: same state twice'
"$work/sack" check --quick
echo 'PASS sack check --quick'
"$work/sack" pack
test -x build/demo/demo
test -f build/demo/SDL3-LICENSE.txt
test -s build/demo/THIRD_PARTY.md
test ! -e build/demo/SDL3.dll
mkdir "$work/empty"
cd "$work/empty"
env -i SDL_VIDEODRIVER=offscreen SDL_AUDIO_DRIVER=dummy "$work/demo/build/demo/demo" --offscreen --frames 2
echo 'PASS sack pack: executable with static SDL, from an empty folder and environment'
