#!/usr/bin/env python3
"""Plant isolated sculpting faults in a retained inspector fixture, restoring each source afterwards."""
import argparse
from pathlib import Path
import re
import subprocess

from design_save import ROOT, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generated", type=Path)
    parser.add_argument("--case", action="append", help="repeat only the named fault case")
    args = parser.parse_args()
    generated = args.generated.resolve()
    for package, name in (("worlds", "authored_terrain_tests.blood"), ("inspect", "sculpting_tests.blood")):
        write(generated / "engine" / package / name, (ROOT / "engine" / package / name).read_text(encoding="utf-8"))
    cases = [
        ("brush rounding", "worlds", "tenth", "worlds/authored_terrain.blood", [
            ('let rounded = authored_brush_height(t, x, z, height)', 'let rounded = height')]),
        ("changed base", "worlds", "compact authored", "worlds/authored_terrain.blood", [
            ('if base != t.authored[0].base || size != t.size.to_u64() || spacing != t.spacing {', 'if false {')]),
        ("runtime crater", "worlds", "a play crater", "worlds/authored_terrain.blood", [
            ('let conflict = authored_conflict(t, chosen); if !conflict.is_empty() { return conflict }', 'let conflict = ""; if !conflict.is_empty() { return conflict }')]),
        ("one Undo", "inspect", "sculpting a stopped", "inspect/sculpting.blood", [
            ('if std.mem.take(mut i.sculpting.drag) is .Some(d) && d.changed {', 'if std.mem.take(mut i.sculpting.drag) is .Some(d) && false {')]),
        ("external source conflict", "platform", "ground edits Create", "platform/level_files.blood", [
            ('if !std.bytes.eq(got.bytes, request.before) {', 'if false {'),
            (' || !std.bytes.eq(current.view_of(), request.before)', '')]),
    ]
    # Other repository-only editor fixtures refer to helpers/dependencies omitted by a normal game copy.
    # Retain exactly these three self-contained test files for this isolated mutation run.
    kept = {"authored_terrain_tests.blood", "sculpting_tests.blood", "level_files_tests.blood"}
    parked = []
    manifest_path = generated / "engine/inspect/package.blood"
    manifest = manifest_path.read_text(encoding="utf-8")
    try:
        write(manifest_path, manifest.replace("Package {", 'Package {\n    test_deps: [Dep { name: "worlds" }, Dep { name: "phys3" }]'))
        for path in (generated / "engine").rglob("*_tests.blood"):
            if path.name not in kept:
                target = path.with_suffix(".blood.disabled")
                path.rename(target)
                parked.append((target, path))
        for label, package, selected, relative, replacements in cases:
            if args.case and label not in args.case:
                continue
            path = generated / "engine" / relative
            original = path.read_text(encoding="utf-8")
            faulty = original
            for before, after in replacements:
                if faulty.count(before) != 1:
                    raise RuntimeError(f"{label}: expected exactly one injection point")
                faulty = faulty.replace(before, after)
            try:
                write(path, faulty)
                result = subprocess.run(["blood", "test", package, "-k", selected], cwd=generated, text=True, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                if not re.search(r"failed=[1-9]", result.stdout) or re.search(r"refused=[1-9]", result.stdout):
                    raise RuntimeError(f"{label}: fault was not caught by an executed assertion\n{result.stdout}")
                print(f"PASS caught deliberate {label} fault", flush=True)
            finally:
                write(path, original)
    finally:
        write(manifest_path, manifest)
        for source, target in reversed(parked):
            source.rename(target)


if __name__ == "__main__":
    main()
