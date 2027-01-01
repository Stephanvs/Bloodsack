"""Collect actual poses, paired quality and repeated CPU times from a release matching.cli executable.

Usage from the repository root: python examples/matching/prove.py .scratch/matching.exe
Requires Pillow. Writes the published evidence under docs/design/motion-matching and raw poses under
.scratch/matching-proof. No window, sound, network, GPU measurement or cleanup.
"""
import csv
import io
import json
import pathlib
import statistics
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/design/motion-matching"
SCRATCH = ROOT / ".scratch/matching-proof"
PARENTS = [None, 0, 1, 2, 3, 2, 5, 6, 7, 2, 9, 10, 11, 0, 13, 14, 15, 0, 17, 18, 19, 0, 21, 22, 23]


def run(exe, mode):
    return subprocess.check_output([str(exe), mode], cwd=ROOT, text=True, encoding="utf-8")


def strip(rows):
    image = Image.new("RGB", (1440, 820), "#111b24")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=17)
    small = ImageFont.load_default(size=14)
    draw.text((25, 16), "MOTION MATCHING  /  generated stand-in clips  /  actual evaluated poses at 60 fixed steps/s", font=font, fill="#eff5f5")
    groups = [
        ("START", [24, 30, 36, 42, 54, 78]),
        ("SHARP TURN", [204, 210, 216, 222, 234, 258]),
        ("STOP", [294, 300, 306, 312, 324, 348]),
    ]
    for row_index, (title, ticks) in enumerate(groups):
        top = 60 + row_index * 240
        draw.text((25, top), title, font=font, fill="#71d2db")
        for column, tick in enumerate(ticks):
            data = [float(x) for x in rows[tick]]
            actual_x, actual_z = data[1:3]
            joints = [data[7 + j * 3:10 + j * 3] for j in range(25)]
            left = 20 + column * 235

            def project(p):
                x, y, z = p[0] - actual_x, p[1], p[2] - actual_z
                return (left + 110 + (0.82 * x - 0.57 * z) * 112,
                        top + 195 - y * 112 + (0.28 * x + 0.40 * z) * 30)

            draw.rounded_rectangle((left, top + 28, left + 222, top + 216), 7, fill="#192935")
            for grid in range(-4, 5):
                z = actual_z + grid * 0.2
                draw.line([project((actual_x - 0.8, 0, z)), project((actual_x + 0.8, 0, z))], fill="#2a404b")
            # The picture is root-centred, with the same world axes and scale in every panel.
            for j, parent in enumerate(PARENTS):
                if parent is None:
                    continue
                color = "#d8e6e9" if j < 13 else ("#64cad4" if j < 17 else "#f2b980")
                draw.line([project(joints[parent]), project(joints[j])], fill=color, width=5)
            for j in [0, 4, 14, 15, 18, 19]:
                x, y = project(joints[j])
                radius = 7 if j == 4 else 3
                draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill="#f1f5ee")
            for side, ankle in [(0, 15), (1, 19)]:
                if data[5 + side]:
                    p = joints[ankle]
                    x, y = project((p[0], 0, p[2]))
                    draw.ellipse((x - 8, y - 3, x + 8, y + 3), outline="#9bea88", width=2)
            draw.text((left + 9, top + 35), f"step {tick}   {tick / 60:.2f} s", font=small, fill="#b2c5cf")
        draw.text((25, top + 221), "Green rings: held contacts. Camera follows root; world axes and scale stay fixed.", font=small, fill="#92a9b5")
    draw.text((25, 794), "No captured motions, rendered meshes or imported footage. Reproduce with examples/matching/prove.py.", font=small, fill="#92a9b5")
    image.save(OUT / "strip.png")


def main():
    exe = pathlib.Path(sys.argv[1]).resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    quality = run(exe, "quality")
    speed = run(exe, "speed")
    poses = run(exe, "poses")
    (OUT / "quality.csv").write_text(quality, encoding="utf-8")
    (OUT / "speed.csv").write_text(speed, encoding="utf-8")
    (SCRATCH / "poses.csv").write_text(poses, encoding="utf-8")
    records = {r["mode"]: r for r in csv.DictReader(io.StringIO(quality.split("\n", 1)[1]))}
    number = lambda mode, key: float(records[mode][key])
    good = "matching_Fault.None"
    assert number(good, "slide_max_mm") < 0.05
    assert number("matching_Fault.Unlocked", "slide_mean_mm") > number(good, "slide_mean_mm") + 1
    assert number(good, "path_max_mm") < 500
    assert number("matching_Fault.WrongPath", "path_mean_mm") > 4 * number(good, "path_mean_mm")
    assert number("matching_Fault.Cut", "joint_step_max_mm") > 2 * number(good, "joint_step_max_mm")
    strip(list(csv.reader(io.StringIO(poses))))
    timing = list(csv.DictReader(io.StringIO(speed)))
    medians = {n: statistics.median(float(r["median_us"]) for r in timing if r["count"] == n) for n in ("1", "100")}
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    (OUT / "method.json").write_text(json.dumps({
        "source_commit": sha, "compiler": "0.0.27", "quality_fixed_steps": 480,
        "timing_rounds": 5, "warm_steps_per_round": 120, "measured_steps_per_round": 180,
        "order": "1 then 100 characters in each round", "timing_median_us": medians,
        "timing_scope": "selector, inertial animation, root travel, foot locking and skin matrices; one CPU thread; no drawing",
    }, indent=2) + "\n", encoding="utf-8")
    print(f"PASS contacts/path/continuity faults; 1 character {medians['1']:.2f} us, 100 characters {medians['100']:.2f} us; strip saved")


if __name__ == "__main__":
    main()
