"""Build archived engine revisions, then alternate 30 pairs of isolated release samples.

Run with Blood 0.0.30 and its native C compiler on PATH. No driver or GPU is used.
The before revision uses explicit hand_over; after uses automatic prepare_picture.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import statistics
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
SCRATCH = ROOT / ".scratch" / "forms-direct"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def prepare(mode, revision):
    folder = SCRATCH / mode
    folder.mkdir(parents=True, exist_ok=True)
    archive = git("archive", revision, "engine/sack", "engine/fx")
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        source.extractall(folder, filter="data")
    (folder / "package.lock").write_bytes(git("show", f"{revision}:package.lock"))
    (folder / "workspace.blood").write_text(
        'Workspace { toolchain: "0.0.30", members: ["engine/*", "measure"] }\n'
    )
    measure = folder / "measure"
    measure.mkdir(exist_ok=True)
    (measure / "package.blood").write_text(
        'Package { name: "forms_cpu", version: "0.1.0", caps: [.Stdio], '
        'deps: [Dep { name: "sack" }, Dep { name: "fx" }, Dep { name: "math", source: .Blood }] }\n'
    )
    presentation = "s.hand_over()" if mode == "before" else "sack.prepare_picture(mut s, mut scene)"
    code = (HERE / "cpu.blood").read_text().replace("// PRESENTATION_CALL", presentation)
    (measure / "cpu.blood").write_text(code)
    print(f"building {mode}: {revision}", flush=True)
    subprocess.run(["blood", "build", "forms_cpu.main", "--release", "-o", "measure.exe"], cwd=folder, check=True)


def measure(before, after, output):
    rows = []
    binaries = {mode: SCRATCH / mode / "measure.exe" for mode in ("before", "after")}
    for pair in range(30):
        order = ("before", "after") if pair % 2 == 0 else ("after", "before")
        for mode in order:
            sample = json.loads(subprocess.check_output([str(binaries[mode])], cwd=SCRATCH / mode))
            rows.append({"pair": pair + 1, "mode": mode, **sample})
        if (pair + 1) % 5 == 0:
            print(f"{pair + 1}/30 alternating pairs complete", flush=True)
    summary = {}
    for metric in ("meshes", "handover"):
        checksums = {row[metric]["checksum"] for row in rows}
        assert len(checksums) == 1, (metric, checksums)
        values = {mode: [row[metric]["elapsed_ns"] / row[metric]["calls"] for row in rows if row["mode"] == mode]
                  for mode in ("before", "after")}
        medians = {mode: statistics.median(values[mode]) for mode in values}
        summary[metric] = {
            "median_ns": medians,
            "change_percent": (medians["after"] / medians["before"] - 1) * 100,
            "range_ns": {mode: [min(values[mode]), max(values[mode])] for mode in values},
            "most_allocations_per_call": {
                mode: max(row[metric]["most_allocations"] for row in rows if row["mode"] == mode)
                for mode in values
            },
        }
    result = {
        "before": before, "after": after, "compiler": "0.0.30", "build": "release",
        "mesh_count": 10000, "emitter_count": 150, "warmup_calls_per_sample": 128,
        "samples_per_version": 30, "order": "AB / BA alternating for 30 pairs",
        "mesh_bound_percent": 5,
        "method": "Each sample averages separately timed calls: 1024 draws or 2048 handovers. Construction, simulation, scene clearing, allocation counter reads and assertions are outside each interval. Native clocks are read immediately around each call. Default process affinity; no GPU or driver work.",
        "harness_sha256": hashlib.sha256((HERE / "cpu.blood").read_bytes()).hexdigest(),
        "binary_sha256": {mode: hashlib.sha256(path.read_bytes()).hexdigest() for mode, path in binaries.items()},
        "runs": rows, "summary": summary,
    }
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True)
    parser.add_argument("--after", required=True)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--output", type=Path, default=SCRATCH / "results.json")
    args = parser.parse_args()
    revisions = {mode: git("rev-parse", revision).decode().strip()
                 for mode, revision in (("before", args.before), ("after", args.after))}
    if args.prepare:
        for mode, revision in revisions.items():
            prepare(mode, revision)
    if args.measure:
        measure(revisions["before"], revisions["after"], args.output)


if __name__ == "__main__":
    main()
