import unittest
from frame_clocks import parse_clock

class Clocks(unittest.TestCase):
    def test_numeric_fields_and_unavailable_sensor(self):
        value=parse_clock('2027/01/02 02:16:02.332, P8, 210, 210, 405, 41.98, 5')
        self.assertEqual(value['state'],'P8');self.assertEqual(value['graphics_mhz'],210)
        self.assertEqual(value['watts'],41.98);self.assertGreater(value['at'],0)
        self.assertIsNone(parse_clock('2027/01/02 02:16:02.332, P8, N/A, 210, 405, 41.98, 5')['graphics_mhz'])
    def test_partial_or_bad_clock_rows_are_not_silent(self):
        for line in ['partial','wrong, P8, 210, 210, 405, 41.98, 5']:
            with self.assertRaises((AssertionError,ValueError)):parse_clock(line)

if __name__=='__main__':unittest.main()
