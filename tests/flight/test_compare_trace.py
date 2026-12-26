"""Run python -B tests/flight/test_compare_trace.py. All fixtures live in memory."""

from contextlib import redirect_stderr, redirect_stdout
import csv
import io
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_trace as ct


BASE = "time_ms,roll_dps,pitch_dps,yaw_dps,pack_v"
TARGET = ",setpoint_roll_dps,setpoint_pitch_dps,setpoint_yaw_dps"
RPM = ",rpm_rr,rpm_fr,rpm_rl,rpm_fl"
LEGACY = ("trace,phase,tick,r,p,y,t,x_m,y_m,z_m,vx,vy,vz,qx,qy,qz,qw,"
          "roll_dps,pitch_dps,yaw_dps,V,A,mAh,armed,drops")


def table(rows, header=BASE):
    buf = io.StringIO()
    buf.write(header + "\n")
    csv.writer(buf).writerows(rows)
    buf.seek(0)
    return buf


def read(rows, header=BASE, **kwargs):
    return ct.read_trace(table(rows, header), 0, 3000, **kwargs)


def roll(values, times=None):
    if times is None:
        times = range(len(values))
    return read([(t, v, 0, 0, 24) for t, v in zip(times, values)])


class Timing(unittest.TestCase):
    def test_manual_offset_units_and_signs(self):
        header = "time_us,roll_rad_s,pitch_rad_s,yaw_rad_s,pack_mv,current_ma"
        a = read([(0, 180, -90, 360, 24, 1.5), (1, 90, -45, 180, 23, 2)], BASE+",current_a")
        b = read([(18375, math.pi, -math.pi/2, math.tau, 24000, 1500),
                  (19375, math.pi/2, -math.pi/4, math.pi, 23000, 2000)], header, offset=-18375)
        self.assertEqual(a.times, b.times)
        for stats in ct.compare(a, b, 0, 1000, 1000)["channels"].values():
            self.assertAlmostEqual(stats["rmse"], 0.)
        self.assertEqual(ct.micros("0.002125", 1_000_000), 2125)
        self.assertEqual(ct.micros("0.00000000"), 0)

    def test_holdout_is_inclusive_and_excludes_extremes(self):
        rows = [(t, x, 0, 0, 22) for t, x in [(0, 700), (1, 5), (2, -4), (3, -700)]]
        t = ct.read_trace(table(rows), 1000, 2000)
        self.assertEqual(t.times, [1000, 2000])
        self.assertEqual([x["roll_dps"] for x in t.values], [5, -4])

    def test_reciprocal_pairs_exclude_edges_outside_support(self):
        a = roll([0, 1, 2, 3])
        b = ct.read_trace(table([(t, v, 0, 0, 24) for t, v in
                                 [(.2, 0), (1.2, 1), (2.2, 2), (3.2, 3)]]), 0, 4000)
        self.assertEqual(list(ct.pairs(a, b, 200)), [(1, 1), (2, 2)])
        self.assertEqual(list(ct.pairs(a, b, 199)), [])
        with self.assertRaisesRegex(ValueError, "reciprocal"):
            ct.compare(a, b, 0, 4000, 1000)
        result = ct.compare(a, b, 0, 4000, 1000, 200)
        self.assertEqual(result["observed_skew_ms"], .2)
        self.assertEqual(result["measured"]["paired_fraction"], .5)
        self.assertEqual(result["channels"]["roll_dps"]["status"], "gapped")

    def test_nearest_rejects_ties_and_reuse(self):
        sim = roll([0, 1, 2], [0, 1, 2])
        tied = roll([0, 1, 2, 3], [0, .5, 1.5, 2])
        self.assertEqual(list(ct.pairs(sim, tied, 500)), [(0, 0), (2, 3)])
        dense = roll([0, 1, 2, 3], [0, .5, .6, 2])
        sparse = roll([0, 1, 3], [0, .51, 2])
        self.assertEqual(list(ct.pairs(dense, sparse, 100)), [(0, 0), (1, 1), (3, 2)])

    def test_different_cadences_do_not_create_rows(self):
        a = roll([0, 100, 2, 3])
        b = roll([0, 2, 3], [0, 2, 3])
        report = ct.compare(a, b, 0, 3000, 1000)
        self.assertEqual(report["pairs"], 3)
        self.assertEqual(report["sim"]["paired_fraction"], .75)
        self.assertEqual(report["measured"]["paired_fraction"], 1.)
        self.assertEqual(report["measured"]["gaps_over_limit"], 1)
        score = report["channels"]["roll_dps"]
        self.assertEqual(score["rmse"], 0.)
        self.assertEqual(score["status"], "gapped")
        self.assertIsNone(score["peak_delta_ms"])

    def test_blank_sample_reports_gap_instead_of_bridging(self):
        a = roll([2, None, -1, -4])
        b = roll([2, 0, -1, -4])
        report = ct.compare(a, b, 0, 3000, 1000, event="roll")
        result = report["channels"]["roll_dps"]
        self.assertEqual(result["sim"]["blank_samples"], 1)
        self.assertEqual(result["missing_in_pairs"], 1)
        self.assertEqual(result["sim"]["max_gap_ms"], 2.)
        self.assertEqual(report["event"]["sim"]["status"], "gap")
        self.assertIsNone(report["event"]["delta_ms"])

    def test_absent_both_clocks_is_visible(self):
        a = roll([10, -10], [0, 3])
        result = ct.compare(a, a, 0, 3000, 1000, event="roll")
        self.assertEqual(result["sim"]["paired_fraction"], 1.)
        self.assertEqual(result["sim"]["max_gap_ms"], 3.)
        self.assertEqual(result["event"]["sim"]["status"], "gap")
        self.assertIsNone(result["event"]["delta_ms"])

    def test_invalid_windows_and_tolerances(self):
        a = roll([1, -1])
        for args in [(1000, 0, 1000, 0), (0, 1000, 0, 0), (0, 1000, 1000, -1),
                     (0, 1000, 1000, 1001)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                ct.compare(a, a, *args)

    def test_unobserved_tail_does_not_imply_no_crossing(self):
        a = roll([2, 1])
        b = roll([2, 1, -1, -3])
        result = ct.compare(a, b, 0, 3000, 1000, event="roll")
        self.assertEqual(result["event"]["sim"]["status"], "gap")
        self.assertEqual(result["event"]["measured"]["status"], "observed")
        self.assertIsNone(result["event"]["delta_ms"])


class Metrics(unittest.TestCase):
    def test_signed_residuals_peaks_and_sag(self):
        a = read([(0, 2, 0, 0, 24), (1, 5, 0, 0, 21), (2, -3, 0, 0, 23)])
        b = read([(0, -1, 0, 0, 24), (1, 2, 0, 0, 23), (2, 6, 0, 0, 22)])
        c = ct.compare(a, b, 0, 2000, 1000)["channels"]
        self.assertEqual(c["roll_dps"]["bias"], -1.)
        self.assertEqual(c["roll_dps"]["mae"], 5.)
        self.assertAlmostEqual(c["roll_dps"]["rmse"], math.sqrt(33))
        self.assertEqual(c["roll_dps"]["max_abs"], 9.)
        self.assertEqual(c["roll_dps"]["peak_delta_ms"], -1.)
        self.assertEqual(c["pack_v"]["sim"]["peak"], 21.)
        self.assertEqual(c["pack_v"]["sim"]["drop_from_first_v"], 3.)
        self.assertEqual(c["pack_v"]["measured"]["drop_from_first_v"], 2.)

    def test_reversal_separates_command_and_body(self):
        def rates(xs):
            return read([(i, x, 0, 0, 24, 10 if i == 0 else -10, 0, 0)
                         for i, x in enumerate(xs)], BASE+TARGET)
        a, b = rates([10, 4, 0, -7]), rates([10, 5, 1, -2])
        result = ct.compare(a, b, 0, 3000, 1000, event="roll")
        obs = result["event"]
        self.assertEqual(obs["sim"]["bracket_ms"], [1., 2.])
        self.assertEqual(obs["measured"]["setpoint"]["from_start_ms"], 1.)
        self.assertEqual(obs["measured"]["command_to_rate_ms"], 2.)
        self.assertEqual(obs["delta_ms"], -1.)
        self.assertAlmostEqual(result["tracking_rmse_dps"]["roll"]["sim"], math.sqrt(305/4))

    def test_catch_requires_descent_and_real_vertical_samples(self):
        def catch(up, y):
            return read([(i, 0, 0, 0, 24, v, h) for i, (v, h) in enumerate(zip(up, y))],
                        BASE+",up_mps,height_m")
        a = catch([-4, -2, .1, 1], [12, 11.9, 11.8, 11.85])
        b = catch([-4, -3, -.2, 1], [32, 31.9, 31.8, 31.7])
        event = ct.compare(a, b, 0, 3000, 1000, event="catch")["event"]
        self.assertEqual(event["sim"]["from_start_ms"], 2)
        self.assertAlmostEqual(event["sim"]["drop_m"], .2)
        self.assertAlmostEqual(event["measured"]["drop_m"], .3)
        self.assertEqual(event["delta_ms"], -1)
        self.assertEqual(ct.crossing(catch([1, -1], [5, 4]), "catch", 0, 1000, 1000)["status"], "invalid_start")
        self.assertEqual(ct.crossing(roll([1, -1]), "catch", 0, 1000, 1000)["status"], "unavailable")

    def test_wrong_sign_no_crossing_and_empty_channel(self):
        a, b = roll([-1, 1]), roll([1, -1])
        self.assertIsNone(ct.compare(a, b, 0, 1000, 1000, event="roll")["event"]["delta_ms"])
        self.assertEqual(ct.crossing(roll([1, 1]), "roll", 0, 1000, 1000)["status"], "no_crossing")
        missing = ct.compare(a, roll([None, None]), 0, 1000, 1000)["channels"]["roll_dps"]
        self.assertEqual(missing["status"], "insufficient")
        self.assertNotIn("rmse", missing)


class CsvContract(unittest.TestCase):
    def test_replay_legacy_and_extended_motor_order(self):
        def exported(extended, drops=0):
            header = LEGACY + (TARGET+RPM if extended else "")
            values = dict(trace="power", phase="left", r=.8, p=.7, y=.6, vy=-6, y_m=3,
                          roll_dps=4, pitch_dps=5, yaw_dps=-6, V=23, A=6, drops=drops,
                          setpoint_roll_dps=400, setpoint_pitch_dps=500, setpoint_yaw_dps=-600,
                          rpm_rr=101, rpm_fr=202, rpm_rl=303, rpm_fl=404)
            return table([[dict(values, trace=n, tick=t).get(k, 0) for k in header.split(",")]
                          for n in ("coast", "power") for t in (1, 2)], header)
        old = ct.read_trace(exported(False), 0, 2000, replay="power")
        self.assertEqual(old.times, [1000, 2000])
        self.assertNotIn("setpoint_roll_dps", old.columns)
        self.assertNotIn("rpm_fr", old.columns)
        self.assertEqual([old.values[0][n] for n in ("pack_v", "current_a", "up_mps", "height_m")],
                         [23, 6, -6, 3])
        new = ct.read_trace(exported(True), 0, 2000, replay="power")
        self.assertEqual([new.values[0][n] for n in ct.TARGETS], [400, 500, -600])
        self.assertEqual([new.values[0][n] for n in ct.RPM], [101, 202, 303, 404])
        with self.assertRaisesRegex(ValueError, "dropped"):
            ct.read_trace(exported(True, drops=1), 0, 2000, replay="coast")

    def test_bad_schema_numbers_and_clocks(self):
        for header in [BASE+",serial", BASE+",pack_mv", BASE+",time_us", BASE+",setpoint_roll_dps",
                       BASE.replace("roll_dps", "roll"), BASE.replace("pack_v", "pack")]:
            with self.subTest(header=header), self.assertRaises(ValueError):
                read([], header)
        for times in ([0, 0], [1, 0], [0, .0001], [0, "NaN"], [0, "1e999999"]):
            with self.subTest(times=times), self.assertRaises(ValueError):
                roll([1, 2], times)
        for value in ["nan", "inf", "malformed"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                roll([value, 1])
        with self.assertRaises(ValueError):
            read([(0, 1, 2, 3, 4, -1)], BASE+",rpm_rr")
        with self.assertRaises(ValueError):
            read([(0, 1, 2, 3), (1, 2, 3, 4)])

    def test_cli_output_and_errors_omit_untrusted_values(self):
        argv = ["compare_trace.py", "private_sim.csv", "private_flight.csv", "--holdout-ms", "0", "1",
                "--max-gap-ms", "1", "--offset-ms", "-2"]
        left = [(0, 1, 2, 3, 4), (1, 2, 3, 4, 5)]
        for broken in (False, True):
            right = [(2, "do-not-log" if broken else 1, 2, 3, 4), (3, 2, 3, 4, 5)]
            text = io.StringIO()
            with patch.object(sys, "argv", argv), patch.object(Path, "open", side_effect=[table(left), table(right)]), \
                    redirect_stdout(text), redirect_stderr(text):
                if broken:
                    with self.assertRaises(SystemExit):
                        ct.main()
                else:
                    ct.main()
                    report = json.loads(text.getvalue())
                    self.assertEqual(report["pairs"], 2)
                    self.assertEqual(report["offset_ms"], -2)
            self.assertNotIn("private_", text.getvalue())
            self.assertNotIn("do-not-log", text.getvalue())


if __name__ == "__main__":
    unittest.main()
