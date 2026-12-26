"""Audit Kiln benchmark.json files offline. Each argument is a file or its folder.

Run IDs follow argument order. Only summaries are printed. Durations measure
intervals between process-frame callbacks after warmup. GPU and input latency
require separate measurements. Older files without a location use Northbank.
For 0.4.3 and later, --strict also checks the complete map itinerary, the
warmup boundary, the recorded tick count and the replay clamp counter.
"""

import argparse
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
}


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


def audit_row(row, resolution, expected_ticks=None):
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
    version = re.fullmatch(r"([0-9]{1,5}(?:\.[0-9]{1,5}){1,3})(?:-[a-z0-9-]+)?",
                           str(data.get("version", "")))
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
        if (isinstance(version, str) and re.fullmatch(r"\d{1,5}(?:\.\d{1,5}){1,3}", version)
                and tuple(map(int, version.split("."))) < (0, 6)):
            return "night" if night else "sun"
        raise ValueError("missing lighting preset")
    value = data["sky"]
    if value not in (("night",) if night else ("sun", "cloud", "blue")):
        raise ValueError("invalid lighting preset")
    return value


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
    try:
        info["sky"] = lighting(data, info["location"], info["version"])
    except ValueError as exc:
        info["warnings"].append(str(exc))
    current = info["version"] != "?" and tuple(map(int, info["version"].split("."))) >= (0, 4, 3)
    if current and "location" not in data:
        info["warnings"].append("location missing")
    expected = ROUTES[info["location"]]
    info["routes"] = {}
    for row in data["runs"]:
        name = row.get("route") if isinstance(row, dict) else None
        if not isinstance(name, str) or name not in expected:
            raise ValueError("expected a demo route ID for this location")
        if name in info["routes"]:
            raise ValueError("duplicate route")
        info["routes"][name] = audit_row(row, data.get("resolution"), expected[name] if current else None)
    if current and info["routes"].keys() != expected.keys():
        info["warnings"].append("incomplete route set")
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
