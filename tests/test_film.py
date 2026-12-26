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

    def test_longshore_guides(self):
        for line, title, ticks, frames in [(4, "North passage", 169800, 10188),
                                           (5, "South passage", 169400, 10164)]:
            log = (f"FILM_START {title} frames {frames} fps 60 mix 48000 quality 1\n"
                   f"DEMO_END {line} {ticks} (200, 6.5, 1900) 0 drops\n"
                   f"KILN_FILM {frames} frames, {frames*800} stereo samples, peak 0.6 PASS\n")
            self.assertEqual(film.completion(log), (title, frames, 1))
            with self.assertRaises(ValueError):
                film.completion(log.replace(str(ticks), str(ticks-20)))

    def test_harbour_duration(self):
        capture = ("FILM_START Harbour run frames 10290 fps 60 mix 48000 quality 1\n"
                   "DEMO_END 3 171500 (200.0, 6.500175, 900.0002) 0 drops\n"
                   "KILN_FILM 10290 frames, 8232000 stereo samples, peak 0.72 PASS\n")
        self.assertEqual(film.completion(capture), ("Harbour run", 10290, 1))
        for short in (capture.replace("171500", "171480"), capture.replace("8232000", "8231999")):
            with self.assertRaises(ValueError):
                film.completion(short)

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
