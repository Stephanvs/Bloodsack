"""Compiler-free regression for the provider-evidence growth guard."""
import unittest

from layer_edges import check


class LayerEdges(unittest.TestCase):
    def test_prepares_reintroduced(self):
        source = """namespace render
service Passes { fn run(); }
service Prepares { fn prepare(); }
layer Screen(how: Options): Passes, Prepares needs { Passes, Prepares } {}
"""
        error, = check({"engine/render/x.blood": source}, {})
        self.assertIn("render.Screen wraps render.Passes, render.Prepares", error)
        self.assertEqual(check({"engine/render/x.blood": source.replace(", Prepares", "")}, {}), [])

    def test_bundle_does_not_hide_an_edge(self):
        source = """namespace render
service Passes { fn run(); }
service Prepares { fn prepare(); }
bundle Both = { Passes, Prepares }
layer Screen: Both needs { Both } {}
"""
        self.assertEqual(len(check({"engine/render/x.blood": source}, {})), 1)

    def test_text_comments_and_other_services(self):
        source = '''namespace render
// layer Bad: A, B needs { A, B } {}
const DOC: str = "layer Bad: A, B needs { A, B } {}"
layer Fine: Passes, Shelf needs { Passes, gpu.Driver } {}
'''
        self.assertEqual(check({"engine/render/x.blood": source}, {}), [])

    def test_exception_cannot_grow_or_outlive_the_pair(self):
        key = ("engine/x.blood", "render.Old")
        known = {key: (frozenset({"render.A", "render.B"}), "A fixed backend pair.")}
        source = "namespace render\nlayer Old: render.A, render.B needs { render.A, render.B } {}"
        self.assertEqual(check({key[0]: source}, known), [])
        self.assertTrue(check({key[0]: source.replace("render.B", "render.C")}, known))
        self.assertIn("stale", check({key[0]: source.replace(", render.B", "")}, known)[0])


if __name__ == "__main__":
    unittest.main()
