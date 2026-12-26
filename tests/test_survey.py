"""Synthetic routes and Windows Python children. No engine, radio or game."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import survey


def fixture(site="Mesa", version="0.5.0"):
    data = dict(version=version, location=site, resolution="(1920, 1080)", quality="high",
                limit=165, audio="Test", cpu="private-cpu", gpu="private-gpu", seed=198604.0,
                triangles=12345, runs=[], failures=[], bench_us=1_000_000)
    begin = 2_000_000
    if survey.bench.release(version) >= (0, 6):
        data["sky"] = survey.sky_for(site)
    for route, ticks in survey.bench.routes_for(site, version).items():
        ends = [*range(660, ticks, 10), ticks]
        intervals = [10000] * len(ends)
        intervals[8] = 23000
        summary = survey.bench.summarize(intervals)
        fields = {k: summary[k] for k in ("frames", "fps", "p50_ms", "p95_ms", "p99_ms",
                                          "max_ms", *survey.bench.SAVED)}
        if survey.bench.release(version) >= (0, 8):
            fields["frame_end_ticks"] = ends
        if site == "Estuary":
            point = survey.bench.ENDPOINTS[route]
            fields["final_m"] = ("(%.7f, %.7f, %.7f)" % point
                                 if route in survey.bench.PASSAGES else str(point))
            fields["segments"] = [dict(id=name, end_tick=end) for name, end in survey.bench.SEGMENTS[route]]
        data["runs"].append(dict(route=route, frame_us=intervals, sample_begin_us=begin,
                                 ticks=ticks, start_tick=650, skips=0, sim_drops=0,
                                 clamped_us=0, contacts=0, extra="ignored", **fields))
        begin += sum(intervals) + 1_000_000
    spikes = {500000: 350, 1500000: 500, 2000000: 260}
    memory = [(t, spikes.get(t, 180), 140 if t > 2000000 else 90, 600)
              for t in range(0, begin, 50000)]
    # Each added flight has a distinct private peak. Comparing to a smaller
    # itinerary must exclude those peaks along with the unpaired routes.
    extra = {"Estuary/drydock": 32, "Estuary/airfield": 64, "Estuary/gardens": 96}
    for row in data["runs"]:
        if row["route"] in extra:
            index = row["sample_begin_us"] // 50000 + 20
            t, working, _, peak = memory[index]
            memory[index] = (t, working, extra[row["route"]] << 20, peak)
    return data, memory


def cli(*args):
    buffer = io.StringIO()
    with redirect_stdout(buffer), redirect_stderr(buffer):
        status = survey.main(list(map(str, args)))
    return status, buffer.getvalue()


class WindowsAndFrames(unittest.TestCase):
    def test_memory_windows_use_frame_offsets_and_do_not_overlap(self):
        data, memory = fixture("Estuary", "0.8.0")
        data["runs"][0]["segments"] = [dict(id="entry", end_tick=700), dict(id="turn", end_tick=741),
                                       dict(id="exit", end_tick=90000)]
        result = survey.summarize(data, memory, 0)
        self.assertFalse(result["issues"])
        line = result["routes"]["Estuary/foundry"]
        entry, turn, end = line["segments"]
        self.assertEqual((entry["end_offset_us"], turn["end_offset_us"]), (50000, 103000))
        self.assertEqual((entry["memory"]["samples"], turn["memory"]["samples"]), (1, 2))
        self.assertEqual(turn["memory"]["private_at_ms"], 2050)
        self.assertEqual(end["memory"]["working_set_at_ms"], 2150)
        self.assertEqual((turn["max_tick"], turn["max_at_ms"], turn["max_ms"]), (740, 103, 23))
        self.assertEqual(end["gt8_33"], end["frames"])
        self.assertEqual(sum(p["memory"]["samples"] for p in line["segments"]), line["memory"]["samples"])
        self.assertEqual(line["max_tick"], 740)
        data["runs"][0]["segments"][1]["end_tick"] = 710
        sparse = [r for r in memory if r[0] != 2050000]
        result = survey.summarize(data, sparse, 0)
        self.assertIsNone(result["routes"]["Estuary/foundry"]["segments"][1]["memory"])
        del data["bench_us"], data["runs"][0]["sample_begin_us"]
        result = survey.summarize(data, memory, 0)
        self.assertIn("missing bench_us", result["issues"])
        self.assertIn("Estuary/foundry missing sample_begin_us", result["issues"])

    def test_legacy_sky_inference_only(self):
        data, samples = fixture()
        self.assertEqual(survey.summarize(data, samples, 0)["sky"], "sun")
        data["version"] = "0.6.0"
        with self.assertRaisesRegex(ValueError, "missing lighting preset"):
            survey.summarize(data, samples, 0)
        data["sky"] = "blue"
        self.assertEqual(survey.summarize(data, samples, 0)["sky"], "blue")

    def test_reread_inconsistent_windows_peak(self):
        torn = (1256381, 655245312, 867540992, 655241216)
        fresh = (1256398, 655248384, 867635200, 655253504)
        job = survey.Job.__new__(survey.Job)
        for trace in ([fresh], [torn, fresh], [torn, None], [torn]*3):
            with patch.object(job, "_read_counters", side_effect=trace) as read:
                record = io.StringIO()
                with redirect_stdout(record):
                    self.assertEqual(job.sample(), trace[-1])
                self.assertEqual(read.call_count, len(trace))
                self.assertEqual(record.getvalue().count("Resampling"), len(trace)-1)
        data, samples = fixture()
        samples.insert(26, torn)
        with self.assertRaisesRegex(ValueError, "invalid memory sample"):
            survey.summarize(data, samples, 0)

    def test_peaks_separate_setup_from_flight(self):
        result = survey.summarize(*fixture(), 0)
        self.assertFalse(result["issues"])
        self.assertEqual(result["load_ms"], 1000)
        self.assertEqual(result["startup"]["working_set_bytes"], 350)
        self.assertEqual(result["steady"]["working_set_bytes"], 260)
        self.assertEqual(result["process"]["working_set_bytes"], 500)
        self.assertEqual(result["process"]["os_peak_working_set_bytes"], 600)
        first, second = result["routes"].values()
        self.assertEqual(first["memory"]["working_set_at_ms"], 2000)
        self.assertEqual(second["memory"]["working_set_bytes"], 180)
        self.assertEqual((first["p99_ms"], first["max_ms"], first["max_at_ms"]), (10, 23, 103))
        self.assertNotIn("private-", json.dumps(result))

    def test_older_clocks_unknown(self):
        data, memory = fixture()
        del data["bench_us"]
        for row in data["runs"]:
            del row["sample_begin_us"]
        result = survey.summarize(data, memory, 0)
        for key in ("load_ms", "startup", "steady"):
            self.assertIsNone(result[key])
        for line in result["routes"].values():
            self.assertIsNone(line["memory"])
            self.assertEqual(line["p99_ms"], 10)

    def test_time_and_memory_rejection(self):
        data, memory = fixture()
        for bad in ([], memory[::-1], [(1, 10, 10, 9), *memory[1:]]):
            with self.assertRaises(ValueError):
                survey.summarize(data, bad, 0)
        for stamp in (None, -1, True, 2.1, 10**12):
            with self.assertRaises(ValueError):
                survey.summarize(dict(data, bench_us=stamp), memory, 0)
        data["runs"][1]["sample_begin_us"] = data["runs"][0]["sample_begin_us"]
        with self.assertRaisesRegex(ValueError, "sample window"):
            survey.summarize(data, memory, 0)

    def test_incomplete_acquisition(self):
        data, memory = fixture()
        for sparse in ([r for r in memory if r[0] >= 1000000],
                       [r for r in memory if not 2000000 <= r[0] < 19000000]):
            self.assertTrue(survey.summarize(data, sparse, 0)["issues"])


class SurveyFiles(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="kiln-survey-")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        # Model a checkout beside the temporary work directory, even when
        # running the tests from an isolated source copy under TEMP.
        checkout = patch.object(survey, "ROOT", self.root/"checkout")
        checkout.start()
        self.addCleanup(checkout.stop)
        self.work = self.root / "work"
        self.exe = self.root / "Kiln.exe"
        self.exe.write_bytes(b"fixture only")
        self.status = 0
        self.profiles = []
        self.version = "0.8.0"
        self.timeout = 1020

    def fake(self, command, exe, work, log, env, seconds):
        self.assertEqual(command[0], survey.ROOT / "tools/run.py")
        self.assertEqual(work.name, "work")
        self.assertTrue(work.is_relative_to(self.work))
        self.assertIn("--real-audio", command)
        self.assertIn("--clean-path", command)
        self.assertIn("--benchmark", command)
        self.assertNotIn("KILN_SHOTS", env)
        self.assertEqual(exe, self.exe)
        site = command[2]
        self.assertIn("--location=" + site, command)
        home = work / command[command.index("--user") + 1]
        self.assertEqual(Path(env["APPDATA"]), home / "roaming")
        self.assertNotIn(home, self.profiles)
        self.profiles.append(home)
        self.assertEqual(command[command.index("--seconds") + 1], str(seconds))
        self.assertEqual(seconds, self.timeout)
        data, samples = fixture(site, self.version)
        for token in command:
            if str(token).startswith("--sky="):
                data["sky"] = "night" if site=="Violet" else token.split("=", 1)[1]
        (work/site).mkdir()
        (work/site/"benchmark.json").write_text(json.dumps(data), encoding="utf8")
        return self.status, samples

    def run_fake(self, tag, *options):
        with patch.object(survey, "monitor", self.fake):
            return cli("run", self.work, tag, "--exe", self.exe, *options)

    def test_fresh_folders_and_identical_comparison(self):
        with patch.dict(os.environ, {"KILN_SHOTS":"existing-private-value"}):
            status, text = self.run_fake("baseline")
            self.assertEqual(os.environ["KILN_SHOTS"], "existing-private-value")
        self.assertEqual(status, 0, text)
        self.assertNotIn("private-", text)
        self.assertEqual(len(self.profiles), len(survey.bench.ROUTES))
        path = self.work / "baseline"
        before = (path/"survey.json").read_bytes()
        self.assertEqual(self.run_fake("baseline")[0], 1)
        self.assertEqual((path/"survey.json").read_bytes(), before)
        self.assertEqual(self.run_fake("../traversal")[0], 1)
        self.assertFalse((self.root/"traversal").exists())
        self.assertEqual(self.run_fake("candidate")[0], 0)
        status, text = cli("compare", path, self.work/"candidate"/"survey.json")
        self.assertEqual(status, 0, text)
        self.assertIn("p99 +0.000", text)

    def test_source_checkout_cannot_be_used_for_work(self):
        with patch.object(survey, "ROOT", self.root), patch.object(survey, "monitor") as monitor:
            status, text = cli("run", self.work, "inside", "--exe", self.exe)
            self.assertEqual(status, 1)
            self.assertIn("external local work", text)
            monitor.assert_not_called()

    def test_passage_timeout_and_tag_guards(self):
        self.version = "0.8.2"
        duration = sum(survey.bench.routes_for("Estuary", self.version).values())
        self.assertEqual(duration, 737500)
        self.assertGreater(self.timeout*1000, duration + 6*30000)
        for tag, seconds in (("over", 3601), ("zero", 0), ("negative", -1),
                             ("../escape", 1020), ("a/b", 1020), ("name.log", 1020)):
            with self.subTest(tag=tag), patch.object(survey, "monitor") as monitor:
                status, _ = cli("run", self.work, tag, "--exe", self.exe, "--seconds", seconds)
                self.assertEqual(status, 1)
                monitor.assert_not_called()
        self.timeout = 3600
        status, text = self.run_fake("ceiling", "--location", "Mesa", "--seconds", 3600)
        self.assertEqual(status, 0, text)

    def test_named_sky_and_fixed_night(self):
        for setting in ("sun", "cloud", "blue"):
            self.assertEqual(self.run_fake(setting, "--sky", setting)[0], 0)
            report = survey.load_report(self.work / setting)
            self.assertEqual(report["Violet"]["sky"], "night")
            self.assertEqual(report["Northbank"]["sky"], setting)
            self.assertEqual(report["Estuary"]["sky"], setting)
        self.assertEqual(cli("compare", self.work/"sun", self.work/"blue")[0], 1)
        self.assertEqual(cli("compare", self.work/"cloud", self.work/"cloud")[0], 0)

    def test_failed_runner_and_wrong_settings(self):
        self.status = 1
        self.assertEqual(self.run_fake("failed", "--location", "Mesa")[0], 1)
        self.assertEqual(cli("compare", self.work/"failed", self.work/"failed")[0], 1)
        self.status = 0
        self.assertEqual(self.run_fake("wrong", "--location", "Mesa", "--uncapped")[0], 1)

    def test_matched_settings_only(self):
        self.assertEqual(self.run_fake("old", "--location", "Mesa")[0], 0)
        old = self.work/"old"
        new = self.root/"candidate.json"
        report = survey.read_json(old/"survey.json")
        site = report["locations"]["Mesa"]
        site.update(version="0.6.0", triangles=99999, load_ms=1110)
        new.write_text(json.dumps(report), encoding="ascii")
        status, output = cli("compare", old, new)
        self.assertEqual(status, 0, output)
        self.assertIn("load +110.000", output)
        name = site.pop("sky")
        new.write_text(json.dumps(report), encoding="ascii")
        self.assertEqual(cli("compare", old, new)[0], 1)
        site["sky"] = name
        for key, changed in (("quality", "low"), ("seed", 1), ("resolution", "1440x1080"),
                             ("sky", "blue"), ("sky", "night"), ("sky", None),
                             ("cap", 0), ("device_key", "0"*64), ("routes", {}), ("issues", ["skip"])):
            with patch.dict(site, {key:changed}):
                new.write_text(json.dumps(report), encoding="ascii")
                self.assertEqual(cli("compare", old, new)[0], 1, key)
        first = next(iter(site["routes"].values()))
        for key, changed in (("ticks", 1), ("p99_ms", None), ("p99_ms", float("nan")),
                             ("max_ms", True), ("memory", None), ("skips", 1), ("sim_drops", 2)):
            with patch.dict(first, {key:changed}):
                new.write_text(json.dumps(report), encoding="ascii")
                self.assertEqual(cli("compare", old, new)[0], 1, key)
        for malformed in ('{"format": 1,"format": 2}', '{}', '{"private-secret":'):
            new.write_text(malformed, encoding="ascii")
            status, output = cli("compare", old, new)
            self.assertEqual(status, 1)
            self.assertNotIn("private-secret", output)

    def test_legacy_and_extended_reports(self):
        self.version = "0.7.0"
        self.assertEqual(self.run_fake("old", "--location", "Mesa")[0], 0)
        old = self.work/"old"
        new = self.root/"more.json"
        report = survey.read_json(old/"survey.json")
        report["future_field"] = 1
        site = report["locations"]["Mesa"]
        site.update(load_ms=None, startup=None, steady=None)
        for row in site["routes"].values():
            row.update(memory=None, sample_begin_ms=None)
        new.write_text(json.dumps(report), encoding="ascii")
        for paths in ((old, new), (new, old)):
            status, output = cli("compare", *paths)
            self.assertEqual(status, 0, output)
            self.assertIn("load n/a", output)
            self.assertIn("p99 +0.000", output)
            self.assertIn("memory n/a/n/a", output)

    def test_additional_location_from_auditor(self):
        with patch.dict(survey.bench.ROUTES, {"Future": {"Future/bridge":10000}}):
            status, output = self.run_fake("extended", "--location", "Future")
            self.assertEqual(status, 0, output)
            self.assertIn("Future/bridge", output)
            self.assertEqual(cli("compare", self.work/"extended", self.work/"extended")[0], 0)

    def test_only_complete_release_sweeps_can_use_common(self):
        for tag, release, count in (("four", "0.4.3", 4), ("five", "0.7.0", 5), ("six", "0.8.0", 6)):
            self.version = release
            status, text = self.run_fake(tag)
            self.assertEqual(status, 0, text)
            self.assertEqual(len(survey.load_report(self.work/tag)), count)
        for tag, count in (("four", 4), ("five", 5)):
            old, new = self.work/tag, self.work/"six"
            self.assertEqual(cli("compare", old, new)[0], 1)
            for paths, extra in (((old, new), "Candidate"), ((new, old), "Baseline")):
                status, text = cli("compare", "--common", *paths)
                self.assertEqual(status, 0, text)
                self.assertEqual(text.count(" delta "), count)
                self.assertIn(extra + " only", text)
                self.assertIn("Estuary", text)
                self.assertNotIn("Estuary delta", text)
        self.assertEqual(self.run_fake("partial", "--location", "Mesa")[0], 0)
        self.assertEqual(cli("compare", old, self.work/"partial", "--common")[0], 1)
        sample = survey.read_json(new/"survey.json")
        candidate = self.root/"incomplete.json"
        # Even a rewritten request list must match the release itinerary.
        sample["locations"].pop(sample["requested"].pop())
        candidate.write_text(json.dumps(sample), encoding="ascii")
        self.assertEqual(cli("compare", old, candidate, "--common")[0], 1)
        sample["locations"]["Mesa"]["version"] = "0.7.0"
        candidate.write_text(json.dumps(sample), encoding="ascii")
        self.assertEqual(cli("compare", old, candidate)[0], 1)

    def test_shared_memory_peaks_and_explicit_omissions(self):
        for version, count in (("0.8.0", 14), ("0.8.1", 15)):
            self.version = version
            status, text = self.run_fake(version.replace(".", ""))
            self.assertEqual(status, 0, text)
            report = survey.load_report(self.work/version.replace(".", ""))
            self.assertEqual(sum(len(info["routes"]) for info in report.values()), count)
        old = self.work/"080"
        new = self.root/"large.json"
        raw = survey.read_json(self.work/"081"/"survey.json")
        site = raw["locations"]["Estuary"]
        self.assertEqual(site["steady"]["private_bytes"], 32 << 20)
        self.assertEqual(site["process"]["private_bytes"], 32 << 20)
        site["load_ms"] = 1100
        new.write_text(json.dumps(raw), encoding="ascii")
        self.assertEqual(cli("compare", old, new)[0], 1)
        self.assertEqual(cli("compare", new, new)[0], 0)
        for paths, side, sign in (((old, new), "Candidate", "+"), ((new, old), "Baseline", "-")):
            status, text = cli("compare", *paths, "--common")
            self.assertEqual(status, 0, text)
            self.assertIn(side+" only (excluded from deltas): Estuary/drydock", text)
            self.assertEqual(text.count("Estuary/drydock"), 1)
            self.assertNotIn("pier_turn", text)
            self.assertIn("Estuary delta   load "+sign+"100.000 ms", text)
            final = text.split("Estuary delta")[1]
            self.assertIn("startup", final)
            self.assertIn("process    excluded", final)
            self.assertIn("steady (3 shared routes) +0.000/+0.000", final)
            self.assertNotIn("32.000", final)
            self.assertEqual(final.count("  Estuary/"), 3)
        status, text = cli("compare", new, new, "--common")
        self.assertEqual(status, 0, text)
        self.assertIn("Estuary/drydock   p99", text)
        self.assertIn("pier_turn through 83218", text)
        self.assertNotIn("excluded", text)

    def test_common_cannot_hide_wrong_version_or_invalid_unpaired_route(self):
        self.version = "0.8.0"
        self.assertEqual(self.run_fake("old")[0], 0)
        self.version = "0.8.1"
        self.assertEqual(self.run_fake("new")[0], 0)
        old = self.work/"old"
        raw = survey.read_json(self.work/"new"/"survey.json")
        candidate = self.root/"candidate.json"
        site = raw["locations"]["Estuary"]
        routes = site["routes"]
        dock = routes["Estuary/drydock"]

        def rejected():
            candidate.write_text(json.dumps(raw), encoding="ascii")
            status, text = cli("compare", old, candidate, "--common")
            self.assertEqual(status, 1, text)
            self.assertNotIn("Deltas are", text)

        for target, key, value in (
                (site, "version", "0.8.0"), (site, "sky", "cloud"), (site, "device_key", "1"*64),
                (dock, "ticks", 171499), (dock, "final_m", "(200, 6.5, 901)"), (dock, "skips", 1),
                (dock["segments"][0], "end_tick", 74544), (dock["segments"][1], "id", "other"),
                (routes["Estuary/loft"]["segments"][0], "id", "inconsistent"),
                (site, "routes", dict(reversed(list(routes.items()))))):
            with self.subTest(key=key), patch.dict(target, {key:value}):
                rejected()
        with patch.dict(dock):
            del dock["segments"]
            rejected()
        with patch.dict(routes):
            del routes["Estuary/drydock"]
            rejected()
        for version in ("0.8", "0.8.01", "0.8.1-preview", "0.8.0"):
            for info in raw["locations"].values():
                info["version"] = version
            rejected()

    def test_longshore_comparisons_keep_prior_passes_and_exclude_new_peaks(self):
        for version, count in (("0.8.0", 14), ("0.8.1", 15), ("0.8.2", 17)):
            self.version = version
            tag = version.replace(".", "")
            status, text = self.run_fake(tag)
            self.assertEqual(status, 0, text)
            report = survey.load_report(self.work/tag)
            self.assertEqual(sum(len(site["routes"]) for site in report.values()), count)
        large = self.work/"082"
        estuary = report["Estuary"]
        self.assertEqual(estuary["steady"]["private_bytes"], 96 << 20)
        self.assertEqual(estuary["routes"]["Estuary/airfield"]["memory"]["private_bytes"], 64 << 20)
        status, text = cli("compare", large, large)
        self.assertEqual(status, 0, text)
        self.assertIn("Estuary/gardens   p99", text)
        self.assertIn("arrival through 169800", text)
        self.assertNotIn("excluded", text)
        for tag, n in (("080", 3), ("081", 4)):
            older = self.work/tag
            for a, b, side in ((older, large, "Candidate"), (large, older, "Baseline")):
                self.assertEqual(cli("compare", a, b)[0], 1)
                status, text = cli("compare", a, b, "--common")
                self.assertEqual(status, 0, text)
                self.assertIn(side+" only (excluded from deltas)", text)
                self.assertIn("Estuary/airfield, Estuary/gardens", text)
                final = text.split("Estuary delta")[1]
                self.assertIn(f"steady ({n} shared routes) +0.000/+0.000", final)
                self.assertEqual(final.count("  Estuary/"), n)
                self.assertNotIn("passage", final)
                self.assertNotIn("arrival through", final)

    def test_saved_passage_metadata_and_clock_are_rechecked(self):
        self.version = "0.8.2"
        status, text = self.run_fake("route", "--location", "Estuary")
        self.assertEqual(status, 0, text)
        data = survey.read_json(self.work/"route"/"survey.json")
        site = data["locations"]["Estuary"]
        routes = site["routes"]
        north, south = routes["Estuary/airfield"], routes["Estuary/gardens"]
        path = self.root/"edited.json"
        for target, key, value in (
                (site, "cap", 144), (site, "version", "0.8.1"), (site, "version", "0.8.02"),
                (site, "load_ms", 0), (site["process"], "last_ms", north["sample_begin_ms"]),
                (north, "sample_begin_ms", south["sample_begin_ms"]),
                (south, "sample_begin_ms", north["sample_begin_ms"] + north["sample_ms"] - .001),
                (north, "sample_begin_ms", north["sample_begin_ms"] + .0002),
                (north, "ticks", 169801), (south, "final_m", north["final_m"]),
                (north, "final_m", "(200.0001526, 6.4993014, -1900.000122)"),
                (south, "final_m", "(-200.0004578, 6.5002089, 1900.0000000)"),
                (south["memory"], "private_at_ms", north["sample_begin_ms"]),
                (north["segments"][1]["memory"], "working_set_at_ms", north["sample_begin_ms"]),
                (north["segments"][0], "end_tick", 18407), (south["segments"][1], "id", "private_label"),
                (site, "routes", dict(list(routes.items())[:-1]))):
            with self.subTest(key=key), patch.dict(target, {key: value}):
                path.write_text(json.dumps(data), encoding="ascii")
                # Comparing an altered report to itself cannot establish validity.
                status, text = cli("compare", path, path)
                self.assertEqual(status, 1, text)
                self.assertNotIn("private_label", text)

    def test_require_comparable_segments_and_validate_summaries(self):
        status, output = self.run_fake("a", "--location", "Estuary")
        self.assertEqual(status, 0, output)
        self.assertIn("fan_bridge through 43800", output)
        self.assertIn("at tick 740", output)
        old = self.work/"a"
        new = self.root/"candidate.json"
        report = survey.read_json(old/"survey.json")
        row = report["locations"]["Estuary"]["routes"]["Estuary/foundry"]
        part = row["segments"][1]
        self.assertEqual(cli("compare", old, old)[0], 0)
        for target, key, value in (
                (part, "id", "curve"), (part, "id", "copper_span"), (part, "id", "../private-label"),
                (part, "end_tick", 43801), (part, "max_tick", 43802), (part, "memory", None),
                (part, "end_offset_us", 101000), (part, "frames", 35), (part, "max_ms", 30),
                (row, "segments", []), (row, "segments", row["segments"][:-1]),
                (row, "contacts", True), (row, "max_tick", 745), (row, "gt8_33", 2),
                (row, "start_tick", 750), (row, "final_m", "(0,0,0)")):
            with self.subTest(key=key), patch.dict(target, {key: value}):
                new.write_text(json.dumps(report), encoding="ascii")
                status, output = cli("compare", old, new)
                self.assertEqual(status, 1, output)
                self.assertNotIn("private-label", output)
        del row["segments"]
        new.write_text(json.dumps(report), encoding="ascii")
        self.assertEqual(cli("compare", old, new)[0], 1)
        self.assertEqual(cli("compare", new, new)[0], 0)

    def test_strict_audit_parity(self):
        path = self.root/"benchmark.json"
        for change in ("none", "skips", "contacts", "sim_drops", "clamped_us", "ticks",
                       "start_tick", "fps", "over100", "dummy", "failed", "missing", "partial"):
            data, memory = fixture()
            if change == "dummy":
                data["audio"] = "Dummy"
            elif change == "failed":
                data["failures"] = ["private label"]
            elif change == "partial":
                data["runs"].pop()
            elif change == "missing":
                del data["runs"][0]["over50"]
            elif change != "none":
                data["runs"][0][change] = 1
            path.write_text(json.dumps(data), encoding="ascii")
            with redirect_stdout(io.StringIO()):
                expected = survey.bench.main([str(path), "--strict"])
            actual = survey.summarize(data, memory, 0)
            self.assertEqual(bool(actual["issues"]), bool(expected), change)
            self.assertNotIn("private label", json.dumps(actual))

    @unittest.skipUnless(os.name == "nt" and sys.maxsize > 2**32, "Windows x64 child fixture")
    def test_windows_child_uses_memory(self):
        runner = self.root/"fixture.py"
        runner.write_text(
            'import subprocess, sys\n'
            'launcher = bytearray(48 << 20)\n'
            'child = "import time;time.sleep(.25);buf=bytearray(16 << 20);time.sleep(.4)"\n'
            'subprocess.run([sys.executable, "-I", "-B", "-c", child], check=True)\n', encoding="ascii")
        exe = Path(sys.executable).resolve()
        env = survey.environment(self.root, "pilot")
        status, samples = survey.monitor([runner], exe, self.root, self.root/"log", env, 5)
        self.assertEqual(status, 0)
        self.assertGreater(len(samples), 3)
        for i in (1, 2):
            self.assertGreater(max(s[i] for s in samples)-min(s[i] for s in samples), 12 << 20)
        self.assertLess(max(s[2] for s in samples), 48 << 20)

    @unittest.skipUnless(os.name == "nt" and sys.maxsize > 2**32, "Windows x64 child fixture")
    def test_failed_runner_releases_its_child(self):
        import msvcrt
        runner = self.root/"failure.py"
        child = ("import msvcrt,time\n"
                 "f=open('held', 'w+b')\n"
                 "f.write(b'x')\nf.flush()\nf.seek(0)\n"
                 "msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)\n"
                 "print('locked',flush=True)\n"
                 "time.sleep(8)\n")
        runner.write_text(
            'import subprocess,sys\n'
            f'p=subprocess.Popen([sys.executable,"-I","-B","-c",{child!r}],stdout=subprocess.PIPE)\n'
            'sys.exit(7 if p.stdout.readline().strip()==b"locked" else 2)\n', encoding="ascii")
        status, _ = survey.monitor([runner], Path(sys.executable).resolve(), self.root,
                                   self.root/"log", survey.environment(self.root, "pilot"), 5)
        self.assertEqual(status, 7)
        with (self.root/"held").open("r+b") as held:
            deadline = time.monotonic() + 2
            while True:
                try:
                    msvcrt.locking(held.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() > deadline:
                        self.fail("Runner exited but its synthetic child still holds the file")
                    time.sleep(.01)
            msvcrt.locking(held.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == "__main__":
    unittest.main()
