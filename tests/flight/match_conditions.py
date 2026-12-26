"""Check local JSON declarations before running compare_trace.py. No scoring or fitting.

Use python -B tests/flight/match_conditions.py PAIR.json. Only a match emits
timing arguments. Keep the input outside the checkout. See docs/Match-Conditions.md.
"""

from decimal import Decimal, DecimalException
import json
from pathlib import Path
import re
import sys

from compare_trace import micros


LIMIT = 2 * 1024 * 1024
LABELS = ("airframe", "motor", "prop", "pack", "controller", "rate_type", "camera", "maneuver")
# Inclusive bounds in the supplied units. These catch input errors, not physical suitability.
RANGES = {
    "mass_g": (Decimal("0.001"), 100000), "pack_resistance_mohm": (Decimal("0.001"), 10000),
    "initial_charge_pct": (0, 100), "tilt_deg": (-90, 90), "hfov_deg": (1, 179),
}
ENTRY = {
    "entry_forward_mps": (-500, 500), "entry_up_mps": (-500, 500),
    "entry_roll_deg": (-180, 180), "entry_pitch_deg": (-90, 90),
}
RATES = {"rc_rate": 255, "srate": 255, "expo_pct": 100}
SIDE = (*LABELS, *RANGES, *RATES, "window_ms", "commands")
CLOCK = ("offset_ms", "max_gap_ms", "max_skew_ms")
ROOT = ("sim", "reference", "reference_kind", "reference_capture", "calibration", *CLOCK)


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate key")
    return result


def read_pair(path):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("oversized document")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique, parse_float=Decimal)


