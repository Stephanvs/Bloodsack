"""Guard the actual browser layer table against drawing families without preparation.

python tools/web/layer_inventory_test.py
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]


class BrowserInventory(unittest.TestCase):
    def test_registered_drawing_layers_supply_preparation(self):
        table = (ROOT / 'tools/sack/web_layers.blood').read_text(encoding='utf-8')
        names = re.findall(r'WebLayer\s*\{\s*name:\s*"([^"]+)"', table)
        sources = {
            'light2.Lamps': ('engine/light2/lamps.blood', 'Lamps'),
            'light.Dynamic': ('engine/light/light.blood', 'Dynamic'),
            'lens.Film': ('engine/lens/passes.blood', 'Lens'),
            'ground.Show': ('engine/ground/ground.blood', 'Show'),
            'screen.Screen': ('engine/screen/screen.blood', 'Screen'),
            '_glazes.Ready': ('engine/glazes/sprites.blood', 'Prepared'),
            'sack_probe.Captioned': ('engine/web/captions.blood.in', 'CaptionPrograms'),
        }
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
                source = (ROOT / file).read_text(encoding='utf-8')
                found = re.search(r'pub layer ' + layer + r'\b([^{}\n]+) needs \{([^}]+)\}\s*\{(.*?)\n\}', source, re.S)
                self.assertIsNotNone(found, f'{name}: declaration not found')
                provided, needed = found[1], found[2]
                self.assertIn('render.Prepares', provided, f'{name}: drawing needs an inventory')
                self.assertIn('render.Prepares', needed, f'{name}: forward the inventory chain')
                self.assertRegex(found[3], r'fn prepare\(mut p: render.Preparation\)')
                self.assertIn('render.Prepares.prepare(mut p)', found[3])
                self.assertRegex(found[3], r'\b(?:prepare_[a-z_]+|p\.(?:draw|compute))\(', f'{name}: name its own programs')


if __name__ == '__main__':
    unittest.main()
