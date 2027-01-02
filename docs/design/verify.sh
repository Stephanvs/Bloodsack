#!/bin/sh
# Usage: docs/design/verify.sh [--write | --part NAME]
# Parts: docs, root, sketches, refusals, tools, starts, platform. CI also uses tools-check,
# proof-NAME, authoring-live, authoring-build, refusals-core-0 through refusals-core-5, refusals-net and refusals-render.
# With no option all parts run.
#
# Checks that code quoted through include markers in docs/design/*.md and
# docs/design/sketches/*.md still matches its source, and that the lists of public types and functions match every
# engine package and sketch (docs/api.py). Then it runs `blood check`
# and `blood test` at the repository root and in every sketch workspace. It runs
# engine/refusals.sh, engine/net/refusals.sh and engine/render-refusals.sh, and `blood check` in every
# fixture under sketches/refusals, where the compiler must refuse with the text in expect.txt. It runs the
# programs of docs/guide.md, and `sack check` on every package, which proves that the games depend on their
# input only, finds systems that no hook calls, and engine functions that read a clock. tools/core/prove.py
# checks that it finds what it should, and that `sack profile` measures right and changes nothing.
# tools/core/starts.py starts every game under examples/.
# It checks that the compiled shaders of every package were made from the shaders beside them.
# It also checks that every sketch workspace pins the same compiler as the root.
# -h prints this text. With --write it rewrites the quoted code and the API listings from the sources.
# Needs `blood`, `python3` and Node 24 or newer on PATH.
#
# A quoted block looks like this in a document:
#
#   <!-- include: examples/swarm/swarm.blood item="fn chase" -->
#   ...generated fenced block...
#   <!-- /include -->
#
# Without `item` the whole file is quoted. With `item` the quote starts at the first
# line that begins with that text, after any indentation and an optional `pub ` or
# `priv `, and ends at the next `}` on the same indentation. The quote is shown without
# that indentation. Write item='...' when the text contains a double quote.
# Fenced code without an include marker is not checked.
set -eu

root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
	sed -n '2,/^set -eu/p' "$0" | sed '/^set -eu/d; s/^# \{0,1\}//'
	exit 0
fi

mode=check
part=all
if [ "${1:-}" = "--write" ]; then
	mode=write
elif [ "${1:-}" = "--part" ] && [ "$#" -eq 2 ]; then
	part=$2
elif [ "$#" -ne 0 ]; then
	echo "verify: use --write or --part docs|root|sketches|refusals|tools|starts" >&2
	exit 2
fi
case "$part" in
	all|docs|root|root-[0-3]|sketches|refusals|tools|starts|platform|tools-check|authoring-live|authoring-build|refusals-core-[0-5]|refusals-net|refusals-render) ;;
	proof-planted|proof-new_game|proof-in_3d|proof-pictures|proof-second_game|proof-player|proof-split_game|proof-manifests|proof-newcomer|proof-profiler|proof-inspector) ;;
	*) echo "verify: unknown part: $part" >&2; exit 2 ;;
esac
selected() { [ "$part" = all ] || [ "$part" = "$1" ]; }

