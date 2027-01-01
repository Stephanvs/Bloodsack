import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('native_compare', Path(__file__).with_name('native-compare.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PictureLimits(unittest.TestCase):
    def test_existing_first_light_limits_are_unchanged(self):
        plain = (1000, 1, bytes(3000))
        near = (1000, 1, bytes([6]) * 3000)
        self.assertTrue(module.difference(plain, near)['within_first_light_limits'])
        changed = bytearray(3000)
        changed[0] = 7
        self.assertTrue(module.difference(plain, (1000, 1, changed))['within_first_light_limits'])
        changed[3] = 7
        self.assertFalse(module.difference(plain, (1000, 1, changed))['within_first_light_limits'])

    def test_metrics_keep_small_backend_differences_visible(self):
        report = module.difference((1, 1, bytes([0, 0, 0])), (1, 1, bytes([1, 2, 3])))
        self.assertEqual(report['max_rgb_delta'], 3)
        self.assertEqual(report['changed_channels'], 3)
        self.assertEqual(report['mean_rgb_error'], 2)
        self.assertEqual(report['pixels_over_6'], 0)
        with self.assertRaises(ValueError):
            module.difference((1, 1, bytes(3)), (2, 1, bytes(6)))


if __name__ == '__main__':
    unittest.main()
