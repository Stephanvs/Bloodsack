#!/bin/sh
# Usage: sh tools/sack/check.sh
#
# Makes a game in an empty folder, plays it through, and runs every command on it with the real compiler. It takes ten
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

wrong() { echo "check: $*"; exit 1; }

# Plays the game in this folder: NAME, the page that must be open at the end, and the lines of a recording.
stage() {
	printf "sack recording 1\nseed 1\n$3" > "$1.txt"
	./build/through.exe --offscreen --replay "$1.txt" --dump "$1.json" --saves "$saves" || wrong "the run \`$1\` of a new game failed"
	grep -q "\"page\":\"$2\"" "$1.json" || { grep -o '"page":"[A-Za-z]*"' "$1.json"; echo "check: the run \`$1\` of a new game must end on the page $2"; exit 1; }
}

# A number in what a run left behind: how many steps or frames it had, or a part of the score.
number() { grep -o "\"$2\":[0-9]*" "$1.json" | head -1 | cut -d: -f2; }

# Builds the new game NAME in this folder once, because `sack run` asks the compiler each time.
ready() {
	mkdir runs
	saves=runs/saves.json
	blood build "$1.main" --dev -o build/through.exe > /dev/null
	cp engine/platform/vendor/sdl3/bin/SDL3.dll build/
	begin='step 5\ntap Enter\nstep 60\n'
	lost="${begin}down A\nstep 1500\nup A\nstep 1\n"
}

# Plays, loses, begins again and catches the first star, with the lines of a recording that lead to it.
plays() {
	stage runs/play Play "$begin"
	stage runs/end End "$lost"
	[ "$(number runs/end missed)" -eq 3 ] || wrong "the end comes with $(number runs/end missed) stars that fell past"
	stage runs/again Play "${lost}tap Enter\nstep 30\n"
	[ "$(number runs/again missed)" -eq 0 ] || wrong "Again does not begin anew"
	stage runs/caught Play "$begin$1"
	[ "$(number runs/caught caught)" -gt 0 ] && grep -q best "$saves" || wrong "a star was caught, and no best score is saved"
}

