"""Writes an API listing from the public declarations in an engine package.

Usage: gen_api.py PACKAGE_DIR OUT

PACKAGE_DIR is `engine/sack` for the engine, or `SKETCH_DIR/engine` for a design sketch.
"""
import pathlib
import re
import sys

MODULES = {
    "rebuilt-scene": [
        ("game", "The contract, the context, and the frame"),
        ("time", "Time, timers, and chance"),
        ("input", "Keyboard, pointer, and gamepad"),
        ("pool", "Entity storage and collision queries"),
        ("shape", "Shapes"),
        ("scene", "The picture and the UI"),
        ("devices", "Sound, saves, assets, window, cameras, and particles"),
        ("physics", "Rigid bodies"),
        ("sim", "Headless runs"),
        ("host", "The platform boundary"),
        ("math", "Vectors, rotations, and colour"),
    ],
    "sack": [
        ("marks", "The derives that say what a type is"),
        ("world", "The world struct and its derive"),
        ("entity", "Entities"),
        ("store", "Component storage and joins"),
        ("spawns", "Kinds of entity and their queues"),
        ("events", "Events between systems and modules"),
        ("state", "Game states and the gates that run systems by state"),
        ("links", "Links between entities, and transforms that follow them"),
        ("edits", "Changing a component from outside"),
        ("fields", "One field in the bytes of a component"),
        ("costs", "What each system costs, in a build that measures"),
        ("system", "Systems"),
        ("components", "Components and systems the engine brings"),
        ("collide", "Shapes and collision queries"),
        ("game", "The contract, the context, and the frame"),
        ("design", "The design tool"),
        ("dump", "State as JSON, and what a type adds to a snapshot"),
        ("saved", "Private state in a snapshot"),
        ("kept", "What a snapshot does with the context"),
        ("snapshot", "Snapshots of a run, and the run that goes on from one"),
        ("problems", "What went wrong while a game runs"),
        ("trial", "The one test that every game has"),
        ("time", "Time, timers, and chance"),
        ("input", "Keyboard, pointer, and gamepad"),
        ("actions", "Named actions that the player can rebind"),
        ("scene", "The picture and the UI"),
        ("lights", "Lights by name, and the camera that adapts to them"),
        ("devices", "Assets, sound, saves, window, and camera"),
        ("files", "Files read while the game runs"),
        ("sim", "Headless runs"),
        ("record", "Recordings of a run, as text"),
        ("host", "The platform boundary"),
        ("heavy", "Work that several threads share"),
        ("vec", "Colour and vector helpers"),
    ],
    "retained-scene": [
        ("runtime", "The contract, scheduling, sessions, and the platform boundary"),
        ("scene", "Objects, collision queries, and cameras"),
        ("io", "Input, assets, sound, saves, and the HUD"),
    ],
}

TYPE_START = re.compile(r"pub (struct|enum|trait|service)")
ATTRIBUTE = re.compile(r"^(@[a-z_]+(\([^)]*\))? *)+")
PRIVATE_MEMBER = re.compile(r"\s+priv ")
FN_SIGNATURE = re.compile(
    r"^(pub fn .*?\)(?: -> [^{]+?)?(?: needs \{[^}]*\})?(?: fails \{[^}]*\})?) \{.*$"
)


def public_view(block):
    """A type's lines without its private members and the docs that belong to them."""
    kept, pending_docs = [], []
    for line in block:
        if line.strip().startswith("///"):
            pending_docs.append(line)
        elif PRIVATE_MEMBER.match(line):
            pending_docs = []
        else:
            kept += pending_docs + [line]
            pending_docs = []
    if any(PRIVATE_MEMBER.match(line) for line in block):
        kept.insert(-1, "    // private state")
    return "\n".join(kept)


def one_line_public_view(line):
    """A one-line type without its private members."""
    head, _, rest = line.partition("{")
    fields = [f.strip() for f in rest.rsplit("}", 1)[0].split(",") if f.strip()]
    public = [f for f in fields if not f.startswith("priv ")]
    if len(public) == len(fields):
        return line
    return "\n".join([head.rstrip() + " {"] + [f"    {f}" for f in public] + ["    // private state", "}"])


def declarations(text):
    """Yields (doc lines, derive lines, declaration text) for each public item."""
    lines = text.split("\n")
    doc, derives = [], []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("///"):
            doc.append(line[3:].strip())
            i += 1
            continue
        if line.startswith("@derive"):
            derives.append(line)
            i += 1
            continue
        if line.startswith("@"):
            rest = ATTRIBUTE.sub("", line)
            if rest == "":
                i += 1
                continue
            line = rest
        if TYPE_START.match(line):
            if line.rstrip().endswith("}"):
                yield doc, derives, one_line_public_view(line)
            else:
                block = [line]
                while lines[i] != "}":
                    i += 1
                    block.append(lines[i])
                yield doc, derives, public_view(block)
        elif line.startswith("pub fn"):
            yield doc, [], FN_SIGNATURE.sub(r"\1", line)
        elif line.startswith("pub const"):
            yield doc, [], line
        elif line.startswith("pub layer"):
            yield doc, [], line.rstrip(" {")
        doc, derives = [], []
        i += 1


def main():
    package, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    is_sketch = package.name == "engine"
    name = package.parent.name if is_sketch else package.name
    modules = MODULES[name]
    listed = {module for module, _ in modules}
    present = {
        f.stem
        for f in package.glob("*.blood")
        if f.stem != "package" and not f.stem.endswith("_tests")
    }
    if present != listed:
        sys.exit(f"gen_api: MODULES for {name} is out of date: {sorted(present ^ listed)}")
    body, types, functions = [], 0, 0
    for module, title in modules:
        body.append(f"\n## `{module}.blood`: {title}\n")
        body.append("```blood")
        previous_was_one_line = False
        source = (package / f"{module}.blood").read_text(encoding="utf-8")
        for doc, derives, text in declarations(source):
            types += bool(TYPE_START.match(text))
            functions += text.startswith("pub fn")
            one_line = "\n" not in text
            starts_block = body[-1] == "```blood"
            if not starts_block and not (one_line and previous_was_one_line and not doc):
                body.append("")
            body += [f"/// {d}".rstrip() for d in doc] + derives + [text]
            previous_was_one_line = one_line
        body.append("```")
    rows = "\n".join(f"| `{module}` | {title} |" for module, title in modules)
    what = f"the `{name}` sketch" if is_sketch else f"the `{name}` engine package"
    whose = "the sketch's engine package" if is_sketch else "the engine package"
    noun = "sketch" if is_sketch else "package"
    where = "Bodies exist in the\nsketch sources. Platform backends are stubs." if is_sketch else "`engine/platform` runs a\ngame in a window on Windows."
    header = f"""# API of {what}

This file is generated. Do not edit it. Run `sh docs/design/verify.sh --write` to rebuild it from
`{package.as_posix()}`.

It lists every public type and signature of {whose}. Everything is in the
namespace `sack`. The {noun} has {types} types and {functions} functions. {where}

| Module | What it holds |
|---|---|
{rows}
"""
    out.write_text(header + "\n".join(body) + "\n", encoding="utf-8", newline="\n")

main()
