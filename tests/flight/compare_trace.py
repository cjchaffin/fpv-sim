"""Compare two converted CSV traces on a declared maneuver. No fitting or interpolation."""

import argparse
from bisect import bisect_left
import csv
from dataclasses import dataclass
from decimal import Decimal, DecimalException
import json
import math
from pathlib import Path


AXES = ("roll", "pitch", "yaw")
RATES = tuple(f"{axis}_dps" for axis in AXES)
TARGETS = tuple(f"setpoint_{axis}_dps" for axis in AXES)
RPM = ("rpm_rr", "rpm_fr", "rpm_rl", "rpm_fl")
CHANNELS = RATES + TARGETS + ("pack_v", "current_a") + RPM + ("up_mps", "height_m")
CLOCKS = {"time_s": 1_000_000, "time_ms": 1000, "time_us": 1}
UNITS = {name: (name, 1.) for name in CHANNELS}
UNITS.update({name.removesuffix("_dps") + "_rad_s": (name, 180 / math.pi)
              for name in RATES + TARGETS})
UNITS.update(pack_mv=("pack_v", .001), current_ma=("current_a", .001))
REPLAY = ("trace,phase,tick,r,p,y,t,x_m,y_m,z_m,vx,vy,vz,qx,qy,qz,qw,"
          "roll_dps,pitch_dps,yaw_dps,V,A,mAh,armed,drops").split(",")


@dataclass
class Trace:
    columns: set
    times: list  # integer microseconds, on the simulation clock
    values: list  # a blank is absent, never a zero


def micros(text, scale=1000):
    try:
        value = Decimal(text)
        if value.is_zero():
            return 0
        if value.is_finite() and -6 <= value.adjusted() <= 15 and len(value.as_tuple().digits) <= 24:
            value *= scale
            if abs(value) <= 2**53 and value == value.to_integral_value():
                return int(value)
    except DecimalException:
        pass
    raise ValueError("time must resolve to a finite whole number of microseconds")


def columns(header, replay):
    if replay:
        if header not in (REPLAY, REPLAY + list(TARGETS + RPM)):
            raise ValueError("expected a Kiln replay samples.csv header")
        aliases = {"V": "pack_v", "A": "current_a", "vy": "up_mps", "y_m": "height_m"}
        return header.index("tick"), 1000, {
            i: (aliases.get(k, k), 1.) for i, k in enumerate(header) if k in aliases or k in CHANNELS}
    clock = [i for i, key in enumerate(header) if key in CLOCKS]
    if len(clock) != 1:
        raise ValueError("use exactly one of time_s, time_ms, time_us")
    fields = {}
    for i, key in enumerate(header):
        if i == clock[0]:
            continue
        if key not in UNITS:
            raise ValueError(f"unknown channel or unit in column {i+1}")
        fields[i] = UNITS[key]
    names = {key for key, _scale in fields.values()}
    if len(names) != len(fields) or not set(RATES + ("pack_v",)) <= names:
        raise ValueError("require three body rates, pack voltage and no duplicate channels")
    if names.intersection(TARGETS) and not set(TARGETS) <= names:
        raise ValueError("supply all three setpoints or omit the group")
    return clock[0], CLOCKS[header[clock[0]]], fields


def read_trace(stream, start, stop, offset=0, replay=None):
    rows = csv.reader(stream, strict=True)
    header = next(rows, [])
    clock, scale, fields = columns(header, replay)
    trace = Trace({k for k, _ in fields.values()}, [], [])
    previous = None
    for line, row in enumerate(rows, 2):
        if len(row) != len(header):
            raise ValueError(f"wrong column count on row {line}")
        if replay and row[0] != replay:
            continue
        t = micros(row[clock], scale) + offset
        if previous is not None and t <= previous:
            raise ValueError(f"timestamps must increase strictly on row {line}")
        previous = t
        if not start <= t <= stop:
            continue
        if replay and row[REPLAY.index("drops")] != "0":
            raise ValueError(f"dropped simulation ticks on row {line}")
        sample = {}
        for i, (name, factor) in fields.items():
            if not row[i].strip():
                continue
            try:
                value = float(row[i]) * factor
            except ValueError:
                raise ValueError(f"invalid {name} on row {line}") from None
            if not math.isfinite(value) or (name in RPM and value < 0):
                raise ValueError(f"invalid {name} on row {line}")
            sample[name] = value
        trace.times.append(t)
        trace.values.append(sample)
    if len(trace.times) < 2:
        raise ValueError("fewer than two samples in the selected window")
    return trace


