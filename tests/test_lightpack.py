"""Exercise KL03 framing and size limits with small in-memory planes."""
from io import BytesIO
from pathlib import Path
from struct import pack
import sys
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lightpack


def frame(encoded):
    return pack("<I", len(encoded)) + encoded


class LightPackTest(unittest.TestCase):
    plane = bytes(range(256)) * 16
    encoded = zlib.compress(plane)
    record = frame(encoded)

    def test_round_trip(self):
        with patch.object(lightpack, "SIZES", (len(self.plane),) * 42):
            stream = BytesIO(lightpack.PACKED + self.record * 42)
            self.assertEqual(list(lightpack.unpack(stream)), [lightpack.RAW] + [self.plane] * 42)

    def test_layout(self):
        with patch.object(lightpack, "SIZES", (len(self.plane),) * 2):
            for data in (b"", lightpack.RAW, b"KL03" + bytes(12),
                         lightpack.PACKED + self.record, lightpack.PACKED + self.record * 3):
                with self.subTest(length=len(data)), self.assertRaises(ValueError):
                    list(lightpack.unpack(BytesIO(data)))

    def test_invalid_framing(self):
        for data in (b"", b"\x01", bytes(4), b"\xff" * 4, self.record[:-1], frame(b"junk"),
                     frame(self.encoded[:-1]), frame(self.encoded + b"x"),
                     frame(self.encoded + self.encoded)):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                lightpack.decode_plane(BytesIO(data), len(self.plane))

    def test_wrong_decoded_size(self):
        for size in (len(self.plane) + 1, len(self.plane) - 1, 1 << 20):
            with self.subTest(size=size), self.assertRaises(ValueError):
                data = frame(zlib.compress(bytes(size)))
                lightpack.decode_plane(BytesIO(data), len(self.plane))

    def test_length_guard_before_read(self):
        stream = BytesIO(pack("<I", 4201) + bytes(4201))
        with self.assertRaises(ValueError):
            lightpack.decode_plane(stream, 4096)
        self.assertEqual(stream.tell(), 4)


if __name__ == "__main__":
    unittest.main()
