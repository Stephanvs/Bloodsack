"""The catalogue follows new source names and refuses stale or removed output."""
from pathlib import Path
import tempfile
import unittest

from ready import BEGIN, catalogue, catalogue_problems, expected_block


class Ready(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for path, text in {
            "engine/fx/library.blood": "pub fn library() -> Vec<Effect> { [smoke_column()] }\npub fn smoke_column() -> Effect {}\n",
            "engine/sack/small_sounds.blood": "pub const COIN: Sound = Sound {}\npub const SMALL_SOUNDS: [Sound; 1] = [COIN]\n",
            "engine/sack/components.blood": "pub const BOX: Model = Model {}\n",
            "engine/sack/collide.blood": "pub fn Shape2.circle(pos: Vec2, radius: f32) -> Shape2 {}\npub fn Shape2.shift(shape: Shape2, pos: Vec2) -> Shape2 {}\n",
            "engine/pages/look.blood": "pub enum Page {\nTitle\nPause\n}\n",
            "engine/gui/widgets.blood": "pub fn View.button<Msg>(mut v: View<Msg>) {}\n",
            "engine/gui/view.blood": "pub fn View.dialog<Msg>(mut v: View<Msg>) {}\n",
            "docs/ready.py": "generator\n",
        }.items():
            self.write(path, text)
        self.write("docs/guide.md", expected_block(self.root))

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_every_group_comes_from_its_public_source(self):
        text = catalogue(self.root)
        for name in ["fx.smoke_column()", "sack.COIN", "sack.BOX", "sack.Shape2.circle", "Pause", "v.button", "v.dialog"]:
            self.assertIn(name, text)
        self.assertNotIn("Shape2.shift", text)
        self.assertEqual(catalogue_problems(self.root), [])

    def test_a_new_library_effect_makes_the_old_table_stale(self):
        self.write("engine/fx/library.blood", "pub fn library() -> Vec<Effect> { [smoke_column(), campfire()] }\npub fn smoke_column() -> Effect {}\npub fn campfire() -> Effect {}\n")
        self.assertIn("stale", " ".join(catalogue_problems(self.root)))
        self.assertIn("fx.campfire()", catalogue(self.root))
        self.write("docs/guide.md", expected_block(self.root))
        self.assertEqual(catalogue_problems(self.root), [])

    def test_new_page_variants_and_widgets_are_not_forgotten(self):
        self.write("engine/pages/look.blood", "pub enum Page {\nTitle\nPause\nSettings\n}\n")
        self.write("engine/gui/widgets.blood", "pub fn View.button<Msg>(mut v: View<Msg>) {}\npub fn View.slider<Msg>(mut v: View<Msg>) {}\n")
        self.assertTrue(catalogue_problems(self.root))
        text = catalogue(self.root)
        self.assertIn("Settings", text)
        self.assertIn("v.slider", text)

    def test_a_library_entry_cannot_name_an_absent_effect(self):
        self.write("engine/fx/library.blood", "pub fn library() -> Vec<Effect> { [missing()] }\n")
        self.assertIn("missing effect", " ".join(catalogue_problems(self.root)))

    def test_removing_the_generated_block_is_an_error(self):
        self.write("docs/guide.md", "# Guide\n")
        self.assertTrue(catalogue_problems(self.root))
        self.write("docs/guide.md", BEGIN + "\n")
        self.assertTrue(catalogue_problems(self.root))


if __name__ == "__main__":
    unittest.main()
