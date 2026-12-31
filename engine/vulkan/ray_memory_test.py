import unittest

from ray_memory import accounting


class RayMemory(unittest.TestCase):
    def test_requirements_resource_sizes_and_block_peaks_are_separate(self):
        trace = ['memory 1 67108864 0', 'memory 2 67108864 1',
                 'raysizes 4096 2048 1024 : 1 4 : 12 0', 'rays 3 4 0 4096 1',
                 'rays 5 6 0 8192 0', 'buffer 7 3072 131104', 'buffer 8 128 655360',
                 'c 1 raybuild 0 4 0 0 5 10 : 2 : 0 : 0',
                 'destroy 3', 'destroy 5', 'destroy 7', 'destroy 8', 'freememory 1', 'freememory 2']
        result = accounting(trace)
        self.assertEqual(result['peak_vulkan_allocation_bytes'], 134217728)
        self.assertEqual(result['peak_acceleration_bytes'], 12288)
        self.assertEqual(result['peak_body_bytes'], 4096)
        self.assertEqual(result['peak_scene_bytes'], 8192)
        self.assertEqual(result['peak_scratch_buffer_bytes'], 3072)
        self.assertEqual(result['peak_instance_buffer_bytes'], 128)
        self.assertEqual(result['largest_build_scratch_requirement'], 2048)
        self.assertEqual(result['most_instances'], 2)

    def test_an_incomplete_allocation_ledger_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'did not close'):
            accounting(['memory 1 4096 0'])
        with self.assertRaisesRegex(ValueError, 'unrecorded'):
            accounting(['freememory 1'])


if __name__ == '__main__':
    unittest.main()
