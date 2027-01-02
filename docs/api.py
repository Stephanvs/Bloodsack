#!/usr/bin/env python3
"""Usage: python3 docs/api.py [--check]

Writes the lists of everything public: `api.md` in the folder of each engine package, and docs/api.md, which begins
with a table of all packages and then lists `sack`. The two sketches get theirs in docs/design. A list has the doc
comments and signatures as they stand in the source. What only derived code calls is left out.

It also copies the programs of a guide into the doc of its package, for the packages in PROGRAMS.
Source comments with `Try:` and the author tasks in docs/find-tasks.json also make docs/find.md,
the small offline purpose index copied to games. Each task must name a real public declaration.

With --check it writes nothing, and names every file that is not up to date. It fails too when README.md does not
link the list of a package, and when a public function fails with a type that has no `text()`. It needs no `blood`.
"""
import json
import pathlib
import re
import sys


ROOT = pathlib.Path(__file__).resolve().parents[1]

# The order in which to read the files of a package, and what each holds. A package or a file that is not here is listed
# all the same: by name, with the first sentence of its own comment.
FILES = {
    "sack": [
        ("marks", "The derives that say what a type is"),
        ("world", "The world struct and its derive"),
        ("entity", "Entities"),
        ("store", "Component storage and joins"),
        ("spawns", "Kinds of entity and their queues"),
        ("events", "Events between systems and modules"),
        ("state", "Game states and the gates that run systems by state"),
        ("links", "Links between entities, and transforms that follow them"),
        ("between", "What moves in steps, shown between two of them"),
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
        ("debug", "Drawing for debugging, from any system"),
        ("debug_draw", "How that comes into the picture"),
        ("devices", "Assets, sound, saves, window, and camera"),
        ("files", "Files read while the game runs"),
        ("sim", "Headless runs"),
        ("record", "Recordings of a run, as text"),
        ("host", "The platform boundary"),
        ("heavy", "Work that several threads share"),
        ("vec", "Colour and vector helpers"),
    ],
    "anim": [
        ("rig", "A skeleton with the motions that can be played on it"),
        ("clip", "Keyed motion, and how to describe it"),
        ("player", "Playing motions, one after the other, with fades"),
        ("graph", "State machines as data"),
        ("matching", "Choosing a clip by pose and the wanted path"),
        ("module", "The component, the layers and the systems for a world"),
        ("sprite", "Sprite strips and sheets"),
        ("skeleton", "Joints, the rest pose, matrices and masks"),
        ("pose", "Transforms, matrices and poses"),
        ("blend", "Mixing poses, and blend spaces"),
        ("feet", "Feet that stay where they stand"),
        ("gait", "Finding the steps in a clip that has no marks"),
        ("ik", "Reaching with a limb, looking, and planting feet"),
        ("chain", "Reaching with a row of joints, and the limits of joints"),
        ("sway", "Bones that trail behind"),
        ("skin", "Skinning on the CPU"),
        ("travel", "The movement that a clip gives the character"),
        ("save", "Saving an animator and bringing it back"),
        ("problems", "Mix-ups in words, and joints by name"),
        ("tween", "Tweens and springs for single values"),
        ("inertia", "The fade that keeps velocities"),
    ],
    "nav": [
        ("walk", "Walkers, the ground they share, and the systems for a world"),
        ("level", "Levels that change, and obstacles"),
        ("voxel", "Triangles, bodies and detail"),
        ("build", "From floors to polygons"),
        ("mesh", "The mesh, places on it, links and rays"),
        ("route", "Finding a way, at once or over several frames"),
        ("exact", "The exact search"),
        ("grid", "Grids, their ways and flow fields"),
        ("crowd", "Making room for each other"),
        ("steer", "Steering wishes"),
        ("think", "Behaviour trees and scores"),
        ("sense", "Seeing, hearing and remembering"),
        ("sketch", "Pictures for finding mistakes"),
        ("problems", "What went wrong, in words"),
    ],
    "assets": [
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
    ],
    "bc": [
        ("block", "Sizes and errors"),
        ("encode7", "Packing colours in BC7"),
        ("decode7", "Unpacking BC7, and all formats by name"),
        ("one", "BC4 and BC5: single channels and normals"),
        ("light", "BC6H: light"),
    ],
    "png": [
        ("png", "The reader"),
    ],
    "jpeg": [
        ("jpeg", "The reader"),
    ],
    "sound": [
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
    ],
    "vorbis": [
        ("vorbis", "The decoder"),
        ("headers", "What a file says about itself"),
        ("fixtures", "A small file for tests"),
    ],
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
    "retained-scene": [
        ("runtime", "The contract, scheduling, sessions, and the platform boundary"),
        ("scene", "Objects, collision queries, and cameras"),
        ("io", "Input, assets, sound, saves, and the HUD"),
    ],
}

