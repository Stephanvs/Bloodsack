"""Guard the actual browser layer table against drawing families without preparation.

python tools/web/layer_inventory_test.py
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]

WEB = {
    'rays.Tracing': ('engine/rays/tracing.blood', 'Tracing'),
    'lens.SceneReflections': ('engine/lens/scene_rays.blood', 'SceneReflections'),
    'light2.Lamps': ('engine/light2/lamps.blood', 'Lamps'),
    'light.Dynamic': ('engine/light/light.blood', 'Dynamic'),
    'air.Outdoors': ('engine/air/outdoors.blood', 'Outdoors'),
    'lens.Film': ('engine/lens/passes.blood', 'Lens'),
    'ground.Show': ('engine/ground/ground.blood', 'Show'),
    'liquid.Show': ('engine/liquid/look.blood', 'Show'),
    'scenery.Scenery': ('engine/scenery/passes.blood', 'Scenery'),
    'screen.Screen': ('engine/screen/screen.blood', 'Screen'),
    '_glazes.Ready': ('engine/glazes/sprites.blood', 'Prepared'),
    'sack_probe.Captioned': ('engine/web/captions.blood.in', 'CaptionPrograms'),
}
NATIVE = {
    'paths.Traced': ('engine/paths/tracer.blood', 'Traced'),
    'vgeo.Clustered': ('engine/vgeo/clustered.blood', 'Clustered'),
    'screen.Over': ('engine/screen/screen.blood', 'Over'),
}


class BrowserInventory(unittest.TestCase):
    def inventory(self, name, file, layer):
        source = (ROOT / file).read_text(encoding='utf-8')
        found = re.search(r'pub layer ' + layer + r'\b([^{}\n]+) needs \{([^}]+)\}\s*\{(.*?)\n\}', source, re.S)
        self.assertIsNotNone(found, f'{name}: declaration not found')
        provided, needed = found[1], found[2]
        self.assertIn('render.Passes', provided, f'{name}: drawing needs an inventory')
        self.assertIn('render.Passes', needed, f'{name}: forward the inventory chain')
        self.assertRegex(found[3], r'fn prepare\(mut p: render.Preparation\)')
        self.assertIn('render.Passes.prepare(mut p)', found[3])
        self.assertRegex(found[3], r'\b(?:prepare_[a-z_]+|p\.(?:draw|compute))\(', f'{name}: name its own programs')

    def test_registered_drawing_layers_supply_preparation(self):
        table = (ROOT / 'tools/sack/web_layers.blood').read_text(encoding='utf-8')
        names = re.findall(r'WebLayer\s*\{\s*name:\s*"([^"]+)"', table)
        sources = WEB
        self.assertEqual(set(names), set(sources), 'audit each new browser drawing layer')
        film = (ROOT / 'engine/lens/passes.blood').read_text(encoding='utf-8')
        self.assertRegex(film, r'pub bundle Film\s*=\s*\{\s*Held,\s*Lens\s*\}')
        generated = (ROOT / 'tools/sack/glaze_compile.blood').read_text(encoding='utf-8')
        self.assertIn('pub bundle Ready = { Contents, glazes.Prepared }', generated)
        captions = (ROOT / 'engine/web/captions.blood.in').read_text(encoding='utf-8')
        self.assertIn('pub bundle Captioned = { CaptionPrograms, CaptionDrawing }', captions)
        for name in names:
            with self.subTest(layer=name):
                file, layer = sources[name]
                self.inventory(name, file, layer)

    def test_native_optional_drawing_layers_supply_preparation(self):
        for name, (file, layer) in NATIVE.items():
            with self.subTest(layer=name):
                self.inventory(name, file, layer)

    def test_new_engine_frame_layers_require_an_inventory_audit(self):
        found = set()
        for file in (ROOT / 'engine').glob('*/*.blood'):
            if file.name.endswith('_tests.blood') or 'refusals' in file.parent.name:
                continue
            source = file.read_text(encoding='utf-8')
            namespace = re.search(r'^namespace (\w+)', source, re.M)
            if not namespace:
                continue
            for layer in re.finditer(r'^pub layer (\w+)([^\n]+)', source, re.M):
                head = layer[2].split('needs')[0]
                if 'render.Passes' in head:
                    found.add(namespace[1] + '.' + layer[1])
        expected = set()
        for file, layer in list(WEB.values()) + list(NATIVE.values()):
            if not file.endswith('.blood'):
                continue
            source = (ROOT / file).read_text(encoding='utf-8')
            namespace = re.search(r'^namespace (\w+)', source, re.M)[1]
            expected.add(namespace + '.' + layer)
        self.assertEqual(found, expected, 'audit each engine frame layer, including native-only layers')

    def test_cloth_and_soft_bodies_use_ordinary_model_drawing(self):
        # soft owns CPU simulation only. Its example converts cloth and blocks to render.Model.
        source = '\n'.join(p.read_text(encoding='utf-8') for p in (ROOT / 'engine/soft').glob('*.blood') if not p.name.endswith('_tests.blood'))
        self.assertNotRegex(source, r'\b(?:gpu\.|render\.Passes)')
        picture = (ROOT / 'examples/soft_check/picture.blood').read_text(encoding='utf-8')
        self.assertIn('-> render.Model', picture)
        self.assertIn('r.add_model(', picture)


if __name__ == '__main__':
    unittest.main()
