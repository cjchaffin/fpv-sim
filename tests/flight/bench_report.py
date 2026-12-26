"""Audit Kiln benchmark.json files offline. Each argument is a file or its folder.

Run IDs follow argument order. Only summaries are printed. Durations measure
intervals between process-frame callbacks after warmup. GPU and input latency
require separate measurements. Older files without a location use Northbank.
For 0.4.3 and later, --strict also checks the complete map itinerary, the
warmup boundary, the recorded tick count and the replay clamp counter.
From 0.8, check frame end ticks and Estuary endpoints. From 0.8.1,
verify the order and segment boundaries of every Estuary flight.
From 0.8.2, check the measured route windows against the benchmark clock.
Use one release per strict audit.
"""

import argparse
from bisect import bisect_right
from itertools import accumulate
import json
import math
from pathlib import Path
import re
import sys


# The decimal labels requested for publication and the historical Godot integer
# boundaries differ. Check the saved fields at their actual cutoffs.
PUBLISHED = {"gt8_33": 8330, "gt16_67": 16670, "gt33_33": 33330}
SAVED = {"over16_67": 16667, "over33_33": 33333, "over50": 50000, "over100": 100000}
SETTINGS = ("version", "quality", "resolution", "limit", "gpu", "cpu", "audio", "seed", "triangles", "sky")
# The stock tapes run at 1 kHz. Only these pad IDs may appear in a report.
# Keep partial runs readable for diagnosis, even when a strict audit fails.
ROUTES = {
    "Northbank": {"apron": 15200, "cooling": 14750, "dispatch": 23200},
    "Tideway": {"Tideway/tide_cranes": 15300, "Tideway/tide_ship": 27000},
    "Mesa": {"Mesa/wash": 17300, "Mesa/chimney": 21100},
    "Meridian": {"Meridian/ribbon": 11900, "Meridian/crown": 21200},
    "Violet": {"Violet/prism": 15300, "Violet/spire": 22200},
    "Estuary": {"Estuary/foundry": 90000, "Estuary/loft": 27600, "Estuary/beacon": 109200,
                "Estuary/drydock": 171500, "Estuary/airfield": 169800, "Estuary/gardens": 169400},
}
INTRODUCED = {"Tideway": (0, 4, 2), "Mesa": (0, 4, 2), "Meridian": (0, 4, 2),
              "Violet": (0, 4, 4), "Estuary": (0, 8)}
ENDPOINTS = {"Estuary/foundry": (-200., 6.497477, 160.),
             "Estuary/loft": (-159.971548, 6.537909, -199.978436),
             "Estuary/beacon": (200.0002, 6.499593, -159.9998),
             "Estuary/drydock": (200., 6.500175, 900.0002),
             "Estuary/airfield": (200.0001526, 6.4993014, -1900.0001221),
             "Estuary/gardens": (-200.0004578, 6.5002089, 1899.9997559)}
PASSAGES = {"Estuary/airfield", "Estuary/gardens"}
ROUTE_INTRODUCED = {"Estuary/drydock": (0, 8, 1), "Estuary/airfield": (0, 8, 2),
                    "Estuary/gardens": (0, 8, 2)}
SEGMENTS = {
    "Estuary/foundry": [("copper_span", 23300), ("fan_bridge", 43800), ("beacon_lock", 64300),
                        ("tide_lift", 84800), ("return", 90000)],
    "Estuary/loft": [("outbound", 9600), ("reversal", 15600), ("inbound", 22100), ("return", 27600)],
    "Estuary/beacon": [("north_turn", 20435), ("southbound", 49413), ("south_turn", 55604),
                       ("northbound", 85752), ("return", 109200)],
    "Estuary/drydock": [("northbound", 74543), ("pier_turn", 83218), ("southbound", 155046),
                        ("return", 171500)],
    "Estuary/airfield": [("departure", 18406), ("first_half", 79639), ("second_half", 133572),
                         ("arrival", 169800)],
    "Estuary/gardens": [("departure", 21013), ("first_half", 80296), ("second_half", 134721),
                        ("arrival", 169400)],
}


