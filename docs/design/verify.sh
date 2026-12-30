#!/bin/sh
# Usage: docs/design/verify.sh [--write]
#
# Checks that code quoted through include markers in docs/design/*.md and
# docs/design/sketches/*.md still matches its source, that docs/api.md matches
# engine/sack, and that each api-NAME.md matches its sketch. Then it runs `blood check`
# and `blood test` at the repository root and in every sketch workspace. It runs
# engine/refusals.sh, engine/net/refusals.sh and engine/render-refusals.sh, and `blood check` in every
# fixture under sketches/refusals, where the compiler must refuse with the text in expect.txt. It runs the
# programs of docs/guide.md, tools/core/pure.py, which proves that the example games depend on their
# input only, tools/core/systems.py, which finds systems that no hook calls, and tools/core/starts.py,
# which starts every game under examples/.
# It checks that the compiled shaders of every package were made from the shaders beside them.
# It also checks that every sketch workspace pins the same compiler as the root.
# -h prints this text. With --write it rewrites the quoted code and the API listings from the sources.
# Needs `blood` and `python3` on PATH.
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
if [ "${1:-}" = "--write" ]; then
	mode=write
fi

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
tmp=$(mktemp)

pin=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' workspace.blood)
for ws in docs/design/sketches/*/workspace.blood docs/design/sketches/refusals/*/workspace.blood; do
	other=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' "$ws")
	if [ "$other" != "$pin" ]; then
		echo "verify: $ws pins toolchain \"$other\", but the root pins \"$pin\""
		status=1
	fi
done

python3 docs/design/gen_api.py engine/sack "$tmp"
refresh "$tmp" docs/api.md

for engine in docs/design/sketches/*/engine; do
	name=$(basename "$(dirname "$engine")")
	python3 docs/design/gen_api.py "$engine" "$tmp"
	refresh "$tmp" "docs/design/api-$name.md"
done

for doc in docs/design/*.md docs/design/sketches/*.md; do
	if [ -f "$doc" ]; then
		expand "$doc" > "$tmp"
		refresh "$tmp" "$doc"
	fi
done
rm -f "$tmp"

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

check_root() { blood check && blood test; }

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

start root check_root
start sketches check_sketches
start fixtures check_fixtures
finish root sketches fixtures

# These use three lanes of their own.
start refusals sh engine/refusals.sh
finish refusals
start net-refusals sh engine/net/refusals.sh
finish net-refusals
start render-refusals sh engine/render-refusals.sh
finish render-refusals
start shaders blood run tools/shaders/shaders.blood -- check
finish shaders
start guide python3 docs/guide.py
finish guide

# The purity check reads what the tests above have compiled. Each `--prove` works in a workspace of its own.
start pure python3 tools/core/pure.py
start pure-proof python3 tools/core/pure.py --prove
start starts-proof python3 tools/core/starts.py --prove
finish pure pure-proof starts-proof
start systems python3 tools/core/systems.py
start systems-proof python3 tools/core/systems.py --prove
start starts python3 tools/core/starts.py
finish systems systems-proof starts

if [ "$status" -eq 0 ]; then
	echo "verify: ok"
fi
exit "$status"
