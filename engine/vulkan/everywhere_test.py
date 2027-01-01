import unittest
from unittest.mock import patch

from everywhere import DEP, named, test_environment, with_backend


class ExistingBackend(unittest.TestCase):
    def test_driver_policy_tests_keep_their_own_backend_and_fallback_options(self):
        with patch.dict('os.environ', {'BLOODSACK_GPU': 'vulkan-step'}):
            for package in ['engine/vulkan', 'engine/vulkan/', r'engine\vulkan', 'vulkan']:
                self.assertNotIn('BLOODSACK_GPU', test_environment(package))
                self.assertNotIn('BLOODSACK_GPU', test_environment(package, step=True))
            self.assertEqual(test_environment('examples/gallery')['BLOODSACK_GPU'], 'vulkan')
            self.assertEqual(test_environment('examples/gallery', step=True)['BLOODSACK_GPU'], 'vulkan-step')

    def test_existing_backend_is_not_stacked_twice(self):
        source = 'provide { platform.Plain, vulkan.Backend, paths.Traced } { draw() }'
        self.assertEqual(named(source, 'vulkan.Backend'), source)
        traced = named(source, 'vulkan.Libraries, vulkan.Traced("log"), vulkan.Beside')
        self.assertEqual(traced.count('vulkan.Beside'), 1)
        self.assertNotIn('vulkan.Backend', traced)
        self.assertIn('vulkan.Traced("log")', traced)

    def test_existing_dependency_keeps_its_capability_grant(self):
        platform = '        Dep { name: "platform", allow_ffi: true }\n'
        package = 'Package {\n    deps: [\n' + platform + DEP + '    ]\n}'
        self.assertEqual(with_backend(package, platform), package)
        plain = package.replace(DEP, '')
        self.assertEqual(with_backend(plain, platform), package)


if __name__ == '__main__':
    unittest.main()
