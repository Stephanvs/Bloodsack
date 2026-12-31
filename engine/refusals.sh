#!/bin/sh
# Usage: sh engine/refusals.sh [NAME...]
#
# Checks that the compiler refuses each case under engine/refusals/. A case is one Blood file. Its
# first line is `// expect: TEXT`, and the refusal must contain TEXT. Each case is checked as a
# package named `refusal` beside a copy of `engine/sack`, in a scratch workspace outside the
# repository. The package has no capabilities, unless the second line is `// caps: [.Scheduler]`. A file
# `NAME.far` beside a case is the source of a second package, `far`. Needs `blood` on PATH. `docs/design/verify.sh` runs this script. With names it checks
# only those cases, such as `sh engine/refusals.sh part_in_a_part`.
#
# It works in three lanes side by side, or in as many as JOBS says. A lane keeps its workspace and
# swaps the case, so the compiler checks the engine once per lane.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
pin=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' "$root/workspace.blood")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

if [ "$#" -eq 0 ]; then
	for case in "$here"/refusals/*.blood; do
		set -- "$@" "$(basename "$case" .blood)"
	done
fi
jobs=${JOBS:-3}

# Prints the verdict on one case. Leaves NAME.ok behind when the compiler refused it as expected.
check_case() {
	name=$1
	ws=$2
	case="$here/refusals/$name.blood"
	want=$(sed -n '1s|^// expect: ||p' "$case")
	caps=$(sed -n '2s|^// caps: ||p' "$case")
	extras=$(sed -n 's|^// engine: ||p' "$case")
	printf 'Package {\n    name: "refusal"\n    caps: %s\n    deps: [Dep { name: "sack" }, Dep { name: "math", source: .Blood }]\n}\n' "${caps:-[]}" > "$ws/case/package.blood"
	# A case of an optional package lists its local, capability-free dependencies on one line.
	for extra in $extras; do
		case "$extra" in *[!a-z0-9_]*) echo "refusals: invalid engine package $extra"; return ;; esac
		mkdir -p "$ws/extra/$extra"
		cp -r "$here/$extra/." "$ws/extra/$extra/"
		sed -i "s/deps: \[/deps: [Dep { name: \"$extra\" }, /" "$ws/case/package.blood"
	done
	cp "$case" "$ws/case/case.blood"
	# A case may bring a second package, `far`, in a file beside it.
	if [ -e "$here/refusals/$name.far" ]; then
		cp "$here/refusals/$name.far" "$ws/far/far.blood"
		sed -i 's/deps: \[/deps: [Dep { name: "far" }, /' "$ws/case/package.blood"
	else
		echo 'namespace far' > "$ws/far/far.blood"
	fi
	if out=$(cd "$ws" && blood check 2>&1); then
		echo "refusals: $name passed blood check, but the compiler must refuse it"
	elif [ -n "$want" ] && printf '%s' "$out" | grep -qF -- "$want"; then
		echo "refusals: $name is refused as expected"
		touch "$tmp/$name.ok"
	else
		printf 'refusals: %s is refused, but not with: %s\n%s\n' "$name" "$want" "$(printf '%s\n' "$out" | head -5)"
	fi
}

# Checks every case whose place in the list belongs to this lane.
run_lane() {
	lane=$1
	shift
	ws="$tmp/lane$lane"
	mkdir -p "$ws/case" "$ws/far"
	printf 'Package {\n    name: "far"\n    caps: []\n    deps: [Dep { name: "sack" }]\n}\n' > "$ws/far/package.blood"
	cp -r "$here/sack" "$ws/engine"
	cp "$root/package.lock" "$ws/"
	printf 'Workspace {\n    toolchain: "%s"\n    members: ["engine", "case", "far", "extra/*"]\n}\n' "$pin" > "$ws/workspace.blood"
	at=0
	for name in "$@"; do
		if [ $((at % jobs)) -eq "$lane" ]; then
			check_case "$name" "$ws"
		fi
		at=$((at + 1))
	done
}

lane=0
while [ "$lane" -lt "$jobs" ]; do
	run_lane "$lane" "$@" &
	lane=$((lane + 1))
done
wait

# A case without a verdict counts as failed, also when its lane stopped early.
status=0
for name in "$@"; do
	if [ ! -e "$tmp/$name.ok" ]; then
		echo "refusals: $name failed"
		status=1
	fi
done
if [ "$status" -eq 0 ]; then
	echo "refusals: ok"
fi
exit "$status"