# Packages whose doc quotes whole programs, and where those are.
PROGRAMS = {
    "anim": ["examples/walkers/guide_sprite.blood", "examples/walkers/guide_import.blood", "examples/walkers/guide_reach.blood"],
    "nav": ["examples/nav_check/guide_jump.blood", "examples/nav_check/guide_door.blood", "examples/nav_check/guide_patrol.blood", "examples/nav_check/guide_siege.blood"],
}

TYPE_START = re.compile(r"pub (linear )?(struct|enum|trait|service)\b|pub extern service\b")
ATTRIBUTE = re.compile(r"^(@[A-Za-z_][A-Za-z_0-9.]*(\([^)]*\))? *)+")
PRIVATE_MEMBER = re.compile(r"\s+priv ")
DERIVED = "Called by derived code"


def public_view(block):
    """A type's lines without its private members and the docs that belong to them."""
    kept, pending_docs = [], []
    for line in block:
        if line.strip().startswith(("///", "@")) and " pub " not in line:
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


def closing(text, at):
    """The place of the bracket that closes the one at `at`. Text in quotes does not count."""
    pairs = {"(": ")", "{": "}", "[": "]"}
    open_ones, quoted = [], False
    i = at
    while i < len(text):
        c = text[i]
        if quoted:
            if c == "\\":
                i += 1
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c in pairs:
            open_ones.append(pairs[c])
        elif open_ones and c == open_ones[-1]:
            open_ones.pop()
            if not open_ones:
                return i
        i += 1
    sys.exit(f"api: a bracket is never closed: {text[at:at + 80]}")


def signature(text):
    """The head of the function that `text` begins with, up to the bracket that opens its body."""
    at = text.index("(")
    generic = text.find("<")
    if 0 <= generic < at:
        # The brackets of the type parameters. An arrow in them is no bracket.
        depth, i = 0, generic
        while True:
            depth += {"<": 1, ">": -1}.get(text[i], 0) if text[i - 1:i + 1] != "->" else 0
            if depth == 0:
                break
            i += 1
        at = text.index("(", i)
    i = closing(text, at) + 1
    while text[i] != "{" or re.search(r"\b(needs|fails)\s*$", text[:i]):
        i = closing(text, i) + 1 if text[i] in "({[" else i + 1
    return text[:i].rstrip()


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
        for_derives = bool(doc) and doc[0].startswith(DERIVED)
        if TYPE_START.match(line):
            if line.rstrip().endswith("}"):
                found = one_line_public_view(line)
            else:
                block = [line]
                while lines[i] != "}":
                    i += 1
                    block.append(lines[i])
                found = public_view(block)
            if not for_derives:
                yield doc, derives, found
        elif line.startswith("pub fn"):
            if not for_derives:
                yield doc, [], signature("\n".join([line] + lines[i + 1:i + 60]))
        elif line.startswith("pub const"):
            # A long value is not worth its lines.
            whole = line.count("[") == line.count("]") and line.count("{") == line.count("}")
            yield doc, [], line if whole else line.split(" = ")[0]
        elif line.startswith(("pub bundle", "pub type")):
            yield doc, [], line
        elif line.startswith("pub layer"):
            yield doc, [], line.rstrip(" {")
        doc, derives = [], []
        i += 1


def sentence(lines):
    """The first sentence of a comment, without its full stop."""
    text = " ".join(line[3:].strip() for line in lines)
    return re.split(r"(?<=[^.])\.(?: |$)", text, maxsplit=1)[0]


def heading(path):
    """What a file says about itself in its first lines."""
    lines = path.read_text(encoding="utf-8").split("\n")
    own = []
    while lines[len(own)].startswith("///") and lines[len(own)] != "///":
        own.append(lines[len(own)])
    return sentence(own) if own else ""


def files_of(package, name):
    """The files of a package with something public in them, in the order to read them: (file, title, declarations)."""
    texts = {}
    for path in sorted(package.glob("*.blood")):
        if path.stem != "package" and not path.stem.endswith(("_tests", "_bench")):
            found = list(declarations(path.read_text(encoding="utf-8")))
            if found:
                texts[path.stem] = found
    known = [(m, title) for m, title in FILES.get(name, []) if m in texts]
    rest = [m for m in texts if m not in dict(known)]
    # The file with the part or the systems is what a game meets first.
    rest.sort(key=lambda m: (m not in ("part", "module", "play", name), m))
    return [(m, title, texts[m]) for m, title in known + [(m, heading(package / f"{m}.blood") or f"`{m}`") for m in rest]]