expand() {
	awk '
	function complain(message) {
		printf "verify: %s: %s\n", FILENAME, message > "/dev/stderr"
		broken = 1
	}
	function starts_item(line, item,    body) {
		body = line
		sub(/^[ \t]+/, "", body)
		sub(/^(pub|priv) /, "", body)
		return index(body, item) == 1
	}
	function quote(path, item,    line, on, found, indent, n, got) {
		print "```blood"
		on = (item == "")
		found = 0
		indent = ""
		while ((got = (getline line < path)) > 0) {
			sub(/\r$/, "", line)
			if (item == "") { found = 1; print line; continue }
			if (!on && starts_item(line, item)) {
				on = 1
				found = 1
				match(line, /^[ \t]*/)
				indent = substr(line, 1, RLENGTH)
				n = length(indent)
				print substr(line, n + 1)
				if (line ~ /}$/ && line !~ /{$/) break
				continue
			}
			if (on) {
				print (substr(line, 1, n) == indent ? substr(line, n + 1) : line)
				if (line == indent "}") break
			}
		}
		close(path)
		print "```"
		if (got < 0) complain("cannot read " path)
		else if (!found) complain("no item \"" item "\" in " path)
	}
	/^<!-- include: / {
		if (skipping) complain("an include opens before the previous one closes")
		print
		path = $3
		item = ""
		if (match($0, /item="[^"]*"/)) item = substr($0, RSTART + 6, RLENGTH - 7)
		else if (match($0, /item=\047[^\047]*\047/)) item = substr($0, RSTART + 6, RLENGTH - 7)
		quote(path, item)
		skipping = 1
		next
	}
	/^<!-- \/include -->[ \t]*$/ {
		skipping = 0
		print "<!-- /include -->"
		next
	}
	!skipping { print }
	END {
		if (skipping) complain("an include is never closed")
		if (broken) exit 2
	}
	' "$1"
}

refresh() {
	if [ "$mode" = write ]; then
		cat "$1" > "$2"
	elif ! cmp -s "$1" "$2"; then
		echo "verify: $2 is stale (run docs/design/verify.sh --write)"
		status=1
	fi
}

status=0
if selected docs; then
python3 .github/scripts/test_ci.py || status=1
python3 .github/scripts/check_sources.py || status=1
python3 docs/design/layer_state.py || status=1
python3 docs/design/layer_edges_test.py || status=1
python3 docs/design/layer_edges.py || status=1
python3 docs/design/pass_owners_test.py || status=1
python3 docs/design/pass_owners.py || status=1
python3 docs/design/float_dots.py || status=1
python3 tools/web/layer_inventory_test.py || status=1
# These are Node-only host/runtime tests; they need no browser, display or card.
node --test --test-concurrency=2 tools/web/*.test.mjs || status=1
tmp=$(mktemp)

pin=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' workspace.blood)
for ws in docs/design/sketches/*/workspace.blood docs/design/sketches/refusals/*/workspace.blood; do
	other=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' "$ws")
	if [ "$other" != "$pin" ]; then
		echo "verify: $ws pins toolchain \"$other\", but the root pins \"$pin\""
		status=1
	fi
done

if [ "$mode" = write ]; then
	python3 docs/api.py || status=1
else
	python3 docs/api.py --check || status=1
fi

for doc in docs/design/*.md docs/design/sketches/*.md; do
	if [ -f "$doc" ]; then
		expand "$doc" > "$tmp"
		refresh "$tmp" "$doc"
	fi
done
rm -f "$tmp"
fi

# The rest is a list of jobs that do not depend on each other. They run in groups, so that no more than
# three heavy commands work at once. Each job writes to a file of its own, which is shown when its group
# is done.
jobs=$(mktemp -d)
trap 'rm -rf "$jobs"' EXIT

# Starts `$2...` as the job `$1`.
start() {
	name=$1
	shift
	{ if "$@" > "$jobs/$name.out" 2>&1; then touch "$jobs/$name.ok"; fi; } &
}

# Waits for every started job, shows what each said, and notes the ones that failed.
finish() {
	wait
	for name in "$@"; do
		echo "verify: $name"
		cat "$jobs/$name.out"
		if [ ! -e "$jobs/$name.ok" ]; then
			echo "verify: $name failed"
			status=1
		fi
	done
}

check_root() {
	blood check || return 1
	case "$(uname -s)" in
		Linux) python3 docs/design/test_coverage.py linux ${1:+"$1"} ;;
		*) blood test ;;
	esac
}

check_sketches() {
	for ws in docs/design/sketches/*/; do
		if [ -f "${ws}workspace.blood" ]; then
			echo "verify: blood check and blood test in $ws"
			(cd "$ws" && blood check && blood test) || return 1
		fi
	done
}

