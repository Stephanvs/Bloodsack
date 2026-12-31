import unittest

from everywhere import DEP, named, with_backend


class ExistingBackend(unittest.TestCase):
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