def listing(package, name):
    """The table and the sections of a package, and how many types and functions it has."""
    body, types, functions = [], 0, 0
    files = files_of(package, name)
    for module, title, found in files:
        body.append(f"\n## `{module}.blood`: {title}\n\n```blood")
        previous_was_one_line = False
        for doc, derives, text in found:
            types += bool(TYPE_START.match(text))
            functions += text.startswith("pub fn")
            one_line = "\n" not in text
            if not body[-1].endswith("```blood") and not (one_line and previous_was_one_line and not doc):
                body.append("")
            body += [f"/// {d}".rstrip() for d in doc] + derives + [text]
            previous_was_one_line = one_line
        body.append("```")
    rows = "\n".join(f"| `{module}` | {title} |" for module, title, _ in files)
    return f"| File | What it holds |\n|---|---|\n{rows}\n" + "\n".join(body) + "\n", types, functions


def without_text(name, files):
    """The failures of a package's public functions that cannot say what is wrong with `text()`."""
    names, failures = set(), set()
    for _, _, found in files:
        for _, _, text in found:
            if text.startswith("pub fn "):
                names.add(text[7:].split("(")[0].split("<")[0])
                for group in re.findall(r"\bfails \{([^}]*)\}", text):
                    failures |= {f.strip() for f in group.split(",")}
    # A name with a dot belongs to another package, and one letter stands for any type.
    return sorted(f for f in failures if f and "." not in f and len(f) > 1 and f"{f}.text" not in names)


GENERATED = "This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again."
ASK = """`blood show phys3.Body` prints one type or function with its comment, and `blood map --sig engine/phys3` the
signatures of a package. Both also work in a game that has the package."""

VECTORS = """`math.Vec2`, `math.Vec3` and `math.Quat` are Blood's own, and Blood has no `+` and `*` for them. These are the ones that
nearly every system needs:

- `t.pos = t.pos.add(v.linear.scale(time.dt))` moves a thing. `a.sub(b)`, `a.length()` and `a.distance(b)` go the same way.
- `goal.sub(t.pos).normalize_or_zero()` is the way to a goal, 1 long. At the goal it is zero.
- `t.look_at(goal)` turns a thing to a place. `t.rotation = t.rotation.mul(math.Quat.from_rotation_y(speed * time.dt))`
  turns it to its left, in radians a second.
- `let .Some(hero) = transform.get(who) else { return }` looks at another entity. After it, `hero.pos` is its place.
- `scene.line3(a, b)` draws a line in 3D, to see what your code thinks. `debug.line(a, b)` and `debug.arrow(a, b)` do it in
  2D and in 3D, from any system that takes `mut debug: sack.Debug`. A packed game draws none of them.

`+Y` is up. Things face along `+Z`: characters, walkers, cars, lamps, ears and voices. `t.forward()` says which way that is
now, and `t.right()` is their right hand, `-X`.

`blood map --sig 'math.Vec3*'` lists the rest, and `blood map --sig 'math.Quat*'` all about turning."""


def with_programs(name, doc):
    """The doc of a package with the programs of its guide as they are now. Each begins with `namespace game`."""
    start = "/// ```blood\n/// namespace game\n"
    parts = doc.split(start)
    if len(parts) != 1 + len(PROGRAMS[name]):
        sys.exit(f"api: the doc of `{name}` has {len(parts) - 1} programs, and there are {len(PROGRAMS[name])}")
    out = parts[0]
    for path, part in zip(PROGRAMS[name], parts[1:]):
        body = (ROOT / path).read_text(encoding="utf-8").split("\n", 1)[1]
        out += start + "".join(f"/// {line}".rstrip() + "\n" for line in body.rstrip("\n").split("\n"))
        out += "/// ```\n" + part.split("/// ```\n", 1)[1]
    return out