def nearest(times, t):
    """Only match inside the observed support. Reject ties in either direction."""
    if t < times[0] or t > times[-1]:
        return None
    j = bisect_left(times, t)
    if times[j] == t:
        return j
    left, right = t-times[j-1], times[j]-t
    return None if left == right else (j-1 if left < right else j)


def pairs(sim, measured, skew):
    for i, t in enumerate(sim.times):
        j = nearest(measured.times, t)
        if j is not None and abs(t-measured.times[j]) <= skew and nearest(sim.times, measured.times[j]) == i:
            yield i, j


def span(times, start, stop, gap):
    intervals = [b-a for a, b in zip([start] + times, times + [stop])]
    return {"samples": len(times), "max_gap_ms": max(intervals)/1000,
            "gaps_over_limit": sum(dt > gap for dt in intervals),
            "first_ms": times[0]/1000 if times else None, "last_ms": times[-1]/1000 if times else None}


def rms(values):
    return math.hypot(*values) / math.sqrt(len(values))


def score(name, sim, measured, matched, start, stop, gap):
    valid = [(i, j) for i, j in matched if name in sim.values[i] and name in measured.values[j]]
    result = {"pairs": len(valid), "missing_in_pairs": len(matched)-len(valid)}
    for key, trace, indices in (("sim", sim, [i for i, _ in valid]),
                                ("measured", measured, [j for _, j in valid])):
        summary = span([trace.times[i] for i in indices], start, stop, gap)
        summary["blank_samples"] = sum(name not in row for row in trace.values)
        if valid:
            # Compare the voltage trough or the first largest absolute excursion.
            peak = max(indices, key=lambda i: -trace.values[i][name] if name == "pack_v"
                       else abs(trace.values[i][name]))
            summary.update(peak=trace.values[peak][name], peak_ms=trace.times[peak]/1000)
            if name == "pack_v" and len(valid) >= 2:
                summary["drop_from_first_v"] = trace.values[indices[0]][name]-summary["peak"]
        result[key] = summary
    if len(valid) < 2:
        result["status"] = "insufficient"
        return result
    errors = [sim.values[i][name]-measured.values[j][name] for i, j in valid]
    complete = not any(result[k]["gaps_over_limit"] for k in ("sim", "measured"))
    result.update(status="sampled" if complete else "gapped",
                  bias=math.fsum(errors)/len(valid), mae=math.fsum(map(abs, errors))/len(valid),
                  rmse=rms(errors), max_abs=max(map(abs, errors)),
                  peak_delta_ms=(round(result["sim"]["peak_ms"]-result["measured"]["peak_ms"], 3)
                                 if complete else None))
    return result


def crossing(trace, event, start, stop, gap):
    """Return an observation bracket, never a fitted zero crossing."""
    key = "up_mps" if event == "catch" else event + "_dps"
    if key not in trace.columns:
        return {"status": "unavailable"}
    first = trace.values[0].get(key)
    if first is None or first == 0 or (event == "catch" and first > 0):
        return {"status": "invalid_start"}
    if trace.times[0]-start > gap:
        return {"status": "gap"}
    for i in range(1, len(trace.times)):
        prev, now = trace.times[i-1], trace.times[i]
        if now-prev > gap or key not in trace.values[i]:
            return {"status": "gap"}
        value = trace.values[i][key]
        if value == 0 or (value > 0) != (first > 0):
            out = {"status": "observed", "start_sign": 1 if first > 0 else -1,
                   "bracket_ms": [prev/1000, now/1000], "from_start_ms": (now-start)/1000}
            if event == "catch" and "height_m" in trace.values[0] and "height_m" in trace.values[i]:
                out["drop_m"] = trace.values[0]["height_m"]-trace.values[i]["height_m"]
            return out
    return {"status": "gap" if stop-trace.times[-1] > gap else "no_crossing"}


