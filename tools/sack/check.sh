#!/bin/sh
# Usage: sh tools/sack/check.sh
#
# Makes a game in an empty folder and runs every command on it with the real compiler. It takes a few
# minutes, because `pack` builds for release. Needs `blood` on PATH and works on Windows only, like `pack`.
# KEEP_PICTURES names a folder for the three pictures it compares.
set -eu

root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

expect() {
	want=$1
	shift
	got=0
	"$@" > "$tmp/out.txt" 2>&1 || got=$?
	if [ "$got" -ne "$want" ]; then
		cat "$tmp/out.txt"
		echo "check: \`$*\` ended with $got, and $want was expected"
		exit 1
	fi
	echo "check: $(basename "$1") $2 ends with $want"
}

cd "$root"
blood build sack_tool.main -o "$tmp/sack.exe" > /dev/null
BLOODSACK=$(cygpath -m "$root" 2>/dev/null || echo "$root")
export BLOODSACK
cd "$tmp"
sack="$tmp/sack.exe"
expect 3 "$sack" run
expect 2 "$sack" dance
expect 2 "$sack" new My-Game
expect 0 "$sack" new stars
expect 3 "$sack" new stars
cd stars
expect 0 "$sack" run --frames 60 --offscreen --dump first.json
expect 0 "$sack" run --frames 60 --offscreen --dump second.json
cmp first.json second.json
# A recording is one file for every use: the switches, and the package `replay` in a test.
expect 0 "$sack" run --frames 90 --offscreen --seed 4 --record run.txt --dump recorded.json
expect 0 "$sack" run --offscreen --replay run.txt --dump replayed.json
cmp recorded.json replayed.json
head -1 run.txt | grep -q "^sack recording 1$"
expect 1 "$sack" run --offscreen --replay none.txt
expect 0 "$sack" run --frames 5 --offscreen --keep moments
test -d moments
expect 0 "$sack" add replay
sed -i.old 's/^    ]$/    ]\n    test_deps: [Dep { name: "replay" }]/' game/package.blood
rm game/package.blood.old
{
	echo 'namespace stars'
	echo 'const RUN: str = r#"'"$(cat run.txt)"
	cat <<'END'
"#

test "a recording of the tool opens in the package replay" {
    let p: replay.Playback<World> = replay.open(sack.Recording.parse(RUN)?)?
    p.seek_frame(90)
    p.seek_frame(30)
    assert p.cx.time.tick == 30 && p.len() == 90
}
END
} > game/run_tests.blood
# `sound` needs another package of the engine, and the project must still build with it.
expect 0 "$sack" add sound
test -f engine/vorbis/package.blood
expect 2 "$sack" run --offscreen
expect 0 "$sack" test
expect 0 "$sack" design
expect 0 "$sack" bake
expect 0 "$sack" pack
mkdir "$tmp/friend"
cp -r build/stars "$tmp/friend/"
cd /
expect 0 "$tmp/friend/stars/stars.exe" --frames 30 --offscreen

# A new game shows a model from its asset folder, a lamp and a shadow. It is drawn three times: whole,
# without the sun that casts the shadow, and without the file of the model. All three must differ.
cd "$tmp"
expect 0 "$sack" new harbour_walk
cd harbour_walk
mkdir assets/models
cp "$root/examples/harbour/assets/models/tug.glb" assets/models/boat.glb
cat > game/yard.blood <<'END'
namespace harbour_walk

/// The boat of the player on a floor, for as long as the game shows it.
@derive(System)
fn draw_yard(mut scene: sack.Scene, score: Score) {
    scene.look(math.Vec3.new(3.0, 3.0, 4.0), math.Vec3.ZERO)
    if score.caught == 0 { scene.sun(math.Vec3.new(-0.6, -1.0, -0.4)) }
    scene.light(sack.Light { color: sack.Color.rgb(1.0, 0.6, 0.3), intensity: 6.0, range: 6.0 }, sack.Transform3 { pos: math.Vec3.new(1.5, 1.2, 1.5) })
    scene.model(sack.GROUND, sack.Transform3 {})
    scene.model(sack.Model { path: "models/boat.glb" }, sack.Transform3 { scale: 0.05 })
}
END
sed -i.old 's/^        System_for_draw_basket(w, mut cx)$/        System_for_draw_yard(w, mut cx)/' game/game.blood
rm game/game.blood.old
expect 0 "$sack" run --offscreen --debug --frames 3 --png whole.png
grep -q "sack: " "$tmp/out.txt" && { cat "$tmp/out.txt"; echo "check: the game complains about a file"; exit 1; }
sed -i.old 's/score.caught == 0/score.caught == 1/' game/yard.blood
rm game/yard.blood.old
expect 0 "$sack" run --offscreen --debug --frames 3 --png dark.png
rm assets/models/boat.glb
expect 0 "$sack" run --offscreen --debug --frames 3 --png empty.png
grep -q "there is no .models/boat.glb. in the asset folder" "$tmp/out.txt"
for pair in "whole dark" "dark empty"; do
	set -- $pair
	if cmp -s "$1.png" "$2.png"; then echo "check: $1.png and $2.png are the same picture"; exit 1; fi
done
if [ -n "${KEEP_PICTURES:-}" ]; then cp whole.png dark.png empty.png "$KEEP_PICTURES/"; fi
echo "check: a new game shows a model, a lamp and a shadow"
echo "check: ok"
