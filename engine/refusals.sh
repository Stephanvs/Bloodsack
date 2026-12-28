#!/bin/sh
# Usage: sh engine/refusals.sh
#
# Checks that the compiler refuses each case under engine/refusals/. A case is one Blood file. Its
# first line is `// expect: TEXT`, and the refusal must contain TEXT. Each case is checked as a
# package named `refusal` beside a copy of `engine/sack`, in a scratch workspace outside the
# repository. Needs `blood` on PATH. `docs/design/verify.sh` runs this script.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
pin=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' "$root/workspace.blood")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

status=0
for case in "$here"/refusals/*.blood; do
	name=$(basename "$case" .blood)
	want=$(sed -n '1s|^// expect: ||p' "$case")
	ws="$tmp/$name"
	mkdir -p "$ws/case"
	cp -r "$here/sack" "$ws/engine"
	cp "$root/package.lock" "$ws/"
	printf 'Workspace {\n    toolchain: "%s"\n    members: ["engine", "case"]\n}\n' "$pin" > "$ws/workspace.blood"
	printf 'Package {\n    name: "refusal"\n    caps: []\n    deps: [Dep { name: "sack" }, Dep { name: "math", source: .Blood }]\n}\n' > "$ws/case/package.blood"
	cp "$case" "$ws/case/case.blood"
	if out=$(cd "$ws" && blood check 2>&1); then
		echo "refusals: $name passed blood check, but the compiler must refuse it"
		status=1
	elif printf '%s' "$out" | grep -qF -- "$want"; then
		echo "refusals: $name is refused as expected"
	else
		echo "refusals: $name is refused, but not with: $want"
		printf '%s\n' "$out" | head -5
		status=1
	fi
done

if [ "$status" -eq 0 ]; then
	echo "refusals: ok"
fi
exit "$status"
