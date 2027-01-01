"""Prove focused tests reject well-typed faults. Each source is restored in a finally block.

Usage: python examples/matching/mutations.py [NAME ...]. No names lists the cases without running.
Run only when no other build/test is using this worktree. Saves logs in .scratch/matching-mutations.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "engine/anim/matching.blood"
TESTS = "engine/anim/matching_tests.blood"
FAULTS = {
    "bounds": ("if box_distance(node, query) > best.score { return }", "if box_distance(node, query) > 0 { return }", "bounded motion search"),
    "full-scan": ("if box_distance(node, query) > best.score { return }", "if false { return }", "bounded motion search"),
    "world": ("turn(place.rotation.conjugate(), on_plan(wanted))", "on_plan(wanted)", "wanted velocity"),
    "curve": ("if t.response <= 0.0", "if true", "wanted velocity"),
    "sharp": (" || sharp || a.player.ended()", " || a.player.ended()", "matching bakes ordinary"),
    "crowd": ("lane: entity.index() % 6", "lane: 0", "a crowd spreads"),
    "asset": (" ^ s.sources", "", "the saved motion set notices"),
    "inertia": ("fade: m.fade", "fade: 0.0", "contacts path and continuity"),
    "save": ("sack.restore(mut back, mut cx, bytes)?", "sack.restore(mut back, mut cx, bytes)?\n    back.matcher.edit(e) { mut m => m.tick = 0 }", "a matcher and inertial animator continue"),
    "cadence": ("System_for_follow(mut w, mut cx)", "System_for_follow(mut w, mut cx)\n        sack.each(mut w.matcher) { _, mut m => m.fade = cx.time.frame.to_f32() / 100.0 }", "render cadence does not affect"),
    "root-frame": ("turn(p.travel.rotation.conjugate(), p.pace.ahead)", "p.pace.ahead", "wanted velocity"),
}


def main():
    if len(sys.argv) == 1:
        print(" ".join(FAULTS))
        return
    logs = ROOT / ".scratch/matching-mutations"
    logs.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:]:
        path = ROOT / (TESTS if name == "save" else "examples/matching/matching.blood" if name == "cadence" else SOURCE)
        old, new, test = FAULTS[name]
        original = path.read_bytes()
        text = original.decode("utf-8")
        assert text.count(old) == 1, (name, "mutation target changed")
        broken = text.replace(old, new).encode("utf-8")
        try:
            path.write_bytes(broken)
            target = "examples/matching" if name in ("inertia", "cadence") else TESTS
            result = subprocess.run(["blood", "test", target, "-k", test, "--show-output"], cwd=ROOT, text=True, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            (logs / f"{name}.txt").write_text(result.stdout, encoding="utf-8")
        finally:
            assert path.read_bytes() == broken, "source changed concurrently; refusing to overwrite it"
            path.write_bytes(original)
        assert result.returncode != 0 and re.search(r"failed=[1-9]", result.stdout), (name, "fault survived or was refused instead of failing a test", result.stdout[-2000:])
        print(f"PASS {name}: executed test rejected planted fault", flush=True)


if __name__ == "__main__":
    main()
