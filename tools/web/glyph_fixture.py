"""Prepare a private sack-new project for the glyph proof, using a caller-supplied font asset.

No font is downloaded or embedded. The project is disposable: this replaces its generated game.
"""
import argparse
import pathlib
import re
import shutil

parser = argparse.ArgumentParser()
parser.add_argument("project", type=pathlib.Path)
parser.add_argument("font", type=pathlib.Path)
parser.add_argument("--count", type=int, default=3000)
parser.add_argument("--words", type=pathlib.Path, help="UTF-8 text for a small shaping fixture")
args = parser.parse_args()
project = args.project.resolve()
font = args.font.resolve()
manifest = project / "game/package.blood"
text = manifest.read_text(encoding="utf-8")
name = re.search(r'name:\s*"([a-z][a-z0-9_]*)"', text)[1]
if not 1 <= args.count <= 10000:
    parser.error("--count must be between 1 and 10000")
if 'name: "gui"' not in text:
    text = text.replace("deps: [", 'deps: [\n        Dep { name: "gui" }', 1)
manifest.write_text(text, encoding="utf-8")
words = args.words.read_text(encoding="utf-8") if args.words else "".join(chr(cp) for cp in range(0x4E00, 0x4E00 + args.count))
words = words.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n").replace("\r", "\\r")
game = r'''namespace GAME

const FONT: sack.Asset = sack.Asset { path: "cjk.otf" }
const WORDS: str = "WORDS_HERE"

@derive(sack.World)
pub struct World {
    pub ids: sack.Entities = sack.Entities.new()
    pub ui: gui.Ui = gui.Ui.new()
    pub loaded: bool = false
    pub name: str = ""
}

fn named(move name: str) -> str { name }

impl sack.Game for World {
    fn start(mut _cx: sack.Ctx) -> World { World {} }
    fn update(mut w: World, mut cx: sack.Ctx) {
        if !w.loaded {
            if cx.files.read(FONT) is .Some(file) && file.ok() {
                try { w.ui.add_font(file.bytes)?; w.loaded = true }
                catch { e => cx.problems.note("glyphs", e.why()) }
            }
        }
        let name = w.name.clone()
        let loaded = w.loaded
        let sent = w.ui.show<str>(mut cx) { mut v =>
            v.col(gap: 8.0, w: .Fill) { mut v =>
                v.input("Name", name, named)
                if loaded { v.plain(WORDS, size: 12.0) } else { v.plain("Loading font") }
            }
        }
        for name in move sent { w.name = name }
    }
    fn draw(_w: World, mut cx: sack.Ctx) { cx.scene.background = sack.Color.rgb(0.01, 0.02, 0.04) }
}

pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native, screen.Screen } {
        platform.play_with<World>("GAME", {}) { w => screen.show(w.ui) }
    }
}
'''
(project / "game/game.blood").write_text(game.replace("GAME", name).replace("WORDS_HERE", words), encoding="utf-8")
starter_tests = project / "game/game_tests.blood"
if starter_tests.exists():
    starter_tests.rename(project / "game/starter-tests.blood.txt")
assets = project / "assets"
assets.mkdir(exist_ok=True)
shutil.copyfile(font, assets / "cjk.otf")
license = font.with_name("LICENSE")
if license.exists():
    shutil.copyfile(license, assets / "cjk-LICENSE.txt")
folder = project / "tools/glyph_reference"
folder.mkdir(parents=True, exist_ok=True)
(folder / "package.blood").write_text('''Package {
    name: "glyph_reference"
    entry: "glyph_reference.main"
    caps: [.Fs, .Stdio, .Env, .Scheduler]
    deps: [Dep { name: "%s", allow_ffi: true, caps: [.Fs, .Stdio, .Env, .Scheduler] }, Dep { name: "sack" }, Dep { name: "headless", caps: [.Fs, .Stdio, .Env, .Scheduler] }, Dep { name: "gui" }, Dep { name: "shot", caps: [.Fs, .Stdio, .Env, .Scheduler] }, Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "gpu" }, Dep { name: "render" }, Dep { name: "screen" }, Dep { name: "math", source: .Blood }, Dep { name: "image", source: .Blood }]
}
''' % name, encoding="utf-8")
template = pathlib.Path(__file__).with_name("glyph-native.blood.in").read_text(encoding="utf-8")
(folder / "main.blood").write_text(template.replace("GAME.", name + "."), encoding="utf-8")
print(f"prepared {name}: external font and text asset, identical browser/native game source")
