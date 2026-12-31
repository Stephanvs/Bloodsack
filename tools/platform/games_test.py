"""The image comparison must refuse a broken render as well as accept the same picture."""
import struct
import tempfile
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import zlib

from games import capture, compare, png


def write_png(path, pixels, filter_kind=0):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    # One row, two pixels. Its previous row is zero, so Paeth is the left pixel.
    encoded = bytearray(pixels)
    for i in range(len(pixels)):
        left = pixels[i - 4] if i >= 4 else 0
        predictor = left if filter_kind in (1, 4) else left // 2 if filter_kind == 3 else 0
        encoded[i] = (pixels[i] - predictor) & 255
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes([filter_kind]) + encoded)) + chunk(b"IEND", b""))


class Pictures(unittest.TestCase):
    def test_flat_colour_may_round_one_byte_differently(self):
        with tempfile.TemporaryDirectory() as folder:
            reference, other = Path(folder) / 'reference.png', Path(folder) / 'other.png'
            write_png(reference, [26, 26, 36, 255] * 2)
            write_png(other, [25, 25, 36, 255] * 2)
            result = compare(other, reference)
            self.assertEqual(result['flat_interiors'], {'pixels': 2, 'max_channel_error': 1})
            self.assertEqual(result['interior']['mean_rgb_error_beyond_flat_rounding'], 0)

    def test_two_bytes_on_one_flat_pixel_fail_even_when_the_average_is_small(self):
        with tempfile.TemporaryDirectory() as folder:
            reference, other = Path(folder) / 'reference.png', Path(folder) / 'other.png'
            write_png(reference, [26, 26, 36, 255] * 2)
            write_png(other, [24, 26, 36, 255, 26, 26, 36, 255])
            with self.assertRaisesRegex(ValueError, 'flat interior differs.*2, limit 1'):
                compare(other, reference)

    def test_captures_leave_video_driver_selection_to_the_host_and_the_caller(self):
        for choices in ({}, {'SDL_VIDEO_DRIVER': 'wayland', 'SDL_VIDEODRIVER': 'x11'}):
            with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, choices, clear=True):
                with patch('games.capture_game', return_value={'size': [320, 180], 'fixed_steps': 3}) as run:
                    capture(Path(folder))
                for call in run.call_args_list:
                    env = call.args[-1]
                    self.assertEqual({key: env[key] for key in ('SDL_VIDEO_DRIVER', 'SDL_VIDEODRIVER') if key in env}, choices)

    def test_one_failed_capture_keeps_later_games_and_a_result_for_each(self):
        with tempfile.TemporaryDirectory() as folder:
            def game(output, name, *_):
                if name == 'swarm':
                    raise ValueError('injected pipeline failure')
                return {'size': [320, 180], 'fixed_steps': 3}
            with patch('games.capture_game', side_effect=game) as run:
                with self.assertRaisesRegex(ValueError, 'every game was attempted'):
                    capture(Path(folder))
            self.assertEqual([call.args[1] for call in run.call_args_list], ['swarm', 'harbour', 'cube'])
            results = json.loads((Path(folder) / 'results.json').read_text())
            self.assertEqual(results['swarm']['status'], 'failed')
            self.assertEqual(results['harbour']['status'], 'passed')
            self.assertEqual(results['cube']['status'], 'passed')

    def test_equal_pixels_survive_every_png_filter(self):
        with tempfile.TemporaryDirectory() as folder:
            reference = Path(folder) / "reference.png"
            write_png(reference, [15, 60, 200, 255, 100, 25, 80, 255])
            for kind in range(5):
                other = Path(folder) / f"filter-{kind}.png"
                write_png(other, [15, 60, 200, 1, 100, 25, 80, 1], kind)
                result = compare(other, reference)
                self.assertEqual(result["mean_rgb_error"], 0)
                self.assertEqual(result["pixels_over_12"], 0)

    def test_a_missing_red_pixel_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            reference, broken = Path(folder) / "reference.png", Path(folder) / "broken.png"
            write_png(reference, [255, 0, 0, 255, 0, 255, 0, 255])
            write_png(broken, [0, 0, 0, 255, 0, 255, 0, 255])
            with self.assertRaisesRegex(ValueError, "pictures differ"):
                compare(broken, reference)

    def test_a_damaged_png_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "damaged.png"
            write_png(path, [0] * 8)
            data = bytearray(path.read_bytes())
            data[29] ^= 1
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "damaged"):
                png(path)

    def test_a_truncated_png_has_a_reportable_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'truncated.png'
            path.write_bytes(b'\x89PNG\r\n\x1a\n\0')
            with self.assertRaisesRegex(ValueError, 'damaged PNG'):
                png(path)


if __name__ == "__main__":
    unittest.main()
