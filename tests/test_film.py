"""Offline validation of full-route records. No renderer or FFmpeg is needed."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import film


START = "FILM_START Double arch frames 1038 fps 60 mix 48000 quality 1\n"
END = "DEMO_END 0 17300 (-0.11, 7.08, -161.02) 0 drops\n"
PASS = "KILN_FILM 1038 frames, 830400 stereo samples, peak 0.463 PASS\n"
FULL = START + END + PASS


class CaptureLog(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(film.completion(FULL), ("Double arch", 1038, 1))

    def test_incomplete_or_ambiguous(self):
        sample = (START + PASS).replace("1038", "90").replace("830400", "72000")
        for text in [START + PASS, END + START + PASS, START + PASS + END, sample,
                     FULL + PASS, START + FULL, FULL + END,
                     FULL.replace("0 drops", "1 drops"), FULL.replace("17300", "17000"),
                     FULL.replace("830400", "830399"), FULL.replace("peak 0.463", "peak 1"),
                     "PASS\n" + FULL.replace(" PASS", " FAIL"), "ERROR: capture\n" + FULL]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                film.completion(text)


if __name__ == "__main__":
    unittest.main()