def label(value):
    return (isinstance(value, str) and value.casefold() not in ("unknown", "none", "unspecified") and
            re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", value))


def number(value, low, high):
    # Bound precision so a tiny nonzero difference cannot disappear in the report.
    return (type(value) in (int, Decimal) and low <= value <= high and
            (type(value) is int or value.as_tuple().exponent >= -12))


def time_us(value):
    if type(value) not in (int, Decimal):
        raise ValueError("numeric time required")
    return micros(value)


def ms(us):
    return str(Decimal(us) / 1000)


def window(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("window")
    first, last = map(time_us, value)
    if first >= last:
        raise ValueError("window order")
    return first, last


def commands(rows, bounds):
    """A held input at the inclusive start, then changes on this stream's clock."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("commands")
    result = []
    for row in rows:
        if (not isinstance(row, list) or len(row) != 5 or
                not all(number(v, -1, 1) for v in row[1:4]) or not number(row[4], 0, 1)):
            raise ValueError("stick channels")
        stamp = time_us(row[0])
        if result and stamp <= result[-1][0]:
            raise ValueError("command order")
        if bounds and (stamp > bounds[1] or (not result and stamp != bounds[0])):
            raise ValueError("command coverage")
        result.append((stamp, row[1:]))
    return result


def check(data):
    missing, invalid, different, unreported, deltas = [], [], [], [], {}

    def fields(obj, required, prefix="", optional=()):
        if not isinstance(obj, dict) or set(obj).difference(required, optional):
            invalid.append(prefix + "schema")
        obj = obj if isinstance(obj, dict) else {}
        missing.extend(prefix + key for key in required if key not in obj or obj[key] is None)
        return obj

    def parsed(key, fn, value, *args):
        if value is not None:
            try:
                return fn(value, *args)
            except (ValueError, DecimalException):
                invalid.append(key)
        return None

    data = fields(data, ROOT, optional=("tolerance",))
    kind = data.get("reference_kind")
    if kind not in (None, "synthetic", "recorded"):
        invalid.append("reference_kind")
        kind = None
    capture = data.get("reference_capture")
    if capture is not None and not label(capture):
        invalid.append("reference_capture")
    tolerance = fields(data.get("tolerance", {}), (), "tolerance.", (*RANGES, *ENTRY))
    for key, (lo, hi) in (RANGES | ENTRY).items():
        if key in tolerance and not number(tolerance[key], 0, hi - lo):
            invalid.append("tolerance." + key)

    offset, gap, skew = (parsed(k, time_us, data.get(k)) for k in CLOCK)
    if gap is not None and gap <= 0:
        invalid.append("max_gap_ms")
    if skew is not None and (skew < 0 or (gap is not None and skew > gap)):
        invalid.append("max_skew_ms")
    sides, windows, inputs = [], [], []
    for name in ("sim", "reference"):
        prefix = name + "."
        side = fields(data.get(name, {}), SIDE, prefix, ENTRY)
        sides.append(side)
        for key in LABELS:
            if side.get(key) is not None and not label(side[key]):
                invalid.append(prefix + key)
        for key, bounds in (RANGES | ENTRY).items():
            if side.get(key) is not None and not number(side[key], *bounds):
                invalid.append(prefix + key)
        for key, limit in RATES.items():
            row = side.get(key)
            if row is not None and (not isinstance(row, list) or len(row) != 3 or
                                    not all(type(v) is int and 0 <= v <= limit for v in row)):
                invalid.append(prefix + key)
        bounds = parsed(prefix + "window_ms", window, side.get("window_ms"))
        windows.append(bounds)
        inputs.append(parsed(prefix + "commands", commands, side.get("commands"), bounds))

    sim, ref = sides
    calibration = data.get("calibration")
    if calibration is not None:
        if not isinstance(calibration, list):
            invalid.append("calibration")
        else:
            for row in calibration:
                if (not isinstance(row, dict) or set(row) != {"capture", "maneuver"} or
                        not all(label(v) for v in row.values())):
                    invalid.append("calibration")
                    break
                if label(capture) and capture.casefold() == row["capture"].casefold():
                    different.append("calibration.capture_reused")
                if any(label(s.get("maneuver")) and s["maneuver"].casefold() == row["maneuver"].casefold()
                       for s in sides):
                    different.append("calibration.maneuver_reused")

    if not invalid:
        for key in (*LABELS, *RATES, *RANGES, *ENTRY):
            a, b = sim.get(key), ref.get(key)
            if key in ENTRY:
                if a is None and b is None and key not in tolerance:
                    unreported.append(key)
                else:
                    if a is None:
                        missing.append("sim." + key)
                    if b is None:
                        missing.append("reference." + key)
            if a is None or b is None or a == b:
                continue
            if key in RANGES or key in ENTRY:
                delta = Decimal(a) - Decimal(b)
                deltas[key] = float(delta)
                if abs(delta) <= tolerance.get(key, 0):
                    continue
            different.append(key)
        if offset is not None and all(windows) and windows[0] != tuple(t+offset for t in windows[1]):
            different.append("window_ms")
        if offset is not None and all(inputs):
            if len(inputs[0]) != len(inputs[1]):
                different.append("commands.count")
            for (t, a), (u, b) in zip(*inputs):
                if t != u + offset:
                    different.append("commands.time_ms")
                for axis, x, y in zip(("roll", "pitch", "yaw", "throttle"), a, b):
                    if x != y:
                        different.append("commands." + axis)

    status = "invalid" if invalid else "incomplete" if missing else "mismatch" if different else "match"
    report = dict(status=status, basis="declarations_only", reference_kind=kind,
                  missing=missing, invalid=invalid, differences=sorted(set(different)),
                  sim_minus_reference=deltas, unreported_entry=unreported)
    if status == "match":
        report["calibration"] = "separate_declared" if calibration else "none_declared"
        start, end = windows[0]
        report["comparison_args"] = ["--holdout-ms", ms(start), ms(end), "--offset-ms", ms(offset),
                                     "--max-gap-ms", ms(gap), "--max-skew-ms", ms(skew)]
    return report


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    try:
        if len(args) != 1:
            raise ValueError("expected one input")
        report = check(read_pair(Path(args[0])))
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError):
        report = {"status": "invalid", "invalid": ["input"]}
    print(json.dumps(report, allow_nan=False, indent=2))
    return {"match": 0, "mismatch": 1, "incomplete": 1, "invalid": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
