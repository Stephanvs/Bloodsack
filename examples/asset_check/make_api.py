"""Writes `api.md` of `assets`, `bc`, `png` and `jpeg`, the lists of every public name.

usage: python examples/asset_check/make_api.py [--check]. Run it from the workspace root. With --check it
only compares. It reads the declarations with the generator of the engine's own list,
`docs/design/gen_api.py`, whose own table does not know these packages.
"""
import pathlib, sys
gen = {}
source = pathlib.Path("docs/design/gen_api.py").read_text(encoding="utf-8")
# Without its last line, which runs it.
exec(source[:source.rindex("main()")], gen)
MODULES = {}
MODULES["assets"] = [
    ("store", "The store: handles, loading, changes, memory"),
    ("asset", "The kinds of asset"),
    ("types", "Models, pictures, sounds and sheets as plain data"),
    ("material", "Materials, lists, text and bytes, and the kind of a file"),
    ("detail", "Joined vertices, a new order, and simpler versions of a shape"),
    ("small", "Vertices in less than half the memory"),
    ("shading", "Normals and tangents that a file leaves out"),
    ("upload", "Pieces for the graphics card"),
    ("bake", "Baked files"),
    ("manifest", "What a finished game holds, and what must be baked again"),
    ("atlas", "Many pictures in one"),
    ("texture", "Reading pictures, and packing them in blocks"),
    ("gltf", "Reading glTF"),
    ("gltf_schema", "Where a slot of a material reads its picture"),
    ("sound", "Reading sounds"),
    ("sheet", "Reading sheets"),
    ("loader", "Loading one file in steps"),
    ("check", "What a model promises"),
    ("error", "Errors"),
    ("writer", "Writing small glTF files, for tests"),
]
MODULES["bc"] = [("block", "Sizes and errors"), ("encode7", "Packing colours in BC7"), ("decode7", "Unpacking BC7, and all formats by name"), ("one", "BC4 and BC5: single channels and normals"), ("light", "BC6H: light")]
MODULES["png"] = [("png", "The reader")]
MODULES["jpeg"] = [("jpeg", "The reader")]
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

This file is generated. Do not edit it. Run `python examples/asset_check/make_api.py` to write it again.

It lists all %d public names, in the namespace `%s`. The doc of
`engine/%s/package.blood` says how to start.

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
