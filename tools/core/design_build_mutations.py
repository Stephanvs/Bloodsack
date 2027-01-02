#!/usr/bin/env python3
"""Prove structural editor tests notice five intentional faults; restore each source in finally.

Usage: python tools/core/design_build_mutations.py GENERATED_INSPECTOR
Run after design_build.py has prepared its retained fixture. No concurrent root tests.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    generated = Path(sys.argv[1]).resolve()
    cases = [
        ("starting-world guard", ROOT, "engine/sack/arrangement.blood", "if std.enc.base64_str(current, .Standard) != packet.before", "if false && std.enc.base64_str(current, .Standard) != packet.before", "engine/sack/inspection_tests.blood", "an arrangement is atomic"),
        ("physics retirement", ROOT, "engine/phys2/part.blood", "    forget_gone(mut p.space, mut p.owners)", "    // deliberately left the retired body alive", "engine/phys2/part_tests.blood", "an arrangement retires"),
        ("nearest turn ring", ROOT, "engine/inspect/placing.blood", "if d < distance { nearest = .Some((f.clone(), h, p)); distance = d }", "if nearest.is_none() { nearest = .Some((f.clone(), h, p)); distance = d }", "engine/inspect/placing_tests.blood", "three turn rings"),
        ("current added pose", generated, "engine/worlds/arranging_live.blood", "return author_added_body(live, member, live.changes, level)", "return .Ok(member.added.clone())", "engine/worlds/arranging_live_tests.blood", "duplicate of an unsaved"),
        ("automatic level adapter", ROOT, "tools/sack/placements_copy.blood", 'if traits.contains("sack.World") && traits.contains("worlds.Levels")', 'if false && traits.contains("sack.World") && traits.contains("worlds.Levels")', "tools/sack/placements_copy_tests.blood", "the inspector annotates level worlds"),
    ]
    for label, workspace, name, old, new, test, chosen in cases:
        if len(sys.argv) > 2 and label not in sys.argv[2:]:
            continue
        path = workspace / name
        original = path.read_bytes()
        text = original.decode("utf-8")
        if text.count(old) != 1:
            raise RuntimeError(f"{label}: expected exactly one mutation site")
        try:
            path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
            result = subprocess.run(["blood", "test", test, "-k", chosen], cwd=workspace, capture_output=True, text=True, encoding="utf-8")
        finally:
            path.write_bytes(original)
        output = result.stdout + result.stderr
        log = ROOT / ".scratch" / ("design-view-break-" + label.replace(" ", "-") + ".log")
        log.write_text(output, encoding="utf-8", newline="\n")
        if result.returncode == 0 or not re.search(r"failed=[1-9]", output) or re.search(r"refused=[1-9]", output):
            raise RuntimeError(f"{label}: the intended assertion did not fail; see {log}")
        print(f"PASS intentional break: {label}", flush=True)


if __name__ == "__main__":
    main()
