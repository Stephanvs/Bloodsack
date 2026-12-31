"""Prove the cache tests reject faults: python examples/far_check/faults.py [1 6 7 13]. Restores the source after each run."""
import pathlib
import re
import subprocess
import sys

SOURCE = pathlib.Path("engine/render/far.blood")
FAULTS = {
    1: ("const FAR_STEP: f32 = 0.2", "const FAR_STEP: f32 = 0.5", "no camera and no far map"),
    6: ("                if w.far.things[id].inside[0] || w.far.things[id].inside[1] { w.far.news = true }\n", "", "a house that is torn down"),
    7: ("(inside && gone > texel * FAR_AGAIN)", "false", "a house that is torn down"),
    13: ("let cut = !views.any({ v => v.steady })", "let cut = views.any({ v => !v.steady })", "a small map in the corner"),
}

def main():
    missed = 0
    for number in map(int, sys.argv[1:] or FAULTS):
        old, new, test = FAULTS[number]
        kept = SOURCE.read_bytes()
        source = kept.decode().replace("\r\n", "\n")
        assert source.count(old) == 1, (number, "fault does not fit the source")
        try:
            SOURCE.write_text(source.replace(old, new), newline="\n")
            run = subprocess.run(["blood", "test", "engine/render/far_tests.blood", "-k", test], capture_output=True, text=True)
            output = run.stdout + run.stderr
            noticed = re.search(r"failed=[1-9]\d*", output) is not None and "refused=0" in output
            print(f"fault {number}: {'NOTICED' if noticed else 'MISSED OR REFUSED'}", flush=True)
            if not noticed:
                print(output[-1500:], flush=True)
                missed += 1
        finally:
            SOURCE.write_bytes(kept)
    return bool(missed)

if __name__ == "__main__":
    sys.exit(main())
