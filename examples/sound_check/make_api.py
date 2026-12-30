"""Writes `engine/sound/api.md` and `engine/vorbis/api.md`, the lists of every public name.

usage: python examples/sound_check/make_api.py [--check]. Run it from the workspace root. With --check it
only compares. It reads the declarations with the generator of the engine's own list,
`docs/design/gen_api.py`, whose own table does not know these packages.
"""
import pathlib, sys
gen = {}
source = pathlib.Path("docs/design/gen_api.py").read_text(encoding="utf-8")
# Without its last line, which runs it.
exec(source[:source.rindex("main()")], gen)
MODULES = {}
MODULES["sound"] = [
    ("clip", "Sounds in memory, and reading files"),
    ("file", "Files that are decoded while they play"),
    ("mixer", "The mixer: clips, voices, buses, samples"),
    ("voice", "How to play a sound"),
    ("stream", "Streams, what a voice is doing, and files in parts"),
    ("problems", "What was refused, and why"),
    ("bus", "Buses, effects and ducking"),
    ("dynamics", "The compressor and the limiter"),
    ("reverb", "Rooms and echoes"),
    ("filter", "Filters"),
    ("space", "Places, the listener, and what it hears"),
    ("pinna", "The outer ear, for headphones"),
    ("event", "Events: one name for many recordings"),
    ("music", "Songs, layers, and changes on the beat"),
    ("once", "Copies, and games that take steps back"),
    ("part", "Sound on entities"),
    ("level", "Loudness, time and fades"),
    ("resample", "Changing the rate of a clip"),
    ("measure", "Measuring sound"),
]
MODULES["vorbis"] = [("vorbis", "The decoder"), ("headers", "What a file says about itself"), ("fixtures", "A small file for tests")]
bad = False
for name, modules in MODULES.items():
    package = pathlib.Path("engine") / name
    present = {f.stem for f in package.glob("*.blood") if not f.stem.endswith(("_tests", "_bench"))}
    public = {n for n in present if n != "package" and any(True for _ in gen["declarations"]((package / (n + ".blood")).read_text(encoding="utf-8")))}
    missing = public - {m for m, _ in modules}
    if missing: sys.exit("make_api: %s has public names in %s, which its list does not have" % (name, sorted(missing)))
    body, count = [], 0
    for module, title in modules:
        body.append("\n## `%s.blood`: %s\n\n```blood" % (module, title))
        for doc, derives, text in gen["declarations"]((package / (module + ".blood")).read_text(encoding="utf-8")):
            count += 1
            if not body[-1].endswith("```blood") and (doc or "\n" in text): body.append("")
            body += [("/// " + d).rstrip() for d in doc] + derives + [text]
        body.append("```")
    head = """# API of the `%s` package

This file is generated. Do not edit it. Run `python examples/sound_check/make_api.py` to write it again.

It lists all %d public names, in the namespace `%s`. The guide, with three programs to start from, is the
doc of `engine/%s/package.blood`.

| Module | What it holds |
|---|---|
%s
""" % (name, count, name, name, "\n".join("| `%s` | %s |" % m for m in modules))
    text, out = head + "\n".join(body) + "\n", package / "api.md"
    if "--check" in sys.argv:
        same = out.exists() and out.read_text(encoding="utf-8") == text
        print(out.as_posix(), "is up to date" if same else "is OUT OF DATE")
        bad |= not same
    else:
        out.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", out.as_posix(), "with", count, "names")
sys.exit(bad)
