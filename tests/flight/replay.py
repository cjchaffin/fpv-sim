"""Run headless host replays in fresh processes. Requires a NEW scratch subdirectory."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess


SOURCE = Path(__file__).resolve().parent
REPO = SOURCE.parents[1]
CASES = ("stock", "ballast", "pack")
SCHEDULES = (30, 60, 120, 144, 0)
IRREGULAR_MS = (3, 7, 17, 5, 33, 13, 15, 41, 11, 54, 4, 9)
TRACES = {"coast": 5500, "power": 3000}


def check(test, issue):
    if not test:
        raise RuntimeError(issue)


def stage(args):
    home = args.scratch
    check(home.is_absolute() and not home.exists(), "Choose a new absolute scratch path")
    check(REPO not in home.resolve().parents, "Keep scratch outside the project")
    home.mkdir(parents=True)
    assets = [
        (args.bin / "kiln.dll", "bin/kiln.dll"),
        (args.bin / "bf_flight.dll", "bin/bf_flight.dll"),
        (REPO / "game/kiln.gdextension", "kiln.gdextension"),
        (REPO / "game/catalog/Catalog.gd", "catalog/Catalog.gd"),
        (REPO / "game/catalog/PartsData.gd", "catalog/PartsData.gd"),
        (SOURCE / "replay.gd", "tests/flight/replay.gd"),
        (SOURCE / "sticks.csv", "tests/flight/sticks.csv"),
    ]
    if args.native:
        assets.append((args.native, "bin/bf_loop.exe"))
    for src, name in assets:
        dest = home / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        print(name, hashlib.sha256(dest.read_bytes()).hexdigest(), flush=True)
    for fps in SCHEDULES:
        write_held_trace(home / "tests/flight", fps)
    (home / ".godot").mkdir()
    (home / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
    (home / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Replay"\n'
        'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="Replay"\n',
        encoding="ascii")


def execute(argv, home, data, stem):
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "TEMP", "TMP"):
        dest = data / key
        dest.mkdir(parents=True, exist_ok=True)
        env[key] = str(dest)
    env["KILN_REPLAY_ROOT"] = str(data / "APPDATA/Replay")
    proc = subprocess.run([str(v) for v in argv], cwd=home, env=env, timeout=120,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                          text=True, encoding="utf-8", errors="replace",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (data / (stem + ".txt")).write_text(proc.stdout, encoding="utf-8")
    check(proc.returncode == 0 and "ERROR:" not in proc.stdout,
          f"{data.name}: exit {proc.returncode}, {proc.stdout[-1800:]}")
    return proc.stdout


def verify_record(path):
    # Independent check against the input file, including every row's actual tick.
    with (SOURCE / "sticks.csv").open(encoding="ascii", newline="") as trace:
        with path.open(encoding="utf-8", newline="") as log:
            rows = csv.DictReader(log)
            times = {name: 0 for name in TRACES}
            rpm_peak = [0.] * 4
            largest_setpoint = 0.
            for event in csv.DictReader(trace):
                name = event["trace"]
                for _ in range(int(event["duration_ms"])):
                    r = next(rows)
                    times[name] += 1
                    check(r["trace"] == name and r["phase"] == event["segment"]
                          and int(r["tick"]) == times[name] and int(r["drops"]) == 0,
                          "Missing or out-of-order samples")
                    for j, pos in enumerate(("rr", "fr", "rl", "fl")):
                        rpm = float(r["rpm_" + pos])
                        check(math.isfinite(rpm) and rpm >= 0., "Invalid mechanical rotor speed")
                        rpm_peak[j] = max(rpm_peak[j], rpm)
                    for axis in ("roll", "pitch", "yaw"):
                        command = float(r[f"setpoint_{axis}_dps"])
                        check(math.isfinite(command), "Invalid firmware rate setpoint")
                        largest_setpoint = max(largest_setpoint, abs(command))
                    for axis, key in zip("rpyt", ("roll", "pitch", "yaw", "throttle")):
                        check(abs(float(r[axis]) - float(event[key])) < 1e-6,
                              "Different input reached the host")
            check(times == TRACES and next(rows, None) is None, "Recording length")
            check(min(rpm_peak) > 1000. and largest_setpoint > 1., "Missing RPM or rate signal")


def frame_ticks(fps, duration):
    """Expected 1 ms tick at each frame end, including the clipped last frame."""
    frame = tick = 0
    while tick < duration:
        if fps:
            tick = min(duration, (frame+1)*1000//fps)
        else:
            tick = min(duration, tick+IRREGULAR_MS[frame % len(IRREGULAR_MS)])
        frame += 1
        yield tick


def write_held_trace(folder, fps):
    """Independently time the input edges that a frame-start sampler can see."""
    with (folder / "sticks.csv").open(encoding="ascii", newline="") as src:
        reader = csv.DictReader(src)
        rows = list(reader)
        fields = reader.fieldnames
    for name, ms in TRACES.items():
        ticks = list(frame_ticks(fps, ms))
        ideal = accepted = 0
        for row in rows:
            if row["trace"] != name:
                continue
            ideal += int(row["duration_ms"])
            edge = next(t for t in ticks if t >= ideal)
            check(edge > accepted, "Schedule skipped an entire input")
            row["duration_ms"] = str(edge - accepted)
            accepted = edge
        check(ideal == accepted == ms, "Held trace length")
    with (folder / f"held-{fps}.csv").open("w", encoding="ascii", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def verify_frames(home, case, fps, reference=None):
    """Compare each simulated frame end with the matching 1 kHz host tick."""
    path = home / f"{case}-{fps}-exact" / "APPDATA/Replay/frames.ndjson"
    snapshots = {}
    with path.open(encoding="utf-8") as frames:
        for name, ms in TRACES.items():
            for tick in frame_ticks(fps, ms):
                label, row = json.loads(next(frames))
                key = name, tick
                check(label == name and row["tick"] == tick and row["drops"] == 0,
                      f"Frame time mismatch for {case}/{fps} {name} at {tick} ms")
                if reference is not None:
                    check(row == reference[key],
                          f"Frame state mismatch for {case}/{fps} {name} at {tick} ms")
                snapshots[key] = row
        check(next(frames, None) is None, "Extra recorded frame")
    return snapshots


def replay(args, case, fps, mode):
    run = args.scratch / f"{case}-{fps}-{mode}"
    output = execute([args.godot.resolve(), "--headless", "--path", args.scratch,
                      "--log-file", run / "engine.log", "--quit-after", "2", "--script",
                      "res://tests/flight/replay.gd", "--", case, fps, mode],
                     args.scratch, run, "run")
    markers = [row[7:] for row in output.splitlines() if row.startswith("REPLAY ")]
    check(len(markers) == 1, "Missing completion marker")
    result = json.loads(markers[0])
    check(result["failures"] == 0 and result["case"] == case and result["fps"] == fps
          and result["mode"] == mode and "Betaflight" in result["fc"], "Firmware setup")
    for name, ms in TRACES.items():
        end = result[name]["final"]
        check(result[name]["frames"] == sum(1 for _ in frame_ticks(fps, ms)), "Render schedule count")
        check(end["drops"] == 0 and end["tick"] == ms and end["armed"], "Final ticks or arm")
        if mode == "held":
            check(result[name]["frames"] == result[name]["held_checks"], "Incomplete held replay")
    if fps == 1000:
        verify_record(run / "APPDATA/Replay/samples.csv")
        check(result["warm_ticks"] == sum(TRACES.values()), "Short warm replay")
        check(result["coast"]["final"] == result["in_process"] and
              result["power"]["final"] == result["power_in_process"], "Warm firmware reset")
        check(result["stall"] == [100, 75], "Long frame accounting")
        check(0 < result["coast"]["catch_ms"] < 500, "Catch time")
        check(0 < result["power"]["reverse_ms"] < 200, "Reversal time")
        check(0 < result["power"]["phases"]["right"]["rates"][0]
              and result["power"]["phases"]["left"]["rates"][0] < 0, "Roll direction")
        check(abs(result["power"]["final"]["rates"][0]) < 10, "Roll settling")
        if args.native:
            fixture = run / "fixture.txt"
            fixture.write_text(" ".join(map(str, result["fixture"])), encoding="ascii")
            lines = execute([args.scratch / "bin/bf_loop.exe", run / "fixed-fc",
                             "--coast", fixture], args.scratch, run, "direct")
            rows = [line[6:] for line in lines.splitlines() if line.startswith("COAST ")]
            check(len(rows) == 1, "Missing controlled coast output")
            result["direct"] = json.loads(rows[0])
    return result


def compare(reference, actual):
    errors = {}
    for name in TRACES:
        data = actual[name]
        baseline = reference[name]
        a = data["final"]
        b = baseline["final"]
        errors[name] = round(math.dist(a["p"], b["p"]), 6)
        if actual["mode"] == "exact":
            check(data["inputs"] == baseline["inputs"], f"{name}: different exact input timestamps")
            check(data["phases"] == baseline["phases"] and a == b,
                  f"{name}: fixed inputs diverged at {actual['fps']} Hz, {errors[name]} m")
    return errors


def metrics(r):
    coast = r["coast"]
    entry = coast["phases"]["entry"]
    cut = coast["phases"]["cut"]
    p = r["power"]
    before = p["phases"]["entry"]
    punch = p["phases"]["punch"]
    data = {
        "grams": 1000*r["fixture"][0], "hover_pct": r["hover"]["crossing"]*100,
        "hover_check_mps": r["hover"]["drift_mps"], "entry_forward_mps": -entry["v"][2],
        "entry_up_mps": entry["v"][1], "coast_m": entry["p"][2]-cut["p"][2],
        "loss_m": entry["p"][1]-cut["p"][1], "arrest_ms": coast["catch_ms"],
        "total_loss_m": entry["p"][1]-coast["low_y"],
        "sag_v": before["volts"]-punch["volts"], "peak_amp": p["max_a"],
        "accel_mps2": (punch["v"][1]-before["v"][1])/.25,
        "reverse_ms": p["reverse_ms"],
        "warm_reset_m": math.dist(coast["final"]["p"], r["in_process"]["p"]),
    }
    return {key: round(val, 6) for key, val in data.items()}


def report(args):
    stage(args)
    all_results = []
    summaries = {}
    fixed = {}
    frame_checks = 0
    for case in CASES:
        base = replay(args, case, 1000, "exact")
        reference = verify_frames(args.scratch, case, 1000)
        all_results.append(base)
        summaries[case] = metrics(base)
        print(case, summaries[case], flush=True)
        if "direct" in base:
            fixed[case] = base["direct"]
            print("Equal speed", base["direct"], flush=True)
        for fps in SCHEDULES:
            for mode in ("exact", "held"):
                r = replay(args, case, fps, mode)
                all_results.append(r)
                if mode == "exact":
                    frame_checks += len(verify_frames(args.scratch, case, fps, reference))
                print(case, fps or "irregular", mode, "drift_m", compare(base, r), flush=True)
    stock, weight, pack = (summaries[name] for name in CASES)
    for candidate in (weight, pack):
        check(candidate["hover_pct"] > stock["hover_pct"], "Heavier hover")
        check(candidate["accel_mps2"] < stock["accel_mps2"], "Heavier acceleration")
        check(candidate["arrest_ms"] > stock["arrest_ms"], "Heavy recovery")
    check(pack["sag_v"] < stock["sag_v"], "Lower-resistance pack")
    check(abs(weight["reverse_ms"] - stock["reverse_ms"]) <= 5, "Ballast roll inertia")
    if args.native:
        check(len({r["entry_rpm"] for r in fixed.values()}) == 1, "Unequal initial RPM")
        check(fixed["ballast"]["coast_m"] > fixed["stock"]["coast_m"], "Equal-speed coast")
        for case in ("ballast", "pack"):
            check(fixed[case]["arrest_ms"] > fixed["stock"]["arrest_ms"]
                  and fixed[case]["total_loss_m"] > fixed["stock"]["total_loss_m"],
                  f"Equal-speed recovery for {case}")
    (args.scratch / "results.json").write_text(json.dumps(all_results, indent=2), encoding="utf-8")
    print("Max reset ms", max(r["reset_ms"] for r in all_results))
    print("Matched exact frame states", frame_checks)
    print("Matched held frame states", sum(r[name].get("held_checks", 0)
          for r in all_results for name in TRACES))
    print("Matched warm reset ticks", sum(r.get("warm_ticks", 0) for r in all_results))
    print("PASS", len(all_results), "processes", sum(
        r[name]["final"]["tick"] for name in TRACES for r in all_results), "scheduled flight ticks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True, help="Godot 4.8 console executable")
    parser.add_argument("--bin", type=Path, required=True, help="Matching kiln.dll and bf_flight.dll")
    parser.add_argument("--scratch", type=Path, required=True, help="New absolute local output directory")
    parser.add_argument("--native", type=Path, help="Matching bf_loop.exe for fixed entry speed")
    report(parser.parse_args())
