import json
from pathlib import Path
import tempfile
import unittest

from compare import pictures
from games_test import write_png


class Comparisons(unittest.TestCase):
    def test_a_missing_game_does_not_hide_the_other_comparisons(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            reference, actual = root / 'reference', root / 'actual'
            reference.mkdir()
            actual.mkdir()
            for name in ('harbour', 'cube'):
                for destination in (reference, actual):
                    write_png(destination / f'{name}.png', [255, 0, 0, 255, 0, 255, 0, 255])
            output = root / 'comparison.json'
            self.assertEqual(pictures(reference, actual, output), 1)
            results = json.loads(output.read_text())
            self.assertEqual(results['swarm']['status'], 'failed')
            self.assertEqual(results['harbour']['status'], 'passed')
            self.assertEqual(results['cube']['status'], 'passed')


if __name__ == '__main__':
    unittest.main()
