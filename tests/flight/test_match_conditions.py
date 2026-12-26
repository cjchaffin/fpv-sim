"""Offline synthetic tests for the paired conditions and the example in the guide."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_trace as trace
import match_conditions as gate

GUIDE = (HERE.parents[1] / "docs/Match-Conditions.md").read_text(encoding="utf-8")
EXAMPLE = re.search(r"\x60{3}json\n(.*?)\n\x60{3}", GUIDE, re.S)[1]


def example():
    return json.loads(EXAMPLE)


def run(data, expected=0):
    raw = data if isinstance(data, bytes) else json.dumps(data).encode()
    out = io.StringIO()
    with patch.object(Path, "open", return_value=io.BytesIO(raw)), redirect_stdout(out):
        code = gate.main(["private/path.json"])
    report = json.loads(out.getvalue())
    if code != expected or ("comparison_args" in report) != (code == 0):
        raise AssertionError((code, expected, report))
    if "private" in out.getvalue():
        raise AssertionError("input label appeared in a report")
    return report


class Conditions(unittest.TestCase):
    def test_guide_and_existing_scorer(self):
        report = run(b"\xef\xbb\xbf" + EXAMPLE.encode())
        self.assertEqual(report["status"], "match")
        self.assertEqual(report["basis"], "declarations_only")
        self.assertEqual(report["reference_kind"], "synthetic")
        self.assertEqual(report["calibration"], "separate_declared")
        self.assertEqual(report["sim_minus_reference"], {"mass_g": -.3, "entry_up_mps": .05})
        self.assertEqual(report["unreported_entry"], [])
        # Exercise the real comparison CLI with normalized synthetic 1 kHz traces.
        def csv(offset):
            rows = [f"{t * 1000 + offset},0,0,0,24,{t - 5000}" for t in range(4750, 5501)]
            return io.StringIO("time_us,roll_dps,pitch_dps,yaw_dps,pack_v,up_mps\n" + "\n".join(rows))
        args = ["compare_trace.py", "sim", "ref", "--event", "catch", *report["comparison_args"]]
        out = io.StringIO()
        with patch.object(sys, "argv", args), patch.object(Path, "open", side_effect=[csv(0), csv(18375)]), \
                redirect_stdout(out):
            trace.main()
        scored = json.loads(out.getvalue())
        self.assertEqual(scored["pairs"], 751)
        self.assertEqual(scored["event"]["delta_ms"], 0)
        self.assertEqual(scored["offset_ms"], -18.375)

    def test_every_required_field(self):
        for side in ("sim", "reference", None):
            for key in (gate.SIDE if side else gate.ROOT):
                with self.subTest(side=side, key=key):
                    data = example()
                    del (data[side] if side else data)[key]
                    report = run(data, 1)
                    self.assertEqual(report["status"], "incomplete")
                    self.assertIn(f"{side}.{key}" if side else key, report["missing"])

    def test_setup_mismatches_do_not_disclose_labels(self):
        data = example()
        for key in gate.LABELS:
            data["reference"][key] = "private-label"
        for key in gate.RATES:
            data["sim"][key][1] += 1
        for key in (*gate.RANGES, *gate.ENTRY):
            data["sim"][key] -= 1
        data.pop("tolerance")
        report = run(data, 1)
        self.assertEqual(report["status"], "mismatch")
        self.assertCountEqual(report["differences"], (*gate.LABELS, *gate.RATES, *gate.RANGES, *gate.ENTRY))

    def test_entry_is_optional_except_when_supplied_or_requested(self):
        data = example()
        for side in ("sim", "reference"):
            for key in gate.ENTRY:
                del data[side][key]
        self.assertEqual(run(data, 1)["missing"], ["sim.entry_up_mps", "reference.entry_up_mps"])
        del data["tolerance"]["entry_up_mps"]
        self.assertCountEqual(run(data)["unreported_entry"], gate.ENTRY)
        data["sim"]["entry_roll_deg"] = 0
        self.assertIn("reference.entry_roll_deg", run(data, 1)["missing"])

    def test_exact_tolerance_boundary(self):
        data = example()
        data["tolerance"] = {"mass_g": .3, "entry_up_mps": .05}
        run(data)
        data["tolerance"]["mass_g"] = .299999
        self.assertEqual(run(data, 1)["differences"], ["mass_g"])
        data["tolerance"].clear()
        self.assertCountEqual(run(data, 1)["differences"], ("entry_up_mps", "mass_g"))

    def test_separate_calibration_and_reference(self):
        data = example()
        data["reference_kind"] = "recorded"
        data["calibration"].append({"capture": "HOLDOUT-B", "maneuver": "DESCENT-CATCH"})
        self.assertCountEqual(run(data, 1)["differences"],
                              ["calibration.capture_reused", "calibration.maneuver_reused"])
        data["calibration"] = []
        self.assertEqual(run(data)["calibration"], "none_declared")

    def test_window_and_command_alignment(self):
        data = example()
        data["offset_ms"] *= -1
        self.assertEqual(run(data, 1)["differences"], ["commands.time_ms", "window_ms"])
        data = example()
        data["max_skew_ms"] = 1
        data["reference"]["commands"][1] = [4769.376, .2, -.1, .4, .6]
        self.assertCountEqual(run(data, 1)["differences"], ["commands." + key for key in
                              ("roll", "pitch", "yaw", "throttle", "time_ms")])
        data["reference"]["commands"].pop()
        self.assertEqual(run(data, 1)["differences"], ["commands.count"])

    def test_malformed_clock_or_command(self):
        for key, value in (("offset_ms", "0"), ("offset_ms", False), ("offset_ms", .0004),
                           ("max_gap_ms", 0), ("max_skew_ms", -1), ("max_skew_ms", 2)):
            data = example()
            data[key] = value
            self.assertIn(key, run(data, 2)["invalid"])
        for value in ([], "private", [[4750, 0, 0, 0]], [[4750, 0, 0, 0, -.5]],
                      [[4750, 0, -1.1, 0, 0]], [[4750, 0, 0, False, 0]], [[4751, 0, 0, 0, 0]],
                      [[4750, 0, 0, 0, 0], [4750, 0, 0, 0, .5]],
                      [[4750, 0, 0, 0, 0], [5501, 0, 0, 0, .5]]):
            data = example()
            data["sim"]["commands"] = value
            self.assertIn("sim.commands", run(data, 2)["invalid"])

    def test_malformed_setup(self):
        for key, value in (("prop", "unknown"), ("camera", "private/name"), ("controller", []),
                           ("mass_g", -1), ("mass_g", False), ("pack_resistance_mohm", 0),
                           ("initial_charge_pct", 101), ("hfov_deg", 180), ("tilt_deg", float("nan")),
                           ("entry_up_mps", float("inf")), ("rc_rate", [1, 2]), ("srate", [1, 256, 1]),
                           ("expo_pct", [0, 101, 3]), ("rc_rate", [0, 10.5, 0]), ("window_ms", [1, 1])):
            data = example()
            data["sim"][key] = value
            self.assertIn("sim." + key, run(data, 2)["invalid"])
        for key, value in (("calibration", {}), ("calibration", [{"capture": "private"}]),
                           ("reference_kind", "private"), ("tolerance", {"mass_g": -1}),
                           ("tolerance", {"private": 1}), ("private", False), ("sim", False)):
            data = example()
            data[key] = value
            run(data, 2)

    def test_invalid_document_or_invocation(self):
        for data in (b"\xff", b'{"private":1,"private":2}', b'{"sim":{"mass_g":2,"mass_g":3}}',
                     b"[" * 2000, b" " * (gate.LIMIT + 1), [], 42):
            self.assertEqual(run(data, 2)["status"], "invalid")
        for args in ([], ["private", "private"], ["private"]):
            out = io.StringIO()
            with patch.object(Path, "open", side_effect=OSError("private path")), redirect_stdout(out):
                self.assertEqual(gate.main(args), 2)
            self.assertNotIn("private", out.getvalue())


if __name__ == "__main__":
    unittest.main()
