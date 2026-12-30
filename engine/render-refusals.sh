#!/bin/sh
# Usage: sh engine/render-refusals.sh
#
# Checks that the compiler refuses each case under engine/render-refusals/: misuse of the GPU contract and
# of the renderer. A case is one Blood file. Its first line is `// expect: TEXT`, and the refusal must
# contain TEXT. Each case becomes a package of its own in a scratch workspace beside copies of `sack`,
# `gpu` and `render`, so one run of the compiler checks them all. Needs `blood` on PATH.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
pin=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' "$root/workspace.blood")
ws=$(mktemp -d)
trap 'rm -rf "$ws"' EXIT
mkdir -p "$ws/engine" "$ws/cases"
for name in sack gpu render; do cp -r "$root/engine/$name" "$ws/engine/"; done
rm -f "$ws"/engine/*/*_tests.blood "$ws"/engine/*/*_bench.blood
cp "$root/package.lock" "$ws/"
printf 'Workspace {\n    toolchain: "%s"\n    members: ["engine/*", "cases/*"]\n}\n' "$pin" > "$ws/workspace.blood"
for case in "$here"/render-refusals/*.blood; do
	name=$(basename "$case" .blood)
	mkdir "$ws/cases/$name"
	sed "s/^namespace refusal\$/namespace refusal_$name/" "$case" > "$ws/cases/$name/$name.blood"
	printf 'Package {\n    name: "refusal_%s"\n    caps: []\n    deps: [Dep { name: "sack" }, Dep { name: "gpu" }, Dep { name: "render" }, Dep { name: "math", source: .Blood }]\n}\n' "$name" > "$ws/cases/$name/package.blood"
done
(cd "$ws" && blood --db "$ws/db" check --all-errors) > "$ws/out.txt" 2>&1 || true
status=0
for case in "$here"/render-refusals/*.blood; do
	name=$(basename "$case" .blood)
	want=$(sed -n '1s|^// expect: ||p' "$case")
	# A refusal is one line that names the file, so the text must stand on a line about this case.
	if [ -n "$want" ] && grep -F "cases/$name/$name.blood" "$ws/out.txt" | grep -qF -- "$want"; then
		echo "refusals: $name is refused as expected"
	else
		printf 'refusals: %s is not refused with: %s\n' "$name" "$want"
		grep -F "cases/$name/$name.blood" "$ws/out.txt" | head -3 || true
		status=1
	fi
done
if [ "$status" -eq 0 ]; then echo "refusals: ok"; else tail -3 "$ws/out.txt"; fi
exit "$status"
