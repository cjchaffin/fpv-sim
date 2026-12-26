"""Bounded, in-memory tests. Run python -B tests/flight/test_bench_report.py."""

from contextlib import redirect_stderr, redirect_stdout
import io
from itertools import accumulate
import json
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench_report as bench


def sample(**changes):
    row = dict(route="apron", frame_us=[10000]*100, frames=100, fps=100,
               p50_ms=10, p95_ms=10, p99_ms=10, max_ms=10, over16_67=0,
               over33_33=0, over50=0, over100=0, sim_drops=0, skips=0, contacts=0)
    row.update(changes)
    return dict(runs=[row], version="0.4.0", resolution="(1920, 1080)", quality="high",
                limit=0, cpu="private-cpu", gpu="private-gpu", audio="Test", failures=[])


def run_cli(data, *flags):
    paths = ["private-directory-" + str(i) for i in range(len(data))]
    contents = [item if isinstance(item, str) else json.dumps(item) for item in data]
    out = io.StringIO()
    with patch.object(Path, "is_dir", return_value=True), patch.object(Path, "read_text", side_effect=contents), \
            redirect_stdout(out), redirect_stderr(out):
        try:
            code = bench.main([*paths, *flags])
        except SystemExit as exit_error:
            code = exit_error.code
    return code, out.getvalue()


