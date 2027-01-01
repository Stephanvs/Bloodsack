import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('no_loader', Path(__file__).with_name('no-vulkan-loader.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class LoaderResults(unittest.TestCase):
    def good(self):
        return [{'mode': 'no-gpu', 'exit': 0, 'output': 'STARTED without opening graphics\n'},
                {'mode': 'native', 'exit': 0, 'output': 'FRIENDLY missing Vulkan loader\n'}]

    def linked(self):
        return [{'mode': mode, 'exit': 127, 'output': 'native-startup: error while loading shared libraries: libvulkan.so.1: cannot open shared object file: No such file or directory\n'} for mode in ['no-gpu', 'native']]

    def test_linking_the_loader_is_always_a_failure(self):
        with self.assertRaises(ValueError):
            module.classify(self.linked())

    def test_both_friendly_startup_modes_pass(self):
        self.assertEqual(module.classify(self.good()), 'passed')

    def test_missing_one_mode_cannot_pass(self):
        for runs in [[], self.good()[:1], list(reversed(self.good()))]:
            with self.assertRaises(ValueError):
                module.classify(runs)

    def test_a_crash_or_an_unrelated_missing_library_cannot_pass(self):
        for code, text in [(-11, 'crashed'), (127, 'error while loading shared libraries: libSDL3.so'), (0, 'no marker')]:
            runs = self.linked()
            runs[0] = {'mode': 'no-gpu', 'exit': code, 'output': text}
            with self.assertRaises(ValueError):
                module.classify(runs)


if __name__ == '__main__':
    unittest.main()
