"""Plants one mistake at a time in a copy of `engine/sound` and `engine/vorbis`, and says whether a test notices.

usage: python examples/sound_check/plant.py [--db DIR] [NAME...]. Run it from the workspace root. It works in
a folder under `.blood`, never in the packages themselves. Each mistake takes about half a minute.
"""
import pathlib, shutil, subprocess, sys
MISTAKES = {
    # name: file, what is there, what is planted, the tag of the tests to run
    "foreign-voice": ("sound/mixer.blood", " && m.slots[at].mark == v.mark\n", "\n", "misuse"),
    "foreign-clip": ("sound/problems.blood", "at < m.marks.len() && m.marks[at] == c.mark", "at < m.marks.len()", "misuse"),
    "rate-zero": ("sound/problems.blood", "if c.rate == 0 {", "if false {", "misuse"),
    "paused-voice-stays": ("sound/voice.blood", "        // A voice that was stopped while it was silent has nothing to fade.\n        if v.ending && v.fade.done(now + BLOCK) { v.live = false }\n", "", "misuse"),
    "fade-by-block": ("sound/voice.blood", "let fading = !v.fade.done(now) && v.fade.at < now + BLOCK", "let fading = false", "stream"),
    "loop-off-by-one": ("sound/stream.blood", "s.looped && s.pos == s.to", "s.looped && s.pos == s.to + 1", "stream"),
    "blend-forgotten": ("sound/resample.blood", "sum8(std.simd.f32x8.fma(std.simd.f32x8.splat(blend), (b0 + b1) - low, low))", "sum8(low)", "fidelity"),
    "wide-filter": ("sound/resample.blood", "priv const SLACK: f64 = 1.12", "priv const SLACK: f64 = 1.6", "fidelity"),
    "notch-too-high": ("sound/pinna.blood", "(NOTCH_ONE + one * b, ", "(NOTCH_ONE * 1.1 + one * b, ", "ears"),
    "plays-twice": ("sound/once.blood", "        if known { continue }\n", "", "state"),
    "vorbis-slope": ("vorbis/block.blood", "slope[fall - 1 - (s - start)]", "slope[fall - 1 - (s - start) / 2 * 2]", "vorbis"),
    "vorbis-angle": ("vorbis/block.blood", "if a > 0.0 { x[angle + i] = m - a }", "if a > 0.0 { x[angle + i] = m + a }", "vorbis"),
    "vorbis-checksum": ("vorbis/ogg.blood", "if crc != sum || input[4] != 0u8", "if input[4] != 0u8", "damage"),
}
db = ".blood/db-plant"
names = sys.argv[1:]
if names[:1] == ["--db"]: db, names = names[1], names[2:]
# Each store has a folder of its own, so two halves of the list can run side by side.
root = pathlib.Path(".blood/plant-" + pathlib.Path(db).name)
missed = []
for name in names or MISTAKES:
    file, there, planted, tag = MISTAKES[name]
    if root.exists(): shutil.rmtree(root)
    for p in ["sack", "sound", "vorbis"]: shutil.copytree(pathlib.Path("engine") / p, root / "engine" / p)
    shutil.copy("package.lock", root); (root / "workspace.blood").write_text('Workspace {\n    toolchain: "0.0.25"\n    members: ["engine/*"]\n}\n')
    path = root / "engine" / file
    text = path.read_text(encoding="utf-8")
    if text.count(there) < 1: sys.exit("plant: `%s` is not in %s any more" % (there, file))
    path.write_text(text.replace(there, planted, 1), encoding="utf-8", newline="\n")
    run = subprocess.run(["blood", "test", "engine/" + file.split("/")[0], "--tag", tag, "--db", str(pathlib.Path(db).resolve())], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = run.stdout + run.stderr
    caught = "failed=0" not in out and "blood failure" in out or "blood trap" in out
    print("%-20s %s" % (name, "noticed" if caught else "NOT NOTICED"), flush=True)
    if not caught:
        missed.append(name)
        print("    " + out.strip().split("\n")[-1])
sys.exit(1 if missed else 0)
