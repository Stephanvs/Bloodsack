"""Generate the ready-made catalogue: python docs/ready.py [--check].

The engine's library lists, constants, constructors, page variants and widget
definitions are the source. The guide checker calls the same comparison.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BEGIN = "<!-- ready-made: begin -->"
END = "<!-- ready-made: end -->"


def catalogue(root=ROOT):
    root = Path(root)
    read = lambda name: (root / name).read_text(encoding="utf-8")
    effects = read("engine/fx/library.blood")
    library = re.search(r"pub fn library\(\) -> Vec<Effect>\s*\{\s*\[(.*?)\]", effects, re.S)
    if not library:
        raise ValueError("fx.library's source list was not found")
    effect_names = re.findall(r"(\w+)\(\)", library[1])
    for name in effect_names:
        if not re.search(rf"^pub fn {name}\(\) -> Effect", effects, re.M):
            raise ValueError(f"fx.library names missing effect {name}")
    sounds = read("engine/sack/small_sounds.blood")
    sound_list = re.search(r"pub const SMALL_SOUNDS:.*?=\s*\[([^]]+)\]", sounds)
    if not sound_list:
        raise ValueError("sack.SMALL_SOUNDS was not found")
    sound_names = re.findall(r"\b[A-Z][A-Z_]*\b", sound_list[1])
    for name in sound_names:
        if not re.search(rf"pub const {name}: Sound", sounds):
            raise ValueError(f"SMALL_SOUNDS names missing sound {name}")
    core = "\n".join(p.read_text(encoding="utf-8") for p in sorted((root / "engine/sack").glob("*.blood")) if not p.name.endswith(("_tests.blood", "_bench.blood")))
    models = re.findall(r"^pub const (\w+): Model\b", core, re.M)
    shapes = [name for name, args in re.findall(r"^pub fn Shape2\.(\w+)\(([^)]*)\) -> Shape2", core, re.M) if "Shape2" not in args]
    pages = read("engine/pages/look.blood")
    pages = re.sub(r"//[^\n]*", "", pages)
    page_enum = re.search(r"pub enum Page\s*\{(.*?)\}", pages, re.S)
    if not page_enum:
        raise ValueError("pages.Page was not found")
    page_names = re.findall(r"^\s*([A-Z]\w*)\b", page_enum[1], re.M)
    widgets = re.findall(r"^pub fn View\.(\w+)(?:<|\()", read("engine/gui/widgets.blood"), re.M)
    dialogs = re.findall(r"^pub fn View\.(dialog)(?:<|\()", read("engine/gui/view.blood"), re.M)
    if not all((effect_names, sound_names, models, shapes, page_names, widgets, dialogs)):
        raise ValueError("a ready-made source group is empty; check its declarations")
    code = lambda names: ", ".join(f"`{name}`" for name in names)
    rows = [
        ("Effects", code(f"fx.{name}()" for name in effect_names), "`fx.library()` lists them; learn one on an effects stage"),
        ("Sounds without files", code(f"sack.{name}" for name in sound_names), "`cx.audio.play(sack.COIN)`"),
        ("Shapes", code([*(f"sack.{name}" for name in models), *(f"sack.Shape2.{name}(...)" for name in shapes)]), "`scene.model` in 3D; `scene.shape` in 2D"),
        ("Pages", code(f"{name}" for name in page_names), "`pages.Front` owns them; a new game has it already"),
        ("Widgets", code(f"v.{name}" for name in [*widgets, *dialogs]), "Inside `ui.show` or `front.show`; button messages are handled in `update`"),
    ]
    return "| Ready made | Names from the source | Begin with |\n|---|---|---|\n" + "\n".join(f"| {kind} | {names} | {how} |" for kind, names, how in rows) + "\n"


def expected_block(root=ROOT):
    return BEGIN + "\n" + catalogue(root) + END


def catalogue_problems(root=ROOT):
    root = Path(root)
    page = (root / "docs/guide.md").read_text(encoding="utf-8")
    if BEGIN not in page:
        return ["docs/guide.md has no ready-made catalogue markers"] if (root / "docs/ready.py").is_file() else []
    try:
        wanted = expected_block(root)
    except (OSError, ValueError) as error:
        return [f"ready-made catalogue: {error}"]
    actual = re.search(re.escape(BEGIN) + r".*?" + re.escape(END), page, re.S)
    if actual is None or actual[0] != wanted:
        return ["the ready-made catalogue is stale; run python docs/ready.py"]
    return []


def main():
    path = ROOT / "docs/guide.md"
    if "--check" in sys.argv:
        wrong = catalogue_problems()
        for line in wrong:
            print(f"guide: {line}")
        raise SystemExit(bool(wrong))
    text = path.read_text(encoding="utf-8")
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise SystemExit("guide: keep one pair of ready-made catalogue markers in docs/guide.md")
    text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: expected_block(), text, flags=re.S)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("guide: wrote the source-derived ready-made catalogue")


if __name__ == "__main__":
    main()