check_fixtures() {
	bad=0
	for fixture in docs/design/sketches/refusals/*/; do
		want=$(cat "${fixture}expect.txt")
		if out=$(cd "$fixture" && blood check 2>&1); then
			echo "verify: $fixture passed blood check, but the compiler must refuse it"
			bad=1
		elif printf '%s' "$out" | grep -qF -- "$want"; then
			echo "verify: $fixture is refused as expected"
		else
			echo "verify: $fixture is refused, but not with: $want"
			bad=1
		fi
	done
	return "$bad"
}

if selected root; then
	start root check_root
	finish root
elif [ "${part#root-}" != "$part" ]; then
	start root check_root "${part#root-}"
	finish root
fi
if selected sketches; then
	start sketches check_sketches
	start fixtures check_fixtures
	finish sketches fixtures
fi

# These use three lanes of their own.
if selected refusals; then
start refusals sh engine/refusals.sh
finish refusals
elif [ "${part#refusals-core-}" != "$part" ]; then
	shard=${part#refusals-core-}
	set --
	i=0
	for case in engine/refusals/*.blood; do
		if [ $((i % 6)) -eq "$shard" ]; then set -- "$@" "$(basename "$case" .blood)"; fi
		i=$((i + 1))
	done
	start refusals sh engine/refusals.sh "$@"
	finish refusals
fi
if selected refusals || [ "$part" = refusals-net ]; then
start net-refusals sh engine/net/refusals.sh
finish net-refusals
fi
if selected refusals || [ "$part" = refusals-render ]; then
start render-refusals sh engine/render-refusals.sh
finish render-refusals
fi
if selected docs; then
start shaders blood run tools/shaders/shaders.blood -- check
finish shaders
start guide python3 docs/guide.py
finish guide
fi

# `sack check` reads what the tests above have compiled, and proves itself in workspaces of its own.
if selected tools || [ "$part" = tools-check ] || [ "${part#proof-}" != "$part" ] || [ "$part" = authoring-live ] || [ "$part" = authoring-build ]; then
start sack blood build sack_tool.main --dev -o "$jobs/sack.exe"
finish sack
if selected tools || [ "$part" = tools-check ]; then
packages=$(python3 docs/design/test_coverage.py tools-packages)
# shellcheck disable=SC2086  # One word for each folder.
start sack-check "$jobs/sack.exe" check --quick $packages
finish sack-check
fi
if selected tools; then
start frame-migration python3 tools/sack/frame_layers.py "$jobs/sack.exe"
finish frame-migration
start sack-proof python3 tools/core/prove.py "$jobs/sack.exe"
finish sack-proof
elif [ "${part#proof-}" != "$part" ]; then
start sack-proof python3 tools/core/prove.py "$jobs/sack.exe" "${part#proof-}"
finish sack-proof
if [ "$part" = proof-inspector ]; then
start frame-migration python3 tools/sack/frame_layers.py "$jobs/sack.exe"
finish frame-migration
fi
fi
if selected tools || [ "$part" = authoring-live ]; then
start authoring-live python3 tools/core/design_live.py "$jobs/sack.exe" --bootstrap-dev
finish authoring-live
fi
if selected tools || [ "$part" = authoring-build ]; then
start authoring-build python3 tools/core/design_build.py "$jobs/sack.exe" --bootstrap-dev
finish authoring-build
fi
fi
if selected starts; then
start starts-proof python3 tools/core/starts.py --prove
finish starts-proof
start starts python3 tools/core/starts.py
finish starts
fi

if selected platform && [ "$(uname -s)" = Linux ]; then
	if [ -f engine/platform/vendor/sdl3/linux-static/lib/libSDL3.a ] && [ -n "${DISPLAY:-}" ]; then
		export XDG_DATA_HOME="$jobs/data"
		mkdir -p "$XDG_DATA_HOME"
		start platform python3 docs/design/test_coverage.py linux-native
		finish platform
		start platform-games python3 tools/platform/games.py "$jobs/pictures" --window
		finish platform-games
	elif [ "$part" = platform ]; then
		echo 'verify: platform needs build-sdl.sh and an X11 display (xvfb-run is enough)' >&2
		status=1
	else
		echo 'verify: Linux SDL checks need build-sdl.sh and an X11 display; the portable root lane names the omitted tests'
	fi
fi

if [ "$status" -eq 0 ]; then
	echo "verify: ok"
fi
exit "$status"