# Goes through every page with the keyboard, as somebody does who has the game for the first time.
through() {
	stage runs/title Title 'step 9\n'
	stage runs/settings Settings 'step 5\ntap ArrowDown\nstep 2\ntap Enter\nstep 9\n'
	stage runs/closed Title 'step 5\ntap ArrowDown\nstep 2\ntap Enter\nstep 9\ntap Escape\nstep 9\n'
	stage runs/quit Title 'step 5\ntap ArrowDown\nstep 2\ntap ArrowDown\nstep 2\ntap Enter\nstep 90\n'
	[ "$(number runs/quit frame)" -lt 30 ] || wrong "Quit on the title does not end the game"
	if [ -e "$saves" ]; then cat "$saves"; wrong "nobody has played, and something is saved"; fi
	stage runs/pause Pause "${begin}tap Escape\nstep 9\n"
	stage runs/wait Pause "${begin}tap Escape\nstep 99\n"
	[ "$(number runs/pause tick)" -eq "$(number runs/wait tick)" ] || wrong "the time goes on in a pause"
	stage runs/back Play "${begin}tap Escape\nstep 99\ntap Escape\nstep 30\n"
	[ "$(number runs/back tick)" -gt "$(number runs/wait tick)" ] || wrong "the time stands still after a pause"
	plays "$1"
	# Who leaves in the middle of a game keeps what was saved before.
	cp "$saves" runs/before.json
	leave='tap Escape\nstep 5\ntap ArrowUp\nstep 2\ntap Enter\nstep 9\n'
	stage runs/left Title "$begin$leave"
	stage runs/gone Title "$begin${leave}tap ArrowUp\nstep 2\ntap Enter\nstep 90\n"
	[ "$(number runs/gone frame)" -lt 130 ] || wrong "Quit after a game does not end the program"
	cmp "$saves" runs/before.json || wrong "Quit in the middle of a game changes what is saved"
	echo "check: a new game leads through all of its pages, and Quit saves nothing"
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
expect 2 "$sack" new stars --4d
expect 0 "$sack" new stars
expect 3 "$sack" new stars
cd stars
expect 0 "$sack" run --frames 60 --offscreen --dump first.json
expect 0 "$sack" run --frames 60 --offscreen --dump second.json
cmp first.json second.json
expect 0 "$sack" check
expect 2 "$sack" check --fast
expect 3 "$sack" check nowhere
ready stars
through 'down D\nstep 47\nup D\nstep 200\n'
# A recording is one file for every use: the switches, and the package `replay` in a test.
expect 0 "$sack" run --frames 90 --offscreen --seed 4 --record run.txt --dump recorded.json
expect 0 "$sack" run --offscreen --replay run.txt --dump replayed.json
cmp recorded.json replayed.json
head -1 run.txt | grep -q "^sack recording 1$"
expect 1 "$sack" run --offscreen --replay none.txt
# The time of a new game stands still behind its title, and play.txt presses Play. The tool writes that run down too.
expect 0 "$sack" run --offscreen --replay play.txt --record run.txt --dump played.json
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
    // It says which file came, and what was in it.
    let files: Map<str, Vec<u8>> = Map.new()
    provide { std.sys.Host } { files.insert(STAR.path.clone(), std.sys.Fs.read("assets/${STAR.path}")?) }
    let p: replay.Playback<World> = replay.open(sack.Recording.parse(RUN)?, files)?
    p.seek_frame(90)
    let far = p.cx.time.tick
    p.seek_frame(30)
    assert far == p.cx.time.tick + 60 && p.world.front.playing() && p.len() == 135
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
# Windows has a second, short name for a folder with a long one.
if command -v cygpath > /dev/null; then short=$(cygpath -d "$PWD" | tr '\\' /); for out in "$short" "$short/build" "$short/game"; do expect 2 "$sack" pack "$out"; done; fi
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

# One in 3D. It has the same pages, so only the game itself is played. tools/core/prove.py runs `sack check` on it.
cd "$tmp"
expect 0 "$sack" new --3d comets
cd comets
ready comets
plays 'down A\ndown W\nstep 5\nup A\nup W\nstep 200\n'
expect 0 "$sack" run --offscreen --debug --replay play.txt --png comets.png
if [ -n "${KEEP_PICTURES:-}" ]; then cp comets.png "$KEEP_PICTURES/"; fi
echo "check: a new game in 3D is played, lost, begun again and saved"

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
expect 0 "$sack" run --offscreen --debug --replay play.txt --png whole.png
grep -q "sack: " "$tmp/out.txt" && { cat "$tmp/out.txt"; echo "check: the game complains about a file"; exit 1; }
sed -i.old 's/score.caught == 0/score.caught == 1/' game/yard.blood
rm game/yard.blood.old
expect 0 "$sack" run --offscreen --debug --replay play.txt --png dark.png
rm assets/models/boat.glb
expect 0 "$sack" run --offscreen --debug --replay play.txt --png empty.png
grep -q "there is no .models/boat.glb. in the asset folder" "$tmp/out.txt"
for pair in "whole dark" "dark empty"; do
	set -- $pair
	if cmp -s "$1.png" "$2.png"; then echo "check: $1.png and $2.png are the same picture"; exit 1; fi
done
if [ -n "${KEEP_PICTURES:-}" ]; then cp whole.png dark.png empty.png "$KEEP_PICTURES/"; fi
echo "check: a new game shows a model, a lamp and a shadow"
# A picture for each second of the game. A run that is played again gives the same names and the same pictures.
expect 0 "$sack" run --offscreen --replay play.txt --record tour.txt --png tour.png --png-every 1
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
# `sack add gui` writes the packages into the manifest, and a new game gets a button in the two places that it
# names. The pointer on it changes the picture, and a click presses it.
cd "$tmp"
expect 0 "$sack" new buttons
cd buttons
expect 0 "$sack" add gui
test -f engine/screen/package.blood
for part in 'Dep { name: "gui" }' 'Dep { name: "screen" }'; do
	[ "$(grep -cF "$part" game/package.blood)" = 1 ] || { echo "check: \`sack add gui\` does not write $part into the manifest once"; exit 1; }
done
for part in 'enum Ask { Gift }' 'w.front.show<Ask>(mut cx, look)' 'pub ui: gui.Ui = gui.Ui.new()' 'w.ui.show(mut cx)' 'platform.play_with<World>("buttons", platform.DesktopOptions {}) { w => screen.show(w.ui) }'; do
	grep -qF "$part" "$tmp/out.txt" || { echo "check: \`sack add gui\` does not say $part"; exit 1; }
done
sed -i.old \
	-e 's|^    let _ = w.front.show<()>(mut cx, look) { mut v => \(v.text(.*)\) }$|    let asked = w.front.show<Ask>(mut cx, look) { mut v =>\n        \1\n        v.row(at: .Center) { mut v =>\n            v.image(sack.Image { path: "gift.png" }, .Px(48.0), .Px(48.0))\n            v.button("A gift", Ask.Gift)\n        }\n    }\n    for a in asked { match a { .Gift => w.score.caught += 100 } }|' \
	game/game.blood
rm game/game.blood.old
echo 'enum Ask { Gift }' >> game/game.blood
cp assets/star.png assets/gift.png
# Each run presses Play first, like play.txt.
begin='sack recording 1\nseed 1\nstep 5\ntap Enter\nstep 5\n'
printf "${begin}pointer 9 9\nstep 30\n" > away.txt
cp away.txt again.txt
printf "${begin}pointer 670 360\nstep 30\n" > over.txt
printf "${begin}pointer 670 360\nstep 9\ntap MouseLeft\nstep 21\n" > click.txt
printf "${begin}step 9\ntap Tab\nstep 3\ntap Enter\nstep 21\n" > enter.txt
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