def release(version):
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,5}){1,3}", version):
        return ()
    number = tuple(map(int, version.split(".")))
    # The Estuary footprint changed at patch level. Require a canonical
    # three-component release rather than guessing from a shortened label.
    if number[:2] == (0, 8) and (len(number) != 3 or version != f"0.8.{number[2]}"):
        return ()
    return number


def itinerary(version):
    number = release(version)
    return [site for site in ROUTES if number >= INTRODUCED.get(site, ())]


def routes_for(site, version):
    number = release(version)
    routes = {name: ticks for name, ticks in ROUTES[site].items()
              if number >= ROUTE_INTRODUCED.get(name, ())}
    if site == "Estuary" and not routes.keys() <= (ENDPOINTS.keys() & SEGMENTS.keys()):
        raise ValueError("missing Estuary endpoint or segment definition")
    return routes


def boundaries(row):
    return [(part["id"], part["end_tick"]) for part in row.get("segments", [])]


def layout_matches(name, row, version):
    # The original 0.8.0 audit allowed recordings without segment markers.
    return version < (0, 8, 1) or name not in SEGMENTS or boundaries(row) == SEGMENTS[name]


def endpoint_matches(name, value):
    if not isinstance(value, str) or not re.fullmatch(r"\([-+0-9.eE, ]{5,96}\)", value):
        return False
    if name in PASSAGES:
        # FlightReview prints seven fractional digits for the long passages.
        # Compare in units of 10^-7 m so the inclusive 0.1 mm limit is exact.
        if not re.fullmatch(r"\(-?[0-9]{1,4}\.[0-9]{7}(?:, -?[0-9]{1,4}\.[0-9]{7}){2}\)", value):
            return False
        actual = [int(s.replace(".", "")) for s in value[1:-1].split(", ")]
        expected = [round(v * 10_000_000) for v in ENDPOINTS[name]]
        return sum((a-b)**2 for a, b in zip(actual, expected)) <= 1000**2
    # The original four recordings used limited-precision Vector3 strings.
    try:
        return math.dist(tuple(map(float, value[1:-1].split(","))), ENDPOINTS[name]) <= .001
    except ValueError:
        return False


def slowest_second(intervals):
    """Fewest frame ends in (start, start + 1s], over fully observed windows.

    Between two consecutive frame ends the count can only increase. Thus it
    suffices to check 0 and each frame boundary. Break ties at the earliest.
    """
    ends = list(accumulate(intervals, initial=0))
    best = None
    j = 0
    for i, t in enumerate(ends):
        deadline = t + 1_000_000
        if deadline > ends[-1]:
            break
        while j + 1 < len(ends) and ends[j+1] <= deadline:
            j += 1
        if best is None or j-i < best["frames"]:
            best = {"frames": j-i, "start_ms": t / 1000}
    return best


