#!/bin/sh
# Usage: sh engine/net/refusals.sh
#
# Checks that the compiler refuses each case under engine/net/refusals/ and says what to write
# instead. A case is Blood code without a namespace. Its first line is `// expect: TEXT`, and the
# refusal must contain TEXT. All cases are checked in one run, each as a package of its own beside a
# copy of the engine, in a scratch workspace outside the repository. Needs `blood` on PATH.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
pin=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' "$root/workspace.blood")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/ws/engine" "$tmp/ws/cases"
cp -r "$root/engine/sack" "$here" "$tmp/ws/engine/"
cp "$root/package.lock" "$tmp/ws/"
printf 'Workspace {\n    toolchain: "%s"\n    members: ["engine/*", "cases/*"]\n}\n' "$pin" > "$tmp/ws/workspace.blood"
for case in "$here"/refusals/*.case; do
	name=$(basename "$case" .case)
	mkdir -p "$tmp/ws/cases/$name"
	printf 'Package {\n    name: "%s"\n    caps: []\n    deps: [Dep { name: "sack" }, Dep { name: "net" }, Dep { name: "math", source: .Blood }]\n}\n' "$name" > "$tmp/ws/cases/$name/package.blood"
	{ printf 'namespace %s\n\n' "$name"; cat "$case"; } > "$tmp/ws/cases/$name/$name.blood"
done

out=$(cd "$tmp/ws" && blood --db "$tmp/db" check --all-errors 2>&1) || true
status=0
for case in "$here"/refusals/*.case; do
	name=$(basename "$case" .case)
	want=$(sed -n '1s|^// expect: ||p' "$case")
	if ! printf '%s' "$out" | grep -F -- "cases/$name/" > /dev/null; then
		echo "refusals: $name is not refused, but the compiler must refuse it"
		status=1
	elif printf '%s' "$out" | grep -F -- "$want" > /dev/null; then
		echo "refusals: $name is refused as expected"
	else
		echo "refusals: $name is refused, but not with: $want"
		printf '%s\n' "$out" | grep -F -- "cases/$name/" | head -3
		status=1
	fi
done
if [ "$status" -eq 0 ]; then echo "refusals: ok"; fi
exit "$status"
