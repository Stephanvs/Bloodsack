"""The pass-owner guard must catch both cross-package and same-package interception."""
import unittest

from pass_owners import check


class PassOwners(unittest.TestCase):
    def test_foreign_match_and_comparison(self):
        for dispatch in ('match f.name { "opaque" => draw() _ => forward() }',
                         'match f.name { x if x == render.OPAQUE => draw() _ => forward() }',
                         'if f.name != "opaque" { forward() }; draw()'):
            sources = {
                'base': 'namespace render\nconst OPAQUE: str = "opaque"\nlayer Standard: Passes { fn list(mut p: Plan) { p.pass("opaque") } }',
                'other': 'namespace light\nlayer Dynamic: render.Passes { fn run(mut f: render.Frame) { ' + dispatch + ' } }',
            }
            errors, _ = check(sources)
            self.assertTrue(any('light.Dynamic.run' in e and 'opaque' in e for e in errors), errors)

    def test_same_package_is_not_the_same_layer(self):
        source = '''namespace lens
layer Lens: render.Passes { fn list(mut p: render.Plan) { p.pass("lens_rays") } }
layer SceneReflections: render.Passes { fn run(mut f: render.Frame) { if f.name == "lens_rays" { draw() } } }
'''
        errors, _ = check({'lens': source})
        self.assertTrue(any('lens.SceneReflections.run' in e for e in errors), errors)

    def test_own_replacement_conditional_names_and_catalog(self):
        source = '''namespace effects
layer Draw: render.Passes {
fn list(mut p: render.Plan) {
    p.replace("foreign", "own", .{})
    p.pass(if ready { "one" } else { "two" })
    let name = Catalog.name()
    p.pass(name)
}
fn run(mut f: render.Frame) {
    if f.name == "own" { draw() }
    if f.name == "one" { draw() }
    if f.name != Catalog.name() { forward() }
    // if f.name == "foreign" { bad() }
}
}
'''
        self.assertEqual(check({'effects': source})[0], [])

    def test_prefix_cannot_take_a_pass_from_another_layer(self):
        sources = {
            'a': 'namespace a\nlayer A: render.Passes { fn list(mut p: render.Plan) { p.pass("wide own") }; fn run(mut f: render.Frame) { if f.name.starts_with("wide ") { draw() } } }',
            'b': 'namespace b\nlayer B: render.Passes { fn list(mut p: render.Plan) { p.pass("wide foreign") } }',
        }
        errors, _ = check(sources)
        self.assertTrue(any('wide foreign' in e for e in errors), errors)


if __name__ == '__main__':
    unittest.main()