def summarize(intervals):
    if not isinstance(intervals, list) or not intervals or any(
            type(x) is not int or x <= 0 or x >= 2**63 for x in intervals):
        raise ValueError("expected positive integer frame_us intervals")
    ordered = sorted(intervals)
    n = len(ordered)
    elapsed = sum(ordered)
    result = {"frames": n, "sample_ms": elapsed / 1000, "fps": n*1_000_000 / elapsed,
              "max_ms": ordered[-1] / 1000, "slowest_second": slowest_second(intervals)}
    for p in (50, 95, 99):
        result[f"p{p}_ms"] = ordered[(n*p-1)//100] / 1000
    for name, usec in (PUBLISHED | SAVED).items():
        result[name] = sum(dt > usec for dt in ordered)
    return result


def counter(row, key):
    value = row.get(key)
    if key in row and (type(value) is not int or value < 0):
        raise ValueError(f"invalid {key} counter")
    return value


def segment_id(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", value)


def tick_metrics(row, metrics):
    """Assign each interval to the segment containing its recorded end tick."""
    ticks, frames = row["frame_end_ticks"], row["frame_us"]
    start, finish = metrics["start_tick"], metrics["ticks"]
    if start is None or finish is None or not isinstance(ticks, list) or len(ticks) != len(frames):
        raise ValueError("expected one end tick per frame and a route clock")
    previous = start
    for tick in ticks:
        # Uncapped rendering can complete multiple frames within a 1 ms step.
        if type(tick) is not int or not previous <= tick <= previous + 100 or previous >= finish:
            raise ValueError("invalid frame end tick")
        previous = tick
    if previous != finish:
        raise ValueError("end tick differs from route completion")
    metrics["max_tick"] = ticks[frames.index(max(frames))]
    if "segments" not in row:
        return
    parts = row["segments"]
    if not isinstance(parts, list) or not parts:
        raise ValueError("expected ordered route segments")
    seen, summaries = set(), []
    lower, index, elapsed = start, 0, 0
    for part in parts:
        label = part.get("id") if isinstance(part, dict) else None
        if not segment_id(label) or label in seen:
            raise ValueError("invalid or repeated segment ID")
        seen.add(label)
        end = part.get("end_tick")
        if type(end) is not int or not lower < end <= finish:
            raise ValueError("invalid segment end tick")
        stop = bisect_right(ticks, end, lo=index)
        if stop == index:
            raise ValueError("segment has no measured intervals")
        values = frames[index:stop]
        summary = summarize(values)
        spike = values.index(max(values))
        summary.update(id=label, end_tick=end, max_tick=ticks[index+spike],
                       max_at_ms=(elapsed+sum(values[:spike+1]))/1000)
        elapsed += sum(values)
        summary["end_offset_us"] = elapsed
        summaries.append(summary)
        lower, index = end, stop
    if lower != finish:
        raise ValueError("incomplete segment coverage")
    metrics["segments"] = summaries


def audit_row(row, resolution, expected_ticks=None, require_clock=False):
    metrics = summarize(row.get("frame_us"))
    failures, warnings, missing = [], [], []
    for key in ("frames", "fps", "p50_ms", "p95_ms", "p99_ms", "max_ms", *SAVED):
        if key not in row:
            missing.append(key)
            continue
        reported = row[key]
        # FlightReview.gd snaps FPS to the nearest tenth. Other durations are
        # exact multiples of 0.001 ms, subject only to JSON float formatting.
        tolerance = .0500001 if key == "fps" else 1e-7
        if (type(reported) not in (float, int) or not math.isfinite(reported)
                or abs(reported - metrics[key]) > tolerance):
            failures.append(key)
    for key in ("sim_drops", "skips", "contacts"):
        metrics[key] = counter(row, key)
        if metrics[key] is None:
            missing.append(key)
        elif metrics[key]:
            warnings.append(key)
    for key in ("start_tick", "ticks", "clamped_us"):
        metrics[key] = counter(row, key)
        if expected_ticks is not None and metrics[key] is None:
            missing.append(key)
    if expected_ticks is not None:
        if metrics["ticks"] is not None and metrics["ticks"] != expected_ticks:
            warnings.append(f"expected {expected_ticks} ticks")
        # FlightReview starts sampling on the first frame at or past 650 ms.
        # FlightDemo advances at most 100 ms per frame, even after a stall.
        if metrics["start_tick"] is not None and not 650 <= metrics["start_tick"] < 750:
            warnings.append("start_tick outside warmup boundary")
    if metrics["clamped_us"]:
        warnings.append(f'clamped_us={metrics["clamped_us"]}')
    if metrics["start_tick"] is not None and metrics["ticks"] is not None:
        if metrics["start_tick"] >= metrics["ticks"]:
            failures.append("start_tick")
    if metrics["over100"]:
        warnings.append("interval over 100 ms")
    if "frame_end_ticks" in row:
        tick_metrics(row, metrics)
    elif "segments" in row:
        raise ValueError("segments require frame_end_ticks")
    elif require_clock:
        missing.append("frame_end_ticks")
    if row.get("route") in ENDPOINTS:
        if not endpoint_matches(row["route"], row.get("final_m")):
            failures.append("final_m")
        else:
            metrics["final_m"] = row["final_m"]
    if "work_us" in row:
        work = row["work_us"]
        if not isinstance(work, dict):
            raise ValueError("invalid work_us")
        if "frames" in work and counter(work, "frames") != metrics["frames"]:
            warnings.append("work frame count differs")
    if resolution and (row.get("drawable", resolution) != resolution or row.get("window", resolution) != resolution):
        failures.append("resolution")
    if row.get("scale", 1) != 1:
        warnings.append("3D scale differs from one")
    return dict(metrics, mismatch=failures, warnings=warnings, missing=missing)


def location(data):
    # Reports predating the location field ran only at Northbank.
    name = data.get("location", "Northbank")
    if not isinstance(name, str) or name not in ROUTES:
        raise ValueError("unknown benchmark location")
    return name


def heading(data):
    # Never include filenames, arbitrary run labels, raw failure text or device IDs.
    raw_version = data.get("version")
    version = re.fullmatch(r"([0-9]{1,5}(?:\.[0-9]{1,5}){1,3})(?:-[a-z0-9-]+)?",
                           raw_version if isinstance(raw_version, str) else "")
    if version:
        number = release(version[1])
        if not number or (number[:2] == (0, 8) and raw_version != version[1]):
            version = None
    size = re.fullmatch(r"\((\d{1,5}), *(\d{1,5})\)", str(data.get("resolution", "")))
    quality = data.get("quality")
    limit = counter(data, "limit")
    return {"location": location(data),
            "version": version[1] if version else "?",
            "resolution": "x".join(size.groups()) if size else "?",
            "quality": quality if quality in ("low", "high", "ultra") else "?",
            "cap": limit}


def lighting(data, site, version):
    """Only builds older than 0.6 had no lighting choice to report."""
    night = site == "Violet"
    if "sky" not in data:
        if () < release(version) < (0, 6):
            return "night" if night else "sun"
        raise ValueError("missing lighting preset")
    value = data["sky"]
    if value not in (("night",) if night else ("sun", "cloud", "blue")):
        raise ValueError("invalid lighting preset")
    return value


def check_clock(data, info):
    """Use the recorded process clock, independently of the simulation ticks."""
    previous = data.get("bench_us")
    if type(previous) is not int or not 0 < previous < 2**63:
        info["warnings"].append("invalid or missing bench_us")
        previous = 0
    for row in data["runs"]:
        start = row.get("sample_begin_us")
        duration = sum(row["frame_us"])
        if type(start) is not int or start <= 0 or start < previous or start + duration >= 2**63:
            info["routes"][row["route"]]["warnings"].append("invalid or overlapping sample_begin_us")
        else:
            previous = start + duration


def audit(data, reference):
    if not isinstance(data, dict) or not isinstance(data.get("runs"), list) or not data["runs"]:
        raise ValueError("expected a nonempty runs array")
    failed = data.get("failures")
    if failed is not None and not isinstance(failed, list):
        raise ValueError("expected failures array")
    info = heading(data)
    info["failed_checks"] = None if failed is None else len(failed)
    info["settings_differ"] = [k for k in SETTINGS if data.get(k) != reference.get(k)]
    if info["location"] != location(reference):
        info["settings_differ"].append("location")
    info["warnings"] = []
    if failed is None:
        info["warnings"].append("check status missing")
    if data.get("audio") in ("Dummy", "", None):
        info["warnings"].append("audio driver dummy or unknown")
    if info["version"] == "?":
        info["warnings"].append("unknown benchmark version")
    if "version" in info["settings_differ"]:
        info["warnings"].append("mixed benchmark versions")
    try:
        info["sky"] = lighting(data, info["location"], info["version"])
    except ValueError as exc:
        info["warnings"].append(str(exc))
    version = release(info["version"])
    current = version >= (0, 4, 3)
    if info["location"] == "Estuary" and version < INTRODUCED["Estuary"]:
        info["warnings"].append("Estuary requires version 0.8 or later")
    if current and "location" not in data:
        info["warnings"].append("location missing")
    expected = routes_for(info["location"], info["version"])
    info["routes"] = {}
    for row in data["runs"]:
        name = row.get("route") if isinstance(row, dict) else None
        if not isinstance(name, str) or name not in expected:
            raise ValueError("expected a demo route ID for this location and release")
        if name in info["routes"]:
            raise ValueError("duplicate route")
        info["routes"][name] = audit_row(row, data.get("resolution"), expected[name] if current else None,
                                         require_clock=version >= (0, 8))
        if not layout_matches(name, info["routes"][name], version):
            info["routes"][name]["warnings"].append("unexpected or missing segment layout")
            info["routes"][name].pop("segments", None)  # Never publish unrecognized labels.
    if version >= (0, 8, 2):
        check_clock(data, info)
        if info["cap"] not in (0, 165):
            info["warnings"].append("expected uncapped or 165 fps")
    if current and info["routes"].keys() != expected.keys():
        info["warnings"].append("incomplete route set")
    elif version >= (0, 8, 1) and info["location"] == "Estuary" and list(info["routes"]) != list(expected):
        info["warnings"].append("unexpected Estuary route order")
    if set(info["routes"]) != {r["route"] for r in reference["runs"]}:
        info["settings_differ"].append("routes")
    return info


def display(reports):
    def shown(value):
        return "?" if value is None else str(value)

    print("| Run | Route | Frames | FPS | p50 | p95 | p99 | Max | >8.33 | >16.67 | >33.33 | Lowest 1 s | Drops | Skips | Start tick | Clamp us |")
    print("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    notes = []
    for number, info in enumerate(reports, 1):
        cap = "uncapped" if info["cap"] == 0 else "cap " + shown(info["cap"])
        detail = [info["location"], info["version"], info["resolution"], info["quality"], cap]
        if info["failed_checks"]:
            detail.append(f'{info["failed_checks"]} failed checks')
        detail.extend(info["warnings"])
        if info["settings_differ"]:
            detail.append("differs from run 1 in " + ", ".join(info["settings_differ"]))
        notes.append(f'- Run {number} / ' + " / ".join(detail))
        for route, row in info["routes"].items():
            second = row["slowest_second"]
            worst = f'{second["frames"]} @ {second["start_ms"]/1000:.6f}s' if second else "n/a"
            fields = [number, route, row["frames"], f'{row["fps"]:.1f}',
                      *(f'{row[k]:.3f}' for k in ("p50_ms", "p95_ms", "p99_ms", "max_ms")),
                      *(row[k] for k in PUBLISHED), worst, row["sim_drops"], row["skips"],
                      row["start_tick"], row["clamped_us"]]
            print("| " + " | ".join(map(shown, fields)) + " |")
            if "max_tick" in row:
                notes.append(f'  - {route} longest interval ends at tick {row["max_tick"]}')
            for part in row.get("segments", []):
                notes.append(f'    - {part["id"]} through {part["end_tick"]} / {part["frames"]} intervals / '
                             f'p99 {part["p99_ms"]:.3f} ms / max {part["max_ms"]:.3f} ms '
                             f'at tick {part["max_tick"]} / {part["gt8_33"]} over 8.33 ms')
            for issue in ("mismatch", "missing", "warnings"):
                if row[issue]:
                    notes.append(f'  - {route} {issue} / ' + ", ".join(row[issue]))
    print("\nWarm process-frame intervals in ms. Lowest 1 s counts frame ends from the indicated sample-relative start.")
    print("Physics drops and demo wall time clamped in microseconds cover the full route.")
    print("Audio skips cover the sampled window. ? means unknown.\n")
    print("\n".join(notes))


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+", help="benchmark.json file or its containing directory")
    parser.add_argument("--json", action="store_true", help="print a machine-readable summary instead of Markdown")
    parser.add_argument("--strict", action="store_true", help="also fail for missing core fields or warnings, including skips")
    args = parser.parse_args(argv)
    reports = []
    reference = None
    for number, path in enumerate(args.inputs, 1):
        try:
            if path.is_dir():
                path = path / "benchmark.json"
            data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
            if reference is None:
                reference = data
            reports.append(audit(data, reference))
        except (OSError, UnicodeError, json.JSONDecodeError, RecursionError, OverflowError):
            parser.error(f"cannot read benchmark {number} as UTF-8 JSON")
        except ValueError as error:
            parser.error(f"benchmark {number} / {error}")
    if args.json:
        print(json.dumps(reports, indent=2, allow_nan=False))
    else:
        display(reports)
    for info in reports:
        if info["failed_checks"] or (args.strict and info["warnings"]):
            return 1
        for row in info["routes"].values():
            if row["mismatch"] or (args.strict and (row["warnings"] or row["missing"])):
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
