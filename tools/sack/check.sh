#!/bin/sh
# Usage: sh tools/sack/check.sh
#
# Makes a game in an empty folder and runs every command on it with the real compiler. It takes a few
# minutes, because `pack` builds for release. Needs `blood` on PATH and works on Windows only, like `pack`.
# KEEP_PICTURES names a folder for the pictures it compares.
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
expect 0 "$sack" check
expect 2 "$sack" check --fast
expect 3 "$sack" check nowhere
# A recording is one file for every use: the switches, and the package `replay` in a test.
expect 0 "$sack" run --frames 90 --offscreen --seed 4 --record run.txt --dump recorded.json
expect 0 "$sack" run --offscreen --replay run.txt --dump replayed.json
cmp recorded.json replayed.json
head -1 run.txt | grep -q "^sack recording 1$"
expect 1 "$sack" run --offscreen --replay none.txt
expect 0 "$sack" run --frames 5 --offscreen --keep moments
test -d moments
expect 0 "$sack" add replay
grep -q 'Dep { name: "replay" }' game/package.blood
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

# A mistake in the game: `draw` asks for a kill. The terminal says so once, the game's own test fails, and a
# packed game keeps it to itself unless somebody asks.
sed -i.old 's/^    fn draw(w: World, mut cx: sack.Ctx) {$/&\
        if w.ids.at(0) is .Some(e) { cx.kills.add(e) }/' game/game.blood
rm game/game.blood.old
said() {
	got=$(grep -c "was to be killed in .draw., which only looks at the world" "$tmp/out.txt" || true)
	if [ "$got" -ne "$1" ]; then
		cat "$tmp/out.txt"
		echo "check: the mistake was printed $got times, and $1 was expected"
		exit 1
	fi
	echo "check: a mistake is printed $1 times when $2"
}
expect 0 "$sack" run --frames 30 --offscreen
said 1 "the game runs"
expect 1 "$sack" test
expect 0 "$sack" pack
# A pack never goes to a folder of the project, also when the program of the game lies there as in an old pack. What a
# player's friend put in the pack stays, and a second pack replaces the first.
find . -type f -not -path "./.blood/*" -not -path "./build/*" | sort > "$tmp/before.txt"
cp build/stars.exe stars.exe
for out in . .. "$PWD" build build/ BUILD build/assets assets ./assets assets/pack game engine/sack; do expect 2 "$sack" pack "$out"; done
rm stars.exe
find . -type f -not -path "./.blood/*" -not -path "./build/*" | sort | cmp - "$tmp/before.txt"
test -f build/assets/manifest.json
echo mine > build/stars/notes.txt
expect 0 "$sack" pack
grep -q mine build/stars/notes.txt
rm build/stars/notes.txt
mkdir "$tmp/friend"
cp -r build/stars "$tmp/friend/"
cd /
expect 0 "$tmp/friend/stars/stars.exe" --frames 30 --offscreen
said 0 "a packed game runs"
expect 0 "$tmp/friend/stars/stars.exe" --frames 30 --offscreen --problems
said 1 "a packed game is asked"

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
# A picture for each second of the game. A run that is played again gives the same names and the same pictures.
expect 0 "$sack" run --offscreen --frames 130 --record tour.txt --png tour.png --png-every 1
mkdir first
mv tour-0001s.png tour-0002s.png first/
expect 0 "$sack" run --offscreen --replay tour.txt --png tour.png --png-every 1
for n in 0001 0002; do
	cmp "first/tour-${n}s.png" "tour-${n}s.png" || { echo "check: the picture tour-${n}s.png is another one when the run is played again"; exit 1; }
done
if cmp -s tour-0001s.png tour-0002s.png; then echo "check: nothing moves between two pictures of a run"; exit 1; fi
if [ -e tour-0003s.png ]; then echo "check: a run of two seconds has a picture for the third"; exit 1; fi
expect 2 "$sack" run --offscreen --frames 3 --png-every 1
grep -qF 'needs `--png FILE` beside it' "$tmp/out.txt"
echo "check: a run saves a picture for each second, the same ones each time"
# `sack add gui` writes the packages into the manifest, and a new game gets a button in the three places that it
# names. The pointer on it changes the picture, and a click and Enter both press it.
cd "$tmp"
expect 0 "$sack" new buttons
cd buttons
expect 0 "$sack" add gui
test -f engine/screen/package.blood
for part in 'Dep { name: "gui" }' 'Dep { name: "screen" }'; do
	[ "$(grep -cF "$part" game/package.blood)" = 1 ] || { echo "check: \`sack add gui\` does not write $part into the manifest once"; exit 1; }
done
for part in 'pub ui: gui.Ui = gui.Ui.new()' 'w.ui.show(mut cx)' 'platform.play_with<World>("buttons", platform.DesktopOptions {}) { w => screen.show(w.ui) }'; do
	grep -qF "$part" "$tmp/out.txt" || { echo "check: \`sack add gui\` does not say $part"; exit 1; }
done
sed -i.old \
	-e 's/^    pub score: Score = Score {}$/&\n    pub ui: gui.Ui = gui.Ui.new()/' \
	-e 's/^    fn update(mut w: World, mut cx: sack.Ctx) { System_for_menu(w, mut cx) }$/    fn update(mut w: World, mut cx: sack.Ctx) {\n        let asked = w.ui.show(mut cx) { mut v =>\n            v.row { mut v =>\n                v.image(sack.Image { path: "gift.png" }, .Px(48.0), .Px(48.0))\n                v.button("A gift", Ask.Gift)\n            }\n        }\n        for a in asked { match a { .Gift => w.score.caught += 100 } }\n    }/' \
	-e 's/^    provide { platform.Native } { platform.play<World>("buttons") }$/    provide { platform.Native, screen.Screen } {\n        platform.play_with<World>("buttons", platform.DesktopOptions {}) { w => screen.show(w.ui) }\n    }/' \
	game/game.blood
rm game/game.blood.old
echo 'enum Ask { Gift }' >> game/game.blood
cp assets/star.png assets/gift.png
printf 'sack recording 1\nseed 1\npointer 9 9\nstep 30\n' > away.txt
cp away.txt again.txt
printf 'sack recording 1\nseed 1\npointer 670 360\nstep 30\n' > over.txt
printf 'sack recording 1\nseed 1\npointer 670 360\nstep 9\ntap MouseLeft\nstep 21\n' > click.txt
printf 'sack recording 1\nseed 1\nstep 9\ntap Enter\nstep 21\n' > enter.txt
for run in away again over click enter; do
	expect 0 "$sack" run --offscreen --debug --replay $run.txt --dump $run.json --png $run.png
	grep -q "sack: " "$tmp/out.txt" && { cat "$tmp/out.txt"; exit 1; }
done
cmp away.png again.png
if cmp -s away.png over.png; then echo "check: the button does not show, or does not react to the pointer"; exit 1; fi
grep -q '"caught":0,' away.json
grep -q '"caught":100,' click.json
grep -q '"caught":100,' enter.json
# The menu names its image by its path. Without the file the picture has a gap, and the tool says why.
rm assets/gift.png
expect 0 "$sack" run --offscreen --debug --replay away.txt --png gap.png
grep -q "there is no .gift.png. in the asset folder" "$tmp/out.txt"
if cmp -s away.png gap.png; then echo "check: the image of the menu does not show"; exit 1; fi
if [ -n "${KEEP_PICTURES:-}" ]; then cp away.png over.png "$KEEP_PICTURES/"; fi
echo "check: a new game shows a button that reacts"
echo "check: ok"
