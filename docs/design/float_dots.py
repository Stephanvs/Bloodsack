#!/usr/bin/env python3
"""Guard solver and shader-facing f32 dots; --write checks migrated receiver types."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DOT = re.compile(rb"(?<!math\.Quat)(?<!Piece)\.dot\s*\(")
WIDE_DOT = re.compile(rb"\.dot(?:32)?\s*\(")
FUNCTION = re.compile(rb"(?ms)^((?:(?:pub|priv) )?fn ([\w.]+)[^\n]*\{[^\n]*\n.*?^\})")
WIDE_FUNCTIONS = {
    "hull.blood": {b"facet", b"hull_within", b"first_facets", b"add_point", b"merge_facets", b"facet_size", b"bulk_of"},
    "gjk_tests.blood": {b"point_triangle", b"point_segment", b"distance_by_trying_all"},
}
FIXED_FILES = {"clusters": {"view.blood"}, "vgeo": {"camera.blood"}, "fx": {"bed.blood", "sight.blood"}, "vfx": {"view.blood", "check.blood"}}


def explicit_wide(path, source):
    if path.name == "wide.blood":
        return source.replace(b"fn D3.dot(", b"fn D3.dot64(").replace(b"fn D3.dot32(", b"fn D3.dot64(")
    def replace_function(match):
        name = match[2]
        wide = path.name == "gjk.blood" and name != b"furthest"
        wide = wide or name in WIDE_FUNCTIONS.get(path.name, set())
        return WIDE_DOT.sub(b".dot64(", match[0]) if wide else match[0]
    return FUNCTION.sub(replace_function, source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--package", action="append", choices=["phys3", "phys2", "soft", "clusters", "vgeo", "fx", "vfx"], help="default: the solvers and shader-facing geometry and effect modules")
    parser.add_argument("--blood", default=os.environ.get("BLOOD", "blood"))
    parser.add_argument("--db", help="optional absolute path to this checkout's private store")
    args = parser.parse_args()
    packages = args.package or ["phys3", "phys2", "soft", "clusters", "vgeo", "fx", "vfx"]
    originals = {}
    replacements = {}
    count = 0
    paths = [p for name in packages for p in (ROOT / "engine" / name).glob("*.blood") if name not in FIXED_FILES or p.name in FIXED_FILES[name]]
    for path in sorted(paths):
        source = path.read_bytes()
        # This existing approximate rotation comparison has a Quat receiver,
        # confirmed by the compiler. Spell that type explicitly before migrating.
        changed = explicit_wide(path, source) if path.parent.name == "phys3" else source
        if path.parent.name == "phys3" and path.name == "between_tests.blood":
            changed = changed.replace(b"turn.dot(x.rotation)", b"math.Quat.dot(turn, x.rotation)")
        if path.parent.name == "soft":
            if path.name == "step.blood":
                changed = changed.replace(b"from.rotation.dot(to.rotation)", b"math.Quat.dot(from.rotation, to.rotation)")
            if path.name == "make.blood":
                changed = changed.replace(b"p.dot(", b"Piece.dot(mut p, ")
        matches = list(DOT.finditer(changed))
        if matches or source != changed:
            originals[path] = source
            replacements[path] = DOT.sub(b".dot32(", changed)
            count += len(matches)
            if not args.write:
                for match in matches:
                    line = source.count(b"\n", 0, match.start()) + 1
                    print(f"{path.relative_to(ROOT).as_posix()}:{line}: use this package's f32 dot32", file=sys.stderr)
    if not originals:
        print("engine math: all guarded dot calls preserve their written precision")
        return 0
    if not args.write:
        return 1
    command = [args.blood]
    if args.db:
        command += ["--db", args.db]
    command += ["check"] + [f"engine/{name}" for name in packages]
    # Dot32 has Vec3 receivers in phys3/soft/clusters/vgeo/fx/vfx, Vec2 in phys2, and soft's existing
    # f32 Vecs implementation. Dot64 exists only for D3. The package check proves
    # these classifications and restores edits on an unexpected receiver.
    passed = False
    try:
        for path, source in replacements.items():
            path.write_bytes(source)
        result = subprocess.run(command, cwd=ROOT, check=False)
        passed = result.returncode == 0
    finally:
        if not passed:
            for path, source in originals.items():
                path.write_bytes(source)
    if not passed:
        print("engine math: receiver check failed; restored every source byte", file=sys.stderr)
        return 1
    print(f"engine math: migrated {count} calls in {len(originals)} files; receiver check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
