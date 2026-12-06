"""Round-trip and validation tests for the .pix format.

    python3 tools/test_pixfmt.py
"""

import struct
import sys
import unittest

import pixfmt

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (216, 30, 74)


class TestRoundTrip(unittest.TestCase):
    def test_single_frame(self):
        frame = [0, 0, 1, 1]
        blob = pixfmt.encode([frame], 2, 2, [BLACK, WHITE])
        pix = pixfmt.decode(blob)
        self.assertEqual((pix.width, pix.height), (2, 2))
        self.assertEqual(pix.frame_count, 1)
        self.assertEqual(pix.delay_ms, 120)
        self.assertEqual(pix.frames[0], (0, 0, 1, 1))
        self.assertEqual(pix.blob_size, len(blob))

    def test_palette_survives_rgb565(self):
        blob = pixfmt.encode([[0]], 1, 1, [RED])
        pix = pixfmt.decode(blob)
        back = pixfmt.to_rgb565(*pix.palette[0])
        self.assertEqual(back, pixfmt.to_rgb565(*RED))

    def test_animation_and_delay(self):
        frames = [[0] * 4, [1] * 4, [0, 1, 0, 1]]
        blob = pixfmt.encode(frames, 2, 2, [BLACK, WHITE], delay_ms=250)
        pix = pixfmt.decode(blob)
        self.assertEqual(pix.frame_count, 3)
        self.assertEqual(pix.delay_ms, 250)
        self.assertEqual(pix.frames[2], (0, 1, 0, 1))

    def test_offsets_point_at_frames(self):
        frames = [[0] * 4, [1] * 4]
        blob = pixfmt.encode(frames, 2, 2, [BLACK, WHITE])
        # table follows the 2-colour palette
        table = pixfmt.HEADER_SIZE + 2 * 2
        first, second = struct.unpack_from("<II", blob, table)
        self.assertEqual(blob[first : first + 2], bytes((4, 0)))
        self.assertEqual(blob[second : second + 2], bytes((4, 1)))

    def test_16_colours(self):
        palette = [(i * 16, 255 - i * 16, (i * 37) % 256) for i in range(16)]
        frame = list(range(16))
        pix = pixfmt.decode(pixfmt.encode([frame], 4, 4, palette))
        self.assertEqual(len(pix.palette), 16)
        self.assertEqual(pix.frames[0], tuple(range(16)))


class TestCompression(unittest.TestCase):
    def test_flat_frame_is_two_bytes_per_run(self):
        blob = pixfmt.encode([[3] * 1024], 32, 32, [BLACK, WHITE, RED, (10, 20, 30)])
        pix = pixfmt.decode(blob)
        self.assertEqual(pix.frames[0], (3,) * 1024)
        # header + 4*2 palette + 4 offset + 5 runs of (count, index)
        self.assertEqual(len(blob), 13 + 8 + 4 + 5 * 2)

    def test_runs_cap_at_255(self):
        frame = [1] * 600
        blob = pixfmt.encode([frame], 30, 20, [BLACK, WHITE])
        pix = pixfmt.decode(blob)
        self.assertEqual(sum(1 for i in pix.frames[0] if i == 1), 600)

    def test_alternating_is_worst_case(self):
        frame = [i % 2 for i in range(16 * 16)]
        blob = pixfmt.encode([frame], 16, 16, [BLACK, WHITE])
        self.assertEqual(blob[-256 * 2 :].__len__(), 512)


class TestValidation(unittest.TestCase):
    def test_bad_magic(self):
        blob = bytearray(pixfmt.encode([[0]], 1, 1, [BLACK]))
        blob[0] = ord("X")
        with self.assertRaises(pixfmt.PixError):
            pixfmt.decode(bytes(blob))

    def test_bad_version(self):
        blob = bytearray(pixfmt.encode([[0]], 1, 1, [BLACK]))
        blob[4] = 2
        with self.assertRaises(pixfmt.PixError):
            pixfmt.decode(bytes(blob))

    def test_truncated_payload(self):
        blob = pixfmt.encode([[0, 1, 0, 1]], 2, 2, [BLACK, WHITE])
        with self.assertRaises(pixfmt.PixError):
            pixfmt.decode(blob[:-1])

    def test_index_out_of_palette(self):
        blob = bytearray(pixfmt.encode([[0, 0, 0, 0]], 2, 2, [BLACK, WHITE]))
        blob[-1] = 9
        with self.assertRaises(pixfmt.PixError):
            pixfmt.decode(bytes(blob))

    def test_run_overflow(self):
        blob = bytearray(pixfmt.encode([[0, 0, 0, 0]], 2, 2, [BLACK]))
        blob[-2] = 200  # claim 200 pixels of a 4-pixel frame
        with self.assertRaises(pixfmt.PixError):
            pixfmt.decode(bytes(blob))

    def test_offset_out_of_range(self):
        blob = bytearray(pixfmt.encode([[0] * 4], 2, 2, [BLACK]))
        table = pixfmt.HEADER_SIZE + 2
        struct.pack_into("<I", blob, table, 0xFFFFFF)
        with self.assertRaises(pixfmt.PixError):
            pixfmt.decode(bytes(blob))

    def test_encode_rejects_wrong_pixel_count(self):
        with self.assertRaises(pixfmt.PixError):
            pixfmt.encode([[0, 0, 1]], 2, 2, [BLACK, WHITE])

    def test_encode_rejects_index_out_of_range(self):
        with self.assertRaises(pixfmt.PixError):
            pixfmt.encode([[0, 2]], 2, 1, [BLACK, WHITE])

    def test_encode_rejects_bad_palette_size(self):
        with self.assertRaises(pixfmt.PixError):
            pixfmt.encode([[0]], 1, 1, [BLACK] * 17)
        with self.assertRaises(pixfmt.PixError):
            pixfmt.encode([[0]], 1, 1, [])

    def test_encode_rejects_too_many_frames(self):
        with self.assertRaises(pixfmt.PixError):
            pixfmt.encode([[0]] * 256, 1, 1, [BLACK])


class TestDocumentedExample(unittest.TestCase):
    """The hexdump in docs/PIXEL-FORMAT.md must match real output."""

    def test_2x2_example(self):
        blob = pixfmt.encode([[0, 0, 1, 1]], 2, 2, [BLACK, WHITE], delay_ms=120)
        expected = bytes.fromhex(
            "50 49 58 31"  # PIX1
            " 01"  # version
            " 02 00"  # width
            " 02 00"  # height
            " 01"  # frame count
            " 78 00"  # 120 ms
            " 02"  # palette count
            " 00 00"  # black
            " ff ff"  # white
            " 15 00 00 00"  # frame 0 at byte 21
            " 02 00"  # 2 px of index 0
            " 02 01"  # 2 px of index 1
        )
        self.assertEqual(blob, expected)
        self.assertEqual(len(blob), 25)


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False, verbosity=2).result.wasSuccessful() else 1)