class Statistics(unittest.TestCase):
    def test_nearest_ranks_and_throughput(self):
        metrics = bench.summarize(list(range(101000, 0, -1000)))
        self.assertEqual(metrics["frames"], 101)
        self.assertEqual(metrics["sample_ms"], 5151)
        self.assertAlmostEqual(metrics["fps"], 1000/51)
        self.assertEqual([metrics[k] for k in ("p50_ms", "p95_ms", "p99_ms", "max_ms")],
                         [51, 96, 100, 101])
        self.assertEqual(bench.summarize([2000, 8000])["p50_ms"], 2)

    def test_strict_boundaries_and_saved_labels(self):
        values = [8330, 8331, 16667, 16668, 16670, 16671, 33330, 33331,
                  33333, 33334, 50000, 50001, 100000, 100001]
        stats = bench.summarize(values)
        self.assertEqual([stats[key] for key in bench.PUBLISHED], [13, 9, 7])
        self.assertEqual([stats[key] for key in bench.SAVED], [11, 5, 3, 1])

    def test_window_endpoints_and_incomplete_data(self):
        self.assertIsNone(bench.slowest_second([999999]))
        self.assertEqual(bench.slowest_second([1000000]), {"frames": 1, "start_ms": 0})
        self.assertEqual(bench.slowest_second([1000001]), {"frames": 0, "start_ms": 0})
        self.assertEqual(bench.slowest_second([100000]*20), {"frames": 10, "start_ms": 0})
        # The worst second starts between the two fixed one-second bins.
        self.assertEqual(bench.slowest_second([100000]*5+[950000]+[50000]*11),
                         {"frames": 1, "start_ms": 400})

    def test_windows_against_millisecond_scan(self):
        # Check every millisecond. All boundaries are exact milliseconds here.
        rng = random.Random(57)
        for _ in range(12):
            times = [rng.randint(30, 190) for _ in range(22)]
            ends = list(accumulate(times))
            worst, start = min((sum(t < end <= t+1000 for end in ends), t)
                               for t in range(ends[-1]-999))
            self.assertEqual(bench.slowest_second([t*1000 for t in times]),
                             {"frames": worst, "start_ms": start})

    def test_reject_malformed_samples(self):
        for values in (None, [], True, [False], [0], [-1], [.25], ["2000"], [2**63]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                bench.summarize(values)


class Audit(unittest.TestCase):
    def test_reports_mismatches_without_trusting_saved_totals(self):
        data = sample(frames=200, fps=101, p99_ms=1.25, over16_67=5)
        code, out = run_cli([data], "--json")
        self.assertEqual(code, 1)
        row = json.loads(out)[0]["routes"]["apron"]
        self.assertEqual(row["mismatch"], ["frames", "fps", "p99_ms", "over16_67"])
        self.assertEqual((row["frames"], row["fps"], row["p99_ms"]), (100, 100., 10.))

    def test_fps_rounding_and_counter_visibility(self):
        data = sample(frame_us=[6000]*100, fps=166.7, p50_ms=6, p95_ms=6, p99_ms=6,
                      max_ms=6, skips=13, sim_drops=7)
        code, out = run_cli([data])
        self.assertEqual(code, 0)
        self.assertIn("| 7 | 13 |", out)
        self.assertIn("sim_drops, skips", out)
        self.assertEqual(run_cli([data], "--strict")[0], 1)

    def test_missing_counters_are_unknown(self):
        data = sample()
        del data["runs"][0]["skips"], data["runs"][0]["sim_drops"]
        code, out = run_cli([data], "--json")
        row = json.loads(out)[0]["routes"]["apron"]
        self.assertEqual(code, 0)
        self.assertEqual(row["missing"], ["sim_drops", "skips"])
        self.assertIsNone(row["skips"])
        self.assertIsNone(row["sim_drops"])
        self.assertEqual(run_cli([data], "--strict")[0], 1)

    def test_demo_clamp_is_distinct_from_native_drops(self):
        old = sample()
        current = sample(start_tick=651, ticks=1651, clamped_us=0)
        clamped = sample(start_tick=650, ticks=1650, clamped_us=3750)
        code, out = run_cli([old, current], "--strict", "--json")
        self.assertEqual(code, 0)
        a, b = [r["routes"]["apron"] for r in json.loads(out)]
        self.assertIsNone(a["clamped_us"])
        self.assertIsNone(a["start_tick"])
        self.assertEqual((b["start_tick"], b["clamped_us"]), (651, 0))
        code, out = run_cli([old, current, clamped], "--strict")
        self.assertEqual(code, 1)
        self.assertIn("| 0 | 0 | ? | ? |", out)
        self.assertIn("| 0 | 0 | 650 | 3750 |", out)
        self.assertIn("clamped_us=3750", out)
        self.assertEqual(run_cli([sample(start_tick=1650, ticks=1650)])[0], 1)
        self.assertEqual(run_cli([sample(clamped_us=-1)])[0], 2)

    def test_comparison_is_compact_and_private(self):
        first, other = sample(), sample(route="cooling")
        other.update(quality="low", gpu="different-private-gpu")
        code, out = run_cli([first, other], "--strict")
        self.assertEqual(code, 0)
        self.assertIn("| 1 | apron | 100 | 100.0 |", out)
        self.assertIn("| 2 | cooling | 100 | 100.0 |", out)
        self.assertIn("quality, gpu, routes", out)
        self.assertNotIn("private", out)
        self.assertNotIn("frame_us", out)

    def test_failed_checks_and_summary_errors(self):
        data = sample(window="(1000, 1000)", work_us={"frames": 90})
        data.update(audio="Dummy", failures=["secret detail"])
        code, out = run_cli([data])
        self.assertEqual(code, 1)
        self.assertNotIn("secret detail", out)
        self.assertIn("1 failed checks", out)
        self.assertIn("dummy", out)
        self.assertIn("work frame count differs", out)
        self.assertIn("mismatch / resolution", out)

    def test_invalid_input_and_repeated_route(self):
        duplicate = sample()
        duplicate["runs"] *= 2
        for data in [None, {}, {"runs": []}, '{"runs":[],"runs":[]}', sample(route="bad|route"),
                     sample(route=123), sample(skips=-1), sample(sim_drops=False), duplicate, "bad"]:
            with self.subTest(kind=type(data).__name__):
                code, out = run_cli([data])
                self.assertEqual(code, 2)
                self.assertNotIn("private", out)


if __name__ == "__main__":
    unittest.main()
