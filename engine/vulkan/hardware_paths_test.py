import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hardware_paths import compare, pfm, quality


def picture(path, values):
    path.write_bytes(b'PF\n2 1\n-1\n' + struct.pack('<6f', *values))


class HardwarePaths(unittest.TestCase):
    def test_equal_radiance_passes_and_a_changed_picture_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder) / 'a.pfm', Path(folder) / 'b.pfm'
            picture(a, [1, 2, 3, 4, 5, 6])
            picture(b, [1, 2, 3, 4, 5, 6])
            self.assertEqual(quality(a, b)['relative_rgb_l1'], 0)
            picture(b, [1.1, 2.2, 3.3, 4.4, 5.5, 6.6])
            with self.assertRaisesRegex(ValueError, 'HDR differs'):
                quality(a, b)

    def test_invalid_radiance_is_not_a_good_comparison(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bad.pfm'
            picture(path, [1, 2, 3, float('nan'), 5, 6])
            with self.assertRaisesRegex(ValueError, 'non-finite'):
                pfm(path)

    def test_six_pairs_alternate_and_a_small_gain_stops_expansion(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / 'hardware-source.json').write_text(json.dumps({'dirty': False, 'commit': 'test'}))
            def sample(_folder, mode, *_args):
                return {'mode': mode, 'device': 'test GPU', 'frames': [{'paths_ms': 10 if mode == 'trees' else 8,
                        'scene_ms': 1, 'frame_ms': 20}]}
            with patch('hardware_paths.invoke', side_effect=sample), patch('hardware_paths.quality', return_value={}):
                self.assertEqual(compare(folder, folder / 'results', 'test', 6), 3)
            result = json.loads((folder / 'results/results.json').read_text())
            self.assertEqual(result['order'], ['trees', 'card', 'card', 'trees'] * 3)
            self.assertEqual(result['status'], 'stop: below 2x')
            self.assertAlmostEqual(result['speedup'], 11 / 9)


if __name__ == '__main__':
    unittest.main()