def everything():
    """Every file that this script writes, with its text."""
    out = {}
    packages = [p for p in sorted((ROOT / "engine").iterdir()) if (p / "package.blood").is_file()]
    index = []
    for p in packages:
        name = p.name
        what = heading(p / "package.blood")
        if name in PROGRAMS:
            out[p / "package.blood"] = with_programs(name, (p / "package.blood").read_text(encoding="utf-8"))
        if name == "sack":
            index.insert(0, f"| `sack` | {what} | below |")
            continue
        text, types, functions = listing(p, name)
        index.append(f"| [`{name}`](../engine/{name}/package.blood) | {what} | [list](../engine/{name}/api.md) |")
        out[p / "api.md"] = f"""# API of `{name}`

{GENERATED}

{what}. The comment in [`package.blood`](package.blood) says how to begin. These are the {types} types and {functions}
functions of the package, in the namespace `{name}`.

{text}"""
    # Copy the small, source-authored examples even for packages a game has not added.
    # The normal API files remain the complete reference; this is the offline purpose index.
    examples = []
    tasks = json.loads((ROOT / "docs/find-tasks.json").read_text(encoding="utf-8"))
    pending = {t["name"] for t in tasks}
    for p in packages:
        api, _, _ = listing(p, p.name)
        # Author tasks point to real declarations; no invented callable names enter the index.
        for doc, derives, declaration in (d for _, _, found in files_of(p, p.name) for d in found):
            match = re.match(r"pub (?:linear )?(?:fn|struct|enum|trait|const|type) ([\w.]+)", declaration)
            if not match:
                continue
            name = f"{p.name}.{match[1]}"
            for task in tasks:
                if task["name"] != name:
                    continue
                if not (ROOT / task["guide"].split("#")[0]).is_file():
                    raise ValueError(f"find task {name}: guide page does not exist")
                dimension = task.get("dimension", "")
                if dimension not in ("", "2D", "3D") or not task["words"].strip():
                    raise ValueError(f"find task {name}: needs words and an optional 2D or 3D dimension")
                lines = [f"namespace {p.name}", f"/// {task['line']}", f"/// Find: {task['words']}"]
                if dimension:
                    lines.append(f"/// Dimension: {dimension}")
                lines += [f"/// Try: {task['try']} See {task['guide']}.", declaration.split("\n")[0]]
                examples.append("\n".join(lines))
                pending.discard(name)
        blocks = re.findall(r"(?:^///[^\n]*\n)+(?:^@[^\n]*\n)*^pub [^\n]+", api, re.M)
        blocks = [block for block in blocks if "/// Try:" in block]
        if blocks:
            examples.append(f"namespace {p.name}\n\n" + "\n\n".join(blocks))
    if pending:
        raise ValueError(f"find tasks name missing public declarations: {', '.join(sorted(pending))}")
    out[ROOT / "docs/find.md"] = "# Names by purpose\n\nGenerated by `python docs/api.py` from source comments and `docs/find-tasks.json`. `sack find WORD` reads these author tasks and examples offline. Optional packages still need `sack add PACKAGE` before use.\n\n```blood\n" + "\n\n".join(examples) + "\n```\n"
    text, types, functions = listing(ROOT / "engine/sack", "sack")
    rows = "\n".join(index)
    out[ROOT / "docs/api.md"] = f"""# API of the engine

{GENERATED}

Each package has a list of its public types and functions, and a comment that says how to begin. A game from `sack new` has the packages that it uses, and `sack add phys3` brings one more.

| Package | What it is for | Its types and functions |
|---|---|---|
{rows}

{ASK}

{VECTORS}

# The package `sack`

Every game has it. These are its {types} types and {functions} functions, in the namespace `sack`.

{text}"""
    for name in ("rebuilt-scene", "retained-scene"):
        text, types, functions = listing(ROOT / f"docs/design/sketches/{name}/engine", name)
        out[ROOT / f"docs/design/api-{name}.md"] = f"""# API of the `{name}` sketch

{GENERATED}

The {types} types and {functions} functions of the sketch's engine package, in the namespace `sack`. Bodies exist in the
sketch sources. Platform backends are stubs.

{text}"""
    speechless = [f"{p.name}.{f}" for p in packages for f in without_text(p.name, files_of(p, p.name))]
    return out, [p.name for p in packages], speechless


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__)
        return
    files, packages, speechless = everything()
    stale = [p for p, text in files.items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    unlinked = [n for n in packages if n != "sack" and f"(engine/{n}/api.md)" not in readme]
    if "--check" in sys.argv:
        for p in stale:
            print(f"api: {p.relative_to(ROOT).as_posix()} is stale (run python3 docs/api.py)")
    else:
        for p in stale:
            p.write_text(files[p], encoding="utf-8", newline="\n")
        print(f"api: wrote {len(stale)} of {len(files)} files")
    for n in unlinked:
        print(f"api: README.md does not link engine/{n}/api.md. Put the link in the row of the package")
    for f in speechless:
        print(f"api: a public function fails with `{f}`, which has no `text()`. Every failure of the engine has one, so that a game can print any of them")
    if unlinked or speechless or stale and "--check" in sys.argv:
        sys.exit(1)


if __name__ == "__main__":
    main()
