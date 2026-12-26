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


def itinerary(location, *routes):
    data = sample()
    # Synthetic 100 Hz samples from the first measured frame to the end.
    ticks = {"apron": 15200, "cooling": 14750, "dispatch": 23200,
             "Tideway/tide_cranes": 15300, "Tideway/tide_ship": 27000,
             "Mesa/wash": 17300, "Mesa/chimney": 21100,
             "Meridian/ribbon": 11900, "Meridian/crown": 21200,
             "Violet/prism": 15300, "Violet/spire": 22200}
    template = data["runs"][0]
    data.update(location=location, version="0.4.3", runs=[])
    for name in routes:
        end = ticks.get(name, 1650)
        count = (end - 650) // 10
        data["runs"].append(dict(template, route=name, start_tick=650, ticks=end, clamped_us=0,
                                 frames=count, frame_us=[10000]*count))
    return data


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


class Locations(unittest.TestCase):
    def test_all_packaged_itineraries_and_cross_map_comparisons(self):
        expected = {
            "Northbank": ["apron", "cooling", "dispatch"],
            "Tideway": ["Tideway/tide_cranes", "Tideway/tide_ship"],
            "Mesa": ["Mesa/wash", "Mesa/chimney"],
            "Meridian": ["Meridian/ribbon", "Meridian/crown"],
            "Violet": ["Violet/prism", "Violet/spire"],
        }
        files = [itinerary(key, *ids) for key, ids in expected.items()]
        code, out = run_cli(files, "--json", "--strict")
        self.assertEqual(code, 0)
        results = json.loads(out)
        self.assertEqual([r["location"] for r in results], list(expected))
        for report in results:
            self.assertEqual(list(report["routes"]), expected[report["location"]])
            self.assertEqual(report["settings_differ"],
                             [] if report["location"] == "Northbank" else ["location", "routes"])
        self.assertNotIn("private", out)
        code, out = run_cli(files, "--strict")
        self.assertEqual(code, 0)
        self.assertIn("| 2 | Tideway/tide_ship | 2635 | 100.0 |", out)
        self.assertIn("Run 3 / Mesa /", out)
        self.assertIn("Run 5 / Violet /", out)
        self.assertIn("differs from run 1 in location, routes", out)
        self.assertNotIn("private", out)

    def test_historical_northbank_matches_explicit_location(self):
        for version in ("0.4.0", "0.4.1", "0.4.2"):
            current = itinerary("Northbank", "apron", "cooling", "dispatch")
            current["version"] = version
            for row in current["runs"]:
                for key in ("start_tick", "ticks", "clamped_us"):
                    del row[key]
            old = current.copy()
            del old["location"]
            for inputs in ([old, current], [current, old]):
                with self.subTest(version=version, explicit_first="location" in inputs[0]):
                    code, out = run_cli(inputs, "--json", "--strict")
                    self.assertEqual(code, 0)
                    first, second = json.loads(out)
                    self.assertEqual(first["location"], "Northbank")
                    self.assertEqual(second["settings_differ"], [])
                    self.assertEqual(first, second)

    def test_newer_builds_require_explicit_lighting(self):
        for site in ("Mesa", "Violet"):
            data = itinerary(site, *bench.ROUTES[site])
            data["version"] = "0.5.1"
            self.assertEqual(run_cli([data], "--strict")[0], 0)
            for version in ("0.6", "0.6.0", "1.0.0-preview"):
                data["version"] = version
                self.assertEqual(run_cli([data], "--strict")[0], 1)
                dark = site == "Violet"
                self.assertEqual(run_cli([dict(data, sky="blue" if dark else "night")], "--strict")[0], 1)
                self.assertEqual(run_cli([dict(data, sky="night" if dark else "cloud")], "--strict")[0], 0)

    def test_different_lighting_is_reported(self):
        first = itinerary("Mesa", "Mesa/wash", "Mesa/chimney")
        first["sky"] = "sun"
        second = dict(first, sky="blue")
        code, out = run_cli([first, second], "--json")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)[1]["settings_differ"], ["sky"])

    def test_route_sets_ignore_order_and_preserve_failed_subset(self):
        full = itinerary("Mesa", "Mesa/wash", "Mesa/chimney")
        reordered = itinerary("Mesa", "Mesa/chimney", "Mesa/wash")
        partial = itinerary("Mesa", "Mesa/wash")
        partial["failures"] = ["private crash details"]
        code, out = run_cli([full, reordered, partial], "--json")
        self.assertEqual(code, 1)
        _, second, third = json.loads(out)
        self.assertEqual(second["settings_differ"], [])
        self.assertEqual(third["settings_differ"], ["routes"])
        self.assertEqual(third["failed_checks"], 1)
        self.assertNotIn("private", out)
        duplicate = itinerary("Mesa", "Mesa/wash", "Mesa/wash")
        self.assertEqual(run_cli([duplicate])[0], 2)

    def test_strict_checks_each_itinerary_independently_of_reference(self):
        partial = itinerary("Mesa", "Mesa/wash")
        self.assertEqual(run_cli([partial])[0], 0)
        for version in ("0.4.3", "0.4.10", "0.5", "1.0.0-preview"):
            partial["version"] = version
            code, out = run_cli([partial, partial], "--strict", "--json")
            self.assertEqual(code, 1)
            for report in json.loads(out):
                self.assertIn("incomplete route set", report["warnings"])
        complete = itinerary("Mesa", "Mesa/chimney", "Mesa/wash")
        self.assertEqual(run_cli([complete], "--strict")[0], 0)
        self.assertEqual(run_cli([complete, partial], "--strict")[0], 1)

    def test_strict_requires_version_and_current_location(self):
        for key in ("location", "version"):
            data = itinerary("Northbank", "apron", "cooling", "dispatch")
            del data[key]
            self.assertEqual(run_cli([data], "--strict")[0], 1)

    def test_strict_requires_replay_counters(self):
        for key in ("start_tick", "ticks", "clamped_us", "sim_drops", "skips", "contacts", "over100"):
            with self.subTest(key=key):
                data = itinerary("Mesa", "Mesa/wash", "Mesa/chimney")
                del data["runs"][1][key]
                code, out = run_cli([data], "--strict", "--json")
                self.assertEqual(code, 1)
                self.assertIn(key, json.loads(out)[0]["routes"]["Mesa/chimney"]["missing"])
        for key in ("start_tick", "ticks", "clamped_us"):
            for invalid in (False, -1, 0.5, "0", None):
                with self.subTest(key=key, value=invalid):
                    data = itinerary("Mesa", "Mesa/wash", "Mesa/chimney")
                    data["runs"][0][key] = invalid
                    self.assertEqual(run_cli([data], "--strict")[0], 2)

    def test_strict_requires_expected_route_ticks_and_warmup(self):
        for key, value in (("ticks", 651), ("ticks", 17299), ("ticks", 17301),
                           ("ticks", 21100), ("start_tick", 649), ("start_tick", 750),
                           ("clamped_us", 1), ("contacts", 1), ("sim_drops", 1)):
            with self.subTest(key=key, value=value):
                data = itinerary("Mesa", "Mesa/wash", "Mesa/chimney")
                data["runs"][0][key] = value
                self.assertEqual(run_cli([data], "--strict")[0], 1)
        valid = itinerary("Mesa", "Mesa/wash", "Mesa/chimney")
        valid["runs"][1]["start_tick"] = 749
        self.assertEqual(run_cli([valid], "--strict")[0], 0)

    def test_reject_mixed_unscoped_or_unpublished_routes(self):
        for invalid in (
                sample(route="Mesa/wash"), sample(route="roof"),
                itinerary("Northbank", "Northbank/apron"),
                itinerary("Meridian", "crown"),
                itinerary("Mesa", "Mesa/wash", "Meridian/crown"),
                itinerary("Mesa", "Mesa/lookout"), itinerary("Tideway", "Tideway/wash"),
                itinerary("Tideway", "Tideway/tide_ship", "apron"),
                itinerary("Tideway", "tideway/tide_cranes")):
            with self.subTest(data=invalid):
                code, out = run_cli([invalid])
                self.assertEqual(code, 2)
                self.assertIn("route ID for this location", out)

    def test_invalid_names_never_echo_in_output_or_errors(self):
        for bad in (None, True, 3, [], {}, "", "mesa", "private", "private@example.test",
                    "Mesa/private", "Mesa/../private", "Mesa/wash/private", "Mesa\\wash",
                    "C:\\private\\test", "/private", "Mesa/wash ", "Mesa/wash\n",
                    "Mesa/wash\0private", "Mesa/wash\x85", "Mesa\u202eprivate", "Mesa\t",
                    "Mesa\n", "Mesa\x1b[31m", "Mesa\uff0fwash", "Mesa/wash|private"):
            for field in ("location", "route"):
                invalid = itinerary("Mesa", "Mesa/wash")
                if field == "location":
                    invalid["location"] = bad
                else:
                    invalid["runs"][0]["route"] = bad
                with self.subTest(value=bad, field=field):
                    code, out = run_cli([sample(), invalid], "--json")
                    self.assertEqual(code, 2)
                    self.assertIn("benchmark 2 /", out)
                    self.assertNotIn("private", out)
                    self.assertNotIn("Mesa", out)
                    self.assertNotIn("apron", out)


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
