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
             "Violet/prism": 15300, "Violet/spire": 22200,
             "Estuary/foundry": 90000, "Estuary/loft": 27600, "Estuary/beacon": 109200,
             "Estuary/drydock": 171500}
    template = data["runs"][0]
    data.update(location=location, version="0.4.3", runs=[])
    for name in routes:
        end = ticks.get(name, 1650)
        count = (end - 650) // 10
        data["runs"].append(dict(template, route=name, start_tick=650, ticks=end, clamped_us=0,
                                 frames=count, frame_us=[10000]*count))
    return data


def connected():
    data = itinerary("Estuary", "Estuary/foundry", "Estuary/loft", "Estuary/beacon")
    data.update(version="0.8.0", sky="sun")
    for row, point in zip(data["runs"], ("(-200, 6.497477, 160)", "(-159.9715, 6.537909, -199.9784)",
                                          "(200.0002, 6.499593, -159.9998)")):
        row.update(frame_end_ticks=list(range(660, row["ticks"]+1, 10)), final_m=point)
    return data


def four_guides():
    data = connected()
    data["version"] = "0.8.1"
    fourth = itinerary("Estuary", "Estuary/drydock")["runs"][0]
    fourth.update(frame_end_ticks=list(range(660, 171501, 10)), final_m="(200.0, 6.500175, 900.0002)")
    data["runs"].append(fourth)
    groups = [
        ("copper_span fan_bridge beacon_lock tide_lift return", [23300, 43800, 64300, 84800, 90000]),
        ("outbound reversal inbound return", [9600, 15600, 22100, 27600]),
        ("north_turn southbound south_turn northbound return", [20435, 49413, 55604, 85752, 109200]),
        ("northbound pier_turn southbound return", [74543, 83218, 155046, 171500]),
    ]
    for row, (labels, ends) in zip(data["runs"], groups):
        row["segments"] = [dict(id=name, end_tick=end) for name, end in zip(labels.split(), ends)]
    return data


def add_clock(data):
    data["bench_us"] = 1_000_000
    previous = data["bench_us"]
    for row in data["runs"]:
        row["sample_begin_us"] = previous + 1_000_000
        previous = row["sample_begin_us"] + sum(row["frame_us"])
    return data


# Independent tape crossings and final positions printed by the engine.
PASSAGES = {
    "Estuary/airfield": (169800, "(200.0001526, 6.4993014, -1900.0001221)", (18406, 79639, 133572)),
    "Estuary/gardens": (169400, "(-200.0004578, 6.5002089, 1899.9997559)", (21013, 80296, 134721)),
}


def six_guides():
    data = four_guides()
    data["version"] = "0.8.2"
    labels = ("departure", "first_half", "second_half", "arrival")
    for name, (ticks, final_m, crossings) in PASSAGES.items():
        ends = [*range(660, ticks, 10), ticks]
        segments = [dict(id=key, end_tick=end) for key, end in zip(labels, (*crossings, ticks))]
        data["runs"].append(dict(sample()["runs"][0], route=name, ticks=ticks, start_tick=650,
                                 clamped_us=0, frame_end_ticks=ends, frames=len(ends), final_m=final_m,
                                 frame_us=[10000]*len(ends), segments=segments))
    return add_clock(data)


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
                if version.startswith("1."):
                    for row in data["runs"]:
                        row["frame_end_ticks"] = list(range(660, row["ticks"]+1, 10))
                    add_clock(data)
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