def difference(a, b):
    if a["status"] == b["status"] == "observed" and a["start_sign"] == b["start_sign"]:
        return round(a["from_start_ms"]-b["from_start_ms"], 3)
    return None


def compare(sim, measured, start, stop, gap, skew=0, event=None):
    if start >= stop or gap <= 0 or skew < 0 or skew > gap:
        raise ValueError("require an increasing holdout, positive max gap and 0 <= skew <= gap")
    matched = list(pairs(sim, measured, skew))
    if len(matched) < 2:
        raise ValueError("fewer than two reciprocal timestamp pairs")
    report = {"holdout_ms": [start/1000, stop/1000], "max_gap_ms": gap/1000,
              "max_skew_ms": skew/1000, "pairs": len(matched),
              "observed_skew_ms": max(abs(sim.times[i]-measured.times[j]) for i, j in matched)/1000,
              "channels": {}, "tracking_rmse_dps": {}}
    for key, trace in (("sim", sim), ("measured", measured)):
        report[key] = span(trace.times, start, stop, gap)
        report[key].update(paired_fraction=len(matched)/len(trace.times),
                           unavailable=sorted(set(CHANNELS)-trace.columns))
    for name in CHANNELS:
        if name in sim.columns and name in measured.columns:
            report["channels"][name] = score(name, sim, measured, matched, start, stop, gap)
    for axis, rate, target in zip(AXES, RATES, TARGETS):
        good = [(i, j) for i, j in matched if all(rate in row and target in row
                for row in (sim.values[i], measured.values[j]))]
        if len(good) >= 2:
            report["tracking_rmse_dps"][axis] = {
                "pairs": len(good),
                "sim": rms([sim.values[i][rate]-sim.values[i][target] for i, _ in good]),
                "measured": rms([measured.values[j][rate]-measured.values[j][target] for _, j in good])}
    if event:
        a = crossing(sim, event, start, stop, gap)
        b = crossing(measured, event, start, stop, gap)
        if event in AXES:
            for trace, observed in ((sim, a), (measured, b)):
                command = crossing(trace, "setpoint_"+event, start, stop, gap)
                observed.update(setpoint=command, command_to_rate_ms=difference(observed, command))
        report["event"] = {"name": event, "sim": a, "measured": b, "delta_ms": difference(a, b)}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sim", type=Path, help="normalized CSV or Kiln replay samples.csv")
    parser.add_argument("measured", type=Path, help="normalized numeric CSV")
    parser.add_argument("--sim-trace", choices=("coast", "power"), help="select a Kiln replay clock")
    parser.add_argument("--holdout-ms", nargs=2, required=True, metavar=("START", "END"),
                        help="inclusive window on the simulation clock")
    parser.add_argument("--offset-ms", default="0", help="add to measured time before matching")
    parser.add_argument("--max-gap-ms", required=True, help="flag intervals larger than this")
    parser.add_argument("--max-skew-ms", default="0", help="reciprocal nearest tolerance, default exact")
    parser.add_argument("--event", choices=AXES + ("catch",), help="window starts at reversal or catch command")
    args = parser.parse_args()
    try:
        start, stop = map(micros, args.holdout_ms)
        offset = micros(args.offset_ms)
        with args.sim.open(encoding="utf-8-sig", newline="") as source:
            sim = read_trace(source, start, stop, replay=args.sim_trace)
        with args.measured.open(encoding="utf-8-sig", newline="") as source:
            measured = read_trace(source, start, stop, offset=offset)
        report = compare(sim, measured, start, stop, micros(args.max_gap_ms), micros(args.max_skew_ms), args.event)
        report["offset_ms"] = offset/1000
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, csv.Error, UnicodeError):
        parser.error("cannot read the input as UTF-8 CSV")
    except (ValueError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
