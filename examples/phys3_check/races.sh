#!/bin/sh
# Usage: sh examples/phys3_check/races.sh [PACKAGE...]
#
# Runs every test with the tag `threads` under Blood's thread sanitizer, which reports two threads that use
# the same memory without waiting for each other. Without a name it takes `examples/phys3_check`.
#
# A run without a report proves nothing if the sanitizer is blind. So two controls come first, in a scratch
# workspace outside the repository. In both, all threads of the same pool count in one C variable:
#   - without a lock, which the sanitizer must report,
#   - with an atomic addition, which it must not report.
#
# Needs `blood` on PATH, and Clang with its sanitizer library (`libclang-rt-NN-dev` on Debian). Blood has no
# thread sanitizer on Windows. A test takes up to forty times as long as without it.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
pin=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' "$root/workspace.blood")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
[ "$#" -gt 0 ] || set -- examples/phys3_check

# Runs `blood test` under the sanitizer and leaves out what the linker says about the sanitizer's own files.
sanitized() { BLOOD_TEST_TIMEOUT_MS=${BLOOD_TEST_TIMEOUT_MS:-600000} blood test "$@" --tsan 2>&1 | grep -v 'conservatively ignores' || true; }

mkdir "$tmp/racer"
printf 'Workspace {\n    toolchain: "%s"\n    members: ["racer"]\n}\n' "$pin" > "$tmp/workspace.blood"
cat > "$tmp/racer/package.blood" <<'END'
/// Threads that count in one variable of C code, with and without a lock.
Package {
    name: "racer"
    version: "0.1.0"
    caps: [.Scheduler]
    deps: []
    ffi: Ffi { symbols: ["racer_bump", "racer_count"], common: Link { c_sources: ["racer.c"] } }
}
END
cat > "$tmp/racer/racer.c" <<'END'
static long total;
void racer_bump(void) { total += 1; }
void racer_count(void) { __atomic_fetch_add(&total, 1, __ATOMIC_RELAXED); }
END
cat > "$tmp/racer/racer_tests.blood" <<'END'
namespace racer

/// `shareable` is a promise that these are safe on many threads. `bump` breaks it.
shareable extern service Counter {
    fn bump() = "racer_bump"
    fn count() = "racer_count"
}

priv fn on_all_threads(locked: bool) needs { Counter, std.tasks.Tasks } {
    let xs: Vec<u64> = Vec.filled(256, 0)
    std.tasks.par_for_chunks_mut(mut xs.slice_mut(0, 256), 1) { i, mut x =>
        // Long enough that a second thread joins in, also on a busy computer.
        for _ in 0..20000 { if locked { Counter.count() } else { Counter.bump() } }
        x[0] = i
    }
}

test "unlocked" { provide { std.tasks.PoolTasks, Counter } { on_all_threads(false) } }
test "locked" { provide { std.tasks.PoolTasks, Counter } { on_all_threads(true) } }
END

out=$(cd "$tmp" && sanitized racer -k unlocked --exact)
case $out in
*'ThreadSanitizer: data race'*) echo "races: control: a count without a lock is reported" ;;
*)
	echo "races: control FAILED: the sanitizer did not report a count without a lock, so it would miss any race"
	printf '%s\n' "$out" | tail -8
	exit 1
	;;
esac
out=$(cd "$tmp" && sanitized racer -k locked --exact)
case $out in
*'ThreadSanitizer'* | *' failed=1 '* | *' executed=0 '*)
	echo "races: control FAILED: an atomic count is reported or did not run, so a report says nothing"
	printf '%s\n' "$out" | tail -8
	exit 1
	;;
*' passed=1 '*) echo "races: control: a count with an atomic addition is not" ;;
*)
	echo "races: control FAILED: no result"
	printf '%s\n' "$out" | tail -8
	exit 1
	;;
esac

cd "$root"
bad=0
for package in "$@"; do
	echo "races: tests of $package with the tag threads"
	out=$(sanitized "$package" --release --tag threads --slowest 3)
	races=$(printf '%s\n' "$out" | grep -c 'WARNING: ThreadSanitizer' || true)
	line=$(printf '%s\n' "$out" | grep 'picked=' | tail -1)
	case $line in
	'ok '*' executed=0 '* | '') echo "races: $package FAILED: no test ran"; printf '%s\n' "$out" | tail -8; bad=1 ;;
	'ok '*) echo "races: $package: $races races, $line" ;;
	*) echo "races: $package FAILED: $races races, $line"; printf '%s\n' "$out" | grep -A 24 'WARNING: ThreadSanitizer\|^  fail\|^refused' | head -60; bad=1 ;;
	esac
done
[ "$bad" -eq 0 ] && echo "races: ok"
exit "$bad"