class ConnectedFlights(unittest.TestCase):
    def test_seven_digits_and_inclusive_point_one_mm_in_three_dimensions(self):
        north, south = "Estuary/airfield", "Estuary/gardens"
        self.assertTrue(bench.endpoint_matches(north, "(200.0002526, 6.4993014, -1900.0001221)"))
        self.assertTrue(bench.endpoint_matches(south, "(-200.0005178, 6.5002889, 1899.9997559)"))
        for name, text in (
                (north, "(200.0002527, 6.4993014, -1900.0001221)"),
                (south, "(-200.0005178, 6.5002890, 1899.9997559)"),
                (north, "(200.0001526, 6.4993014, -1900.000122)"),
                (north, "(200.0001526, 6.49930140, -1900.0001221)"),
                (south, "(-200.0004578, 6.5002089, 1.8999997559e3)"),
                (north, "(200.0002, 6.499301, -1900.0)"), (south, "(-200.0005, 6.500209, 1900.0)")):
            self.assertFalse(bench.endpoint_matches(name, text), text)
        self.assertTrue(bench.endpoint_matches("Estuary/drydock", "(200,6.500175,900.0010)"))

    def test_passages_match_the_reviewed_tapes(self):
        data = six_guides()
        status, output = run_cli([data], "--strict", "--json")
        self.assertEqual(status, 0, output[:400])
        rows = json.loads(output)[0]["routes"]
        self.assertEqual(list(rows)[-2:], ["Estuary/airfield", "Estuary/gardens"])
        self.assertEqual(sum(row["ticks"] for row in rows.values()), 737500)
        self.assertEqual(sum(len(bench.routes_for(site, "0.8.2"))
                             for site in bench.itinerary("0.8.2")), 17)
        for name, (ticks, point, crossings) in PASSAGES.items():
            row = rows[name]
            self.assertEqual((row["ticks"], row["final_m"]), (ticks, point))
            self.assertEqual(bench.ENDPOINTS[name], tuple(map(float, point[1:-1].split(","))))
            self.assertLessEqual(ticks, 179900)
            self.assertEqual([p["end_tick"] for p in row["segments"]], [*crossings, ticks])
            self.assertEqual([p["max_tick"] for p in row["segments"]],
                             [660, *(t//10*10+10 for t in crossings)])
            self.assertEqual(sum(p["frames"] for p in row["segments"]), row["frames"])

    def test_no_relabelled_or_unverified_passages(self):
        data = six_guides()
        north, south = data["runs"][-2:]
        self.assertEqual(run_cli([dict(data, version="0.8.1")], "--strict")[0], 2)
        self.assertEqual(run_cli([dict(data, runs=data["runs"][:-1])], "--strict")[0], 1)
        swapped = add_clock(dict(data, runs=[*data["runs"][:-2], south, north]))
        self.assertEqual(run_cli([swapped], "--strict")[0], 1)
        add_clock(data)
        for row, other in ((north, south), (south, north)):
            for target, key, bad in (
                    (row, "final_m", other["final_m"]), (row, "final_m", None),
                    (row["segments"][0], "id", "private_label"),
                    (row["segments"][1], "end_tick", other["segments"][1]["end_tick"])):
                with self.subTest(route=row["route"], field=key), patch.dict(target, {key: bad}):
                    status, output = run_cli([data], "--strict")
                    self.assertEqual(status, 1)
                    self.assertNotIn("private_label", output)
            with patch.dict(row, frame_end_ticks=[*row["frame_end_ticks"][:-1], row["ticks"]-1],
                            ticks=row["ticks"]-1), patch.dict(row["segments"][-1], end_tick=row["ticks"]):
                status, text = run_cli([data], "--strict")
                self.assertEqual(status, 1)
                self.assertIn("expected " + str(PASSAGES[row["route"]][0]) + " ticks", text)

    def test_recording_clocks_and_cap(self):
        data = add_clock(itinerary("Mesa", "Mesa/wash", "Mesa/chimney"))
        data.update(version="0.8.2", sky="sun", limit=165)
        for row in data["runs"]:
            row["frame_end_ticks"] = list(range(660, row["ticks"]+1, 10))
        self.assertEqual(run_cli([data], "--strict")[0], 0)
        first, second = data["runs"]
        for field, key, value in (
                (data, "version", "0.8.2-preview"), (data, "version", "0.8.02"),
                (data, "limit", 144), (data, "bench_us", None), (data, "bench_us", 0),
                (data, "bench_us", 2**63), (data, "bench_us", first["sample_begin_us"]+1),
                (first, "sample_begin_us", 0), (first, "sample_begin_us", True),
                (second, "sample_begin_us", 2**63-1), (second, "sample_begin_us", 2.5),
                (second, "sample_begin_us", first["sample_begin_us"]+sum(first["frame_us"])-1)):
            with self.subTest(key=key, value=value), patch.dict(field, {key: value}):
                self.assertEqual(run_cli([data], "--strict")[0], 1)

    def test_footprint_is_selected_by_canonical_release(self):
        small, large = connected(), four_guides()
        for data, count in ((small, 3), (large, 4)):
            version = data["version"]
            self.assertEqual(len(bench.itinerary(version)), 6)
            self.assertEqual(sum(len(bench.routes_for(site, version)) for site in bench.itinerary(version)),
                             11+count)
            code, text = run_cli([data], "--strict", "--json")
            self.assertEqual(code, 0, text[:400])
            self.assertEqual(len(json.loads(text)[0]["routes"]), count)
        self.assertEqual(run_cli([dict(large, version="0.8.0")], "--strict")[0], 2)
        code, text = run_cli([dict(large, runs=large["runs"][:3])], "--strict")
        self.assertEqual(code, 1)
        self.assertIn("incomplete route set", text)
        for a, b in ((small, large), (large, small)):
            code, text = run_cli([a, b], "--strict")
            self.assertEqual(code, 1)
            self.assertIn("mixed benchmark versions", text)
            self.assertEqual(run_cli([a, b])[0], 0)

    def test_short_or_ambiguous_version_invalid_even_on_unchanged_maps(self):
        data = itinerary("Mesa", "Mesa/wash", "Mesa/chimney")
        data.update(version="0.8.1", sky="sun")
        for row in data["runs"]:
            row["frame_end_ticks"] = list(range(660, row["ticks"]+1, 10))
        for bad in (0.8, "0.8", "0.8.00", "0.8.01", "00.08.1", "0.8.1.0", "0.8.0-preview"):
            with self.subTest(version=bad):
                self.assertEqual(run_cli([dict(data, version=bad)], "--strict")[0], 1)
        older = dict(data, version="0.8.0")
        self.assertEqual(run_cli([older, data], "--strict")[0], 1)
        self.assertEqual(run_cli([data, data], "--strict")[0], 0)

    def test_harbour_run_and_existing_layouts_are_locked(self):
        data = four_guides()
        status, text = run_cli([data], "--strict", "--json")
        self.assertEqual(status, 0, text[:400])
        rows = json.loads(text)[0]["routes"]
        self.assertEqual(sum(row["ticks"] for row in rows.values()), 398300)
        dock = rows["Estuary/drydock"]
        self.assertEqual([s["max_tick"] for s in dock["segments"]], [660, 74550, 83220, 155050])
        self.assertEqual(sum(p["frames"] for p in dock["segments"]), dock["frames"])
        self.assertEqual(run_cli([dict(data, runs=data["runs"][::-1])], "--strict")[0], 1)
        for row in data["runs"]:
            with patch.dict(row["segments"][0], end_tick=row["segments"][0]["end_tick"]+1):
                self.assertEqual(run_cli([data], "--strict")[0], 1)
            with patch.dict(row["segments"][0], id="off_course"):
                self.assertEqual(run_cli([data], "--strict")[0], 1)
            with patch.dict(row):
                del row["segments"]
                self.assertEqual(run_cli([data], "--strict")[0], 1)
        fourth = data["runs"][-1]
        with patch.dict(fourth, final_m="(200,6.500175,900.002)"):
            self.assertEqual(run_cli([data], "--strict")[0], 1)
        fourth["ticks"] = fourth["frame_end_ticks"][-1] = fourth["segments"][-1]["end_tick"] = 171499
        code, text = run_cli([data], "--strict")
        self.assertEqual(code, 1)
        self.assertIn("expected 171500 ticks", text)

    def test_routes_duration_position_sky_and_release(self):
        data = connected()
        for sky in ("sun", "cloud", "blue"):
            code, output = run_cli([dict(data, sky=sky)], "--strict", "--json")
            self.assertEqual(code, 0, output[:400])
            routes = json.loads(output)[0]["routes"]
            self.assertEqual([r["ticks"] for r in routes.values()], [90000, 27600, 109200])
            self.assertEqual(routes["Estuary/loft"]["max_tick"], 660)
        for bad in (dict(data, sky="night"), dict(data, version="0.7.0"), dict(data, runs=data["runs"][:1])):
            self.assertEqual(run_cli([bad], "--strict")[0], 1)
        for point in (None, True, "(1, 2)", "(nan, 6.497477, 160)", "(1e999, 6.497477, 160)",
                      "(-200, 6.499, 160)", "private", data["runs"][1]["final_m"]):
            with patch.dict(data["runs"][0], final_m=point):
                code, output = run_cli([data], "--strict")
                self.assertEqual(code, 1)
                self.assertIn("final_m", output)
                self.assertNotIn("private", output)
        first = data["runs"][0]
        first["ticks"] = first["frame_end_ticks"][-1] = 89999
        self.assertEqual(run_cli([data], "--strict")[0], 1)

    def test_frame_clock_on_each_map_from_08(self):
        for site in bench.ROUTES:
            data = itinerary(site, *bench.ROUTES[site]) if site != "Estuary" else connected()
            data["sky"] = "night" if site == "Violet" else "cloud"
            if site != "Estuary":
                self.assertEqual(run_cli([dict(data, version="0.7.0")], "--strict")[0], 0)
            data["version"] = "0.8.0"
            data["runs"][-1].pop("frame_end_ticks", None)
            code, text = run_cli([data], "--strict")
            self.assertEqual(code, 1)
            self.assertIn("frame_end_ticks", text)
        data = connected()
        row = data["runs"][0]
        ticks = row["frame_end_ticks"]
        for invalid in (None, [], ticks[:-1], [*ticks[:-1], 89999], [*ticks[:-2], 90000, 90000]):
            with patch.dict(row, frame_end_ticks=invalid):
                self.assertEqual(run_cli([data], "--strict")[0], 2)
        for tick in (True, 659, 761, "670", 670.0):
            with patch.dict(row, frame_end_ticks=[660, tick, *ticks[2:]]):
                self.assertEqual(run_cli([data], "--strict")[0], 2)
        del row["frame_end_ticks"]
        row["segments"] = [dict(id="all", end_tick=90000)]
        self.assertEqual(run_cli([data], "--strict")[0], 2)

    def test_turn_and_crossing_groups_include_all_intervals(self):
        data = connected()
        circuit, sprint, reach = data["runs"]
        reach["segments"] = [dict(id=name, end_tick=tick) for name, tick in zip(
            ("north_turn","southbound","south_turn","northbound","return"), (20435,49413,55604,85752,109200))]
        circuit["segments"] = [dict(id=f"turn{i+1}", end_tick=end)
                               for i, end in enumerate((20001, 41000, 63005, 90000))]
        sprint["segments"] = [dict(id="pass1", end_tick=13000), dict(id="pass2", end_tick=27600)]
        code, text = run_cli([data], "--strict")
        self.assertEqual(code, 0, text[:400])
        self.assertIn("pass2 through 27600", text)
        code, text = run_cli([data], "--strict", "--json")
        rows = json.loads(text)[0]["routes"]
        for row in rows.values():
            self.assertEqual(sum(p["frames"] for p in row["segments"]), row["frames"])
        one, two = rows["Estuary/loft"]["segments"]
        self.assertEqual((one["end_offset_us"], two["max_tick"]), (12350000, 13010))
        self.assertEqual(rows["Estuary/foundry"]["segments"][1]["max_tick"], 20010)
        self.assertEqual([s["max_tick"] for s in rows["Estuary/beacon"]["segments"]],
                         [660,20440,49420,55610,85760])

    def test_duplicate_ticks_and_malformed_segments(self):
        row = dict(frame_us=[20, 15, 11, 40, 30], frame_end_ticks=[650, 651, 651, 652, 655])
        good = [dict(id="a", end_tick=651), dict(id="b", end_tick=655)]
        metrics = dict(start_tick=650, ticks=655)
        bench.tick_metrics(dict(row, segments=good), metrics)
        self.assertEqual([p["frames"] for p in metrics["segments"]], [3, 2])
        self.assertEqual(metrics["segments"][1]["max_at_ms"], .086)
        for invalid in (None, [], "private", [True], good[:1], [good[0], good[0]], good[::-1],
                        [dict(id="b", end_tick=651), good[1]], [dict(id="a", end_tick=True), good[1]],
                        [dict(id="a", end_tick=651), dict(id="x", end_tick=651), good[1]],
                        [dict(id="a", end_tick=652), dict(id="x", end_tick=653), good[1]],
                        [dict(id="../private", end_tick=655)], [dict(id="a"*49, end_tick=655)]):
            with self.subTest(parts=invalid), self.assertRaises(ValueError):
                bench.tick_metrics(dict(row, segments=invalid), metrics)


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
