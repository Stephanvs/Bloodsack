"""Checks the multipage guide's discovery and refusal paths without running Blood."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from guide import read_blocks, workspace
from guide_pages import guide_paths, page_for


def program(name):
    return f'<!-- program: {name} -->\n```blood\nnamespace guide.{name}\ntest "works" {{ assert true }}\n```\n'


class GuidePages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.write("docs/guide.md", "# Start\n")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_new_and_nested_pages_are_discovered_without_a_list(self):
        last = self.write("docs/guide/z.md", program("last"))
        first = self.write("docs/guide/nested/a.md", program("first"))
        self.assertEqual(guide_paths(self.root), [self.root / "docs/guide.md", first, last])
        files, _, _, wrong = read_blocks(self.root)
        self.assertEqual(set(files), {"first", "last"})
        self.assertEqual(wrong, [])
        self.assertEqual(page_for("<!-- program: first -->", self.root), first)

    def test_window_can_follow_its_program_on_another_page(self):
        self.write("docs/guide.md", program("yard"))
        self.write("docs/guide/window.md", '<!-- window: yard -->\n```blood\npub fn main() {}\n```\n')
        files, windows, _, wrong = read_blocks(self.root)
        self.assertEqual(set(files), {"yard"})
        self.assertEqual(set(windows), {"yard"})
        self.assertEqual(wrong, [])

    def test_duplicate_program_and_window_names_are_named_even_when_unselected(self):
        window = '<!-- window: yard -->\n```blood\npub fn main() {}\n```\n'
        self.write("docs/guide.md", program("yard") + window)
        self.write("docs/guide/copy.md", program("yard") + window)
        wrong = "\n".join(read_blocks(self.root, only={"other"})[3])
        self.assertIn("docs/guide/copy.md", wrong)
        self.assertIn("program yard is already", wrong)
        self.assertIn("window yard is already", wrong)

    def test_new_page_cannot_hide_a_missing_marker_or_test(self):
        self.write("docs/guide/broken.md", '```blood\nfn lost() {}\n```\n<!-- program: empty -->\n```blood\nfn empty() {}\n```\n')
        wrong = "\n".join(read_blocks(self.root)[3])
        self.assertIn("docs/guide/broken.md", wrong)
        self.assertIn("no marker", wrong)
        self.assertIn("empty has no test", wrong)

    def test_refusals_source_copies_and_orphan_windows_are_checked_on_new_pages(self):
        self.write("example.blood", "fn original() {}\n")
        self.write("docs/guide/cases.md", '<!-- refused: expected -->\n```blood\nfn wrong() {}\n```\n<!-- file: example.blood -->\n```blood\nfn changed() {}\n```\n<!-- window: absent -->\n```blood\nfn main() {}\n```\n')
        _, _, cases, wrong = read_blocks(self.root)
        self.assertEqual(cases[0][0], "expected")
        self.assertTrue(any("example.blood as it no longer is" in line for line in wrong))
        self.assertTrue(any("window absent has no program" in line for line in wrong))

    def test_local_guide_links_and_explicit_legacy_anchors_work_offline(self):
        self.write("docs/guide.md", '# Start\n\n<a id="old-title"></a>\n\n[Move](guide/move.md#walk)\n')
        self.write("docs/guide/move.md", '# Walk\n\n[Back](../guide.md#old-title)\n')
        self.assertEqual(read_blocks(self.root)[3], [])
        self.write("docs/guide/move.md", '# Walk\n\n[Lost](../guide.md#missing) [Page](missing.md)\n')
        wrong = "\n".join(read_blocks(self.root)[3])
        self.assertIn("missing guide anchor", wrong)
        self.assertIn("missing guide page", wrong)

    def test_local_pictures_are_files_rather_than_program_pages(self):
        self.write("docs/guide.md", '# Start\n\n![A dot](guide/pictures/dot.svg)\n')
        self.write("docs/guide/pictures/dot.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>')
        self.assertEqual(read_blocks(self.root)[3], [])
        self.write("docs/guide.md", '# Start\n\n![Lost](guide/pictures/missing.png)\n')
        self.assertTrue(any("missing guide file" in line for line in read_blocks(self.root)[3]))

    def test_file_backed_examples_grant_headless_only_to_tests(self):
        self.write("workspace.blood", 'Workspace { toolchain: "0.0.30" }')
        self.write("package.lock", "a test lock")
        for name in ("sack", "headless"):
            self.write(f"engine/{name}/package.blood", f'Package {{ name: "{name}", deps: [] }}')
        with patch("guide.ROOT", str(self.root)):
            folder = self.root / "file-program"
            workspace(folder, {"files_tests": 'namespace guide.files\ntest "files" { headless.files()? }'})
            manifest = (folder / "guide/package.blood").read_text(encoding="utf-8")
            self.assertIn("    caps: []\n", manifest)
            self.assertIn("test_caps: [.Fs, .Stdio, .Env, .Scheduler]", manifest)
            self.assertIn('test_deps: [Dep { name: "headless", caps:', manifest)
            self.assertNotRegex(manifest, r'(?m)^    deps: \[[^\n]*name: "headless"')
            pure = self.root / "pure-program"
            workspace(pure, {"pure_tests": 'namespace guide.pure\ntest "pure" { assert true }'})
            self.assertNotIn("test_caps:", (pure / "guide/package.blood").read_text(encoding="utf-8"))

    def test_search_words_are_hidden_even_on_unselected_pages(self):
        self.write("docs/guide.md", program("chosen"))
        page = self.write("docs/guide/hints.md", "# A passage\n\n<!-- find: hidden keyhole. -->\n")
        self.assertEqual(read_blocks(self.root, only={"chosen"})[3], [])
        page.write_text("# A passage\n\nFind: hidden keyhole.\n", encoding="utf-8")
        wrong = "\n".join(read_blocks(self.root, only={"chosen"})[3])
        self.assertIn("docs/guide/hints.md:3: visible Find:", wrong)
        self.assertIn("<!-- find: ... -->", wrong)


if __name__ == "__main__":
    unittest.main()
