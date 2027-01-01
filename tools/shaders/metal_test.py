import unittest
from metal import inject, quoted, remap, shader_file


def parameter(name, kind, slot, space=0):
    return {'name': name, 'binding': {'index': slot, 'space': space}, 'type': {'kind': kind}}


class Metal(unittest.TestCase):
    def test_shader_functions_follow_their_generated_part_and_test_suffix(self):
        def function(name):
            return f'pub fn {name}() -> gpu.Shader {{\n    gpu.Shader {{\n        samplers: 1\n    }}\n}}\n'
        sources = {'shaders.blood': function('a'), 'shaders_2.blood': function('b'),
                   'shaders_2_tests.blood': function('c')}
        self.assertEqual(shader_file(sources, 'b', False)[0], 'shaders_2.blood')
        self.assertEqual(shader_file(sources, 'c', True)[0], 'shaders_2_tests.blood')
        with self.assertRaisesRegex(ValueError, 'expected one ordinary shader'):
            shader_file(sources, 'c', False)
        sources['shaders_3.blood'] = function('b')
        with self.assertRaisesRegex(ValueError, 'expected one ordinary shader'):
            shader_file(sources, 'b', False)

    def test_buffers_follow_uniforms_and_textures_keep_their_own_slots(self):
        facts = {'parameters': [parameter('step', 'constantBuffer', 0, 2), parameter('source', 'resource', 2),
                                parameter('output', 'resource', 1, 1), parameter('picture', 'resource', 0, 1)]}
        counts = dict(uniforms=1, buffers=1, samplers=1, textures=1, write_textures=1, write_buffers=1)
        source = 'Step* step_1 [[buffer(0)]], float* source_0 [[buffer(2)]], float* output_0 [[buffer(1)]], texture2d<float> picture_0 [[texture(0)]]'
        code = remap(source, facts, 'compute', counts)
        self.assertIn('source_0 [[buffer(1)]]', code)
        self.assertIn('output_0 [[buffer(2)]]', code)
        self.assertIn('step_1 [[buffer(0)]]', code)
        self.assertIn('picture_0 [[texture(2)]]', code)
        facts['parameters'][2] = {'name': 'output', 'type': {'kind': 'resource'}, 'bindings': [
            {'kind': 'constantBuffer', 'space': 1, 'index': 1}, {'kind': 'unorderedAccess', 'index': 0, 'count': 0}]}
        self.assertIn('output_0 [[buffer(2)]]', remap(source, facts, 'compute', counts))

    def test_names_and_unknown_resources(self):
        facts = {'parameters': [parameter('from_', 'resource', 0), parameter('scene', 'constantBuffer', 0),
                                parameter('scene_instances', 'resource', 0)]}
        counts = dict(uniforms=2, buffers=1, samplers=1, textures=0, write_textures=0, write_buffers=0)
        code = remap('#line 1 "private/path"\nsampler from_sampler_1 [[sampler(0)]]', facts, 'fragment', counts)
        self.assertNotIn('private/path', code)
        self.assertIn('from_sampler_1 [[sampler(0)]]', code)
        split = {'parameters': [{'name': 'from_', 'type': {'kind': 'resource'}, 'bindings': [
            {'kind': 'shaderResource', 'space': 2, 'index': 0}, {'kind': 'samplerState', 'space': 2, 'index': 0}]}]}
        self.assertIn('[[sampler(0)]]', remap('sampler from_sampler_1 [[sampler(0)]]', split, 'fragment', counts))
        counts['samplers'] = 0
        self.assertIn('[[buffer(2)]]', remap('Item* scene_instances_0 [[buffer(0)]]', facts, 'vertex', counts))
        with self.assertRaisesRegex(ValueError, 'unknown Metal resource'):
            remap('Item* missing_0 [[buffer(0)]]', facts, 'vertex', counts)

    def test_optional_injection_is_repeatable_and_keeps_other_targets(self):
        source = '// original stamp\nnamespace x\npub fn v() -> gpu.Shader {\n    gpu.Shader {\n        name: "v", dxil: [1], spirv: [2], wgsl: "web code"\n    }\n}\n'
        entries = [('v', 'vertex float4 v() { return 0; }', '')]
        made = inject(source, entries)
        self.assertEqual(inject(made, entries), made)
        self.assertIn('dxil: [1], spirv: [2], wgsl: "web code"', made)
        self.assertEqual(inject(source, [('v', '', 'GetDimensions is unsupported')]).count('GetDimensions is unsupported'), 1)
        self.assertEqual(quoted('$x\n"'), '"$$x\\n\\""')


if __name__ == '__main__':
    unittest.main()
