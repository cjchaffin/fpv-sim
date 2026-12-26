"""Controlled K5 flight comparisons. Run in an x64 MSVC prompt, with optional virtual Betaflight."""

import argparse
import csv
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
from compare_trace import CHANNELS
from contacts import FIXTURE, STOCK

ROOT = Path(__file__).resolve().parents[2]
# Pin the controller builds tested here independently of contact replay.
RELEASE_SHA256 = "852049740fafd835b13843c73c119a1d51efedcb4f6fec20991b6573393199cf"
FIRMWARE_SHA256 = (
    "20db87cb98a01b542a92a85f00adb362fd6c4d6d41898956addaadf33e283cb5",
    "6d6a2959312e55c36ee9ba12334acc606d3ca0b4002c55730e844772fcf6bda1",
    RELEASE_SHA256,
)
# All-up g, starting %, whole pack mOhm, multiplier for body X drag area.
SETUPS = {
    "stock": (670, 100, 24, 1),
    "mass": (750, 100, 24, 1),
    "half": (670, 50, 24, 1),
    "resist": (670, 100, 50, 1),
    "mass-half": (750, 50, 24, 1),
    "mass-resist": (750, 100, 50, 1),
    "half-resist": (670, 50, 50, 1),
    "combined": (750, 50, 50, 1),
    "lowdrag": (670, 100, 24, .75),
    "highdrag": (670, 100, 24, 1.25),
}
# Brief armed-idle step checks. No requirement that a corner case can hover.
EDGES = {f"edge-{g}-{q}-{r}": (g, q, r, 1)
         for g, q, r in itertools.product((250, 1800), (10, 100), (3, 100))}
EDGES["regress"] = (670, 95, 85, 1)
MOTORS = ("motor_rr", "motor_fr", "motor_rl", "motor_fl")


def check(condition, why):
    if not condition:
        raise ValueError(why)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(args, path, plan):
    check(args.scratch.is_absolute() and not path.exists() and not path.is_relative_to(ROOT),
          "choose a new absolute scratch directory outside this checkout")
    check(shutil.which("cl"), "use an x64 MSVC developer prompt")
    sources = [ROOT/"src/flight/Flight.hpp", Path(__file__).with_suffix(".cpp"), Path(__file__)]
    selected = None
    if args.firmware:
        selected = digest(args.firmware) if args.firmware.is_file() else None
        check(selected in FIRMWARE_SHA256, "expected an approved virtual bf_flight.dll")
        sources.append(ROOT/"firmware/bf_flight.h")
    path.mkdir(parents=True)
    for name in ("first", "repeat", "normalized", "APPDATA", "LOCALAPPDATA"):
        (path/name).mkdir()
    for source in sources:
        shutil.copyfile(source, path/source.name)
    (path/"spec.txt").write_bytes(STOCK.encode("ascii"))
    check(digest(path/"spec.txt") == FIXTURE, "review K5 fixture")
    (path/"plan.txt").write_text("".join(
        f"{label} {mode} {g} {q} {r} {side}\n" for label, mode, (g, q, r, side) in plan), encoding="ascii")
    env = dict(os.environ, TMP=str(path), TEMP=str(path),
               APPDATA=str(path/"APPDATA"), LOCALAPPDATA=str(path/"LOCALAPPDATA"))

    def execute(command):
        subprocess.run(command, check=True, cwd=path, env=env, timeout=120)

    command = ["cl", "/nologo", "/std:c++17", "/W4", "/WX", "/O2", "/MT", "/utf-8", "/EHsc",
               "/fp:precise", "/permissive-", "match.cpp"]
    if args.firmware:
        # Only the six named calls needed for an in-memory test. No ordinal imports.
        (path/"demo.def").write_text("LIBRARY bf_flight.dll\nEXPORTS\nbf_abi\nbf_open\nbf_close\n"
                                     "bf_reset\nbf_port\nbf_step\n", encoding="ascii")
        execute(["lib", "/nologo", "/def:demo.def", "/machine:x64", "/out:demo.lib"])
        command.extend(["/DMATCH_BF", "demo.lib"])
        shutil.copyfile(args.firmware, path/"bf_flight.dll")
        check(digest(path/"bf_flight.dll") == selected, "copied virtual controller changed")
    execute(command)
    hashes = {p.name: digest(p) for p in sorted(path.iterdir())
              if p.suffix in (".hpp", ".h", ".cpp", ".py", ".txt", ".dll", ".exe")}
    if args.firmware:
        check(hashes.get("bf_flight.dll") == selected, "virtual controller changed before run")
    execute([path/"match.exe"])
    return hashes


def read_rows(path):
    with path.open(encoding="ascii", newline="") as f:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f, strict=True)]


def reset_differences(first, repeat, rows, firmware, exact=False):
    if first.read_bytes() == repeat.read_bytes():
        return 0
    check(not exact, f"{first.name} release reset changed the raw trace")
    # Legacy builds require exact physical outputs, input and motor commands. Count
    # subnormal float32 target telemetry separately from the actual gyro.
    count = 0
    for a, b in zip(rows, read_rows(repeat), strict=True):
        check(a.keys() == b.keys(), f"{first.name} missing reset channels")
        for key, value in a.items():
            if value != b[key]:
                check(firmware and key.startswith("setpoint_") and
                      abs(value) < 2**-126 and abs(b[key]) < 2**-126,
                      f"{first.name} warm reset drift on {key} at {a['time_ms']} ms")
                count += 1
    return count


def verify(path, label, mode, setup, exact=False):
    name = f"{label}-{mode}.csv"
    first, repeat = path/"first"/name, path/"repeat"/name
    rows = read_rows(first)
    action = mode.split("-")[-1]
    count = {"rig": 500, "punch": 500, "catch": 1550, "roll": 650, "torque": 1, "idle": 230}
    check(len(rows) == count[action], f"{name} duration")
    subnormals = reset_differences(first, repeat, rows, mode.startswith("bf-"), exact)
    used = 0.
    soc = setup[1]/100
    for t, row in enumerate(rows, 1):
        check(row["time_ms"] == t and all(map(math.isfinite, row.values())), f"{name} invalid tick {t}")
        check(all(0 <= row[k] <= 1 for k in MOTORS) and row["thrust_n"] >= 0 and
              all(row[k] >= 0 for k in CHANNELS if k.startswith("rpm_")), f"{name} drive {t}")
        check(0 < row["pack_v"] <= row["ocv_before"] and row["current_a"] >= 0, f"{name} pack {t}")
        used += row["current_a"]/3600
        r = setup[2]/1000 * (.82 + .30*(1-soc)**2)
        error = row["pack_v"] + r*row["current_a"] - row["ocv_before"] + row["polar_before"]
        check(abs(error) < 1e-6 and abs(row["balance_v"]-error) < 1e-10,
              f"{name} bus residual {error:.9g} V at {t} ms")
        soc = setup[1]/100 - used/1300
        check(abs(used-row["mah"]) < 1e-8 and abs(soc-row["soc"]) < 1e-10, f"{name} charge {t}")
        if action in ("torque", "rig"):
            motors = (.15, .15, .9, .9) if action == "torque" else (1. if t <= 200 else .055,)*4
            check(tuple(row[k] for k in MOTORS) == motors, f"{name} motor schedule {t}")
        else:
            roll = 0
            if action == "roll":
                roll = .6 if t <= 150 else -.6 if t <= 300 else 0
                throttle = .33
            elif action == "catch":
                throttle = 0 if t <= 800 else .70
            else:
                throttle = float(t > 180 if action == "idle" else t <= 200)
            check((row["roll"], row["throttle"]) == (roll, throttle), f"{name} stick schedule {t}")
    if action in ("punch", "catch", "roll"):
        with (path/"normalized"/name).open("x", encoding="ascii", newline="") as f:
            writer = csv.DictWriter(f, ("time_ms", *CHANNELS), extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
    return summarize(name, action, rows, setup, subnormals)


def summarize(name, action, rows, setup, subnormals):
    result = dict(ms=len(rows), max_balance_v=max(abs(x["balance_v"]) for x in rows),
                  subnormal_setpoint_differences=subnormals)
    if action == "idle":
        result["at_186_v"] = rows[185]["pack_v"]
    elif action == "torque":
        result.update({k: rows[0][k] for k in ("force_x", "roll_dps", "pitch_dps", "yaw_dps")})
    elif action in ("rig", "punch"):
        step = rows[:200]
        result.update(thrust_n=max(x["thrust_n"] for x in step),
                      min_v=min(x["pack_v"] for x in step), initial_v=step[0]["ocv_before"],
                      rebound_v=rows[-1]["pack_v"]-step[-1]["pack_v"], mah=rows[-1]["mah"])
        result["drop_v"] = result["initial_v"]-result["min_v"]
        check(result["drop_v"] > 0 and result["rebound_v"] > 0, f"{name} sag and rebound")
        if action == "rig":
            # With no entry velocity and a level start the first vertical
            # impulse reflects total thrust divided by the requested mass.
            force = (step[0]["up_mps"]*1000 + 9.80665) * setup[0]/1000
            check(math.isclose(force, step[0]["thrust_n"], rel_tol=1e-6), f"{name} mass")
        else:
            result["climb_mps"] = step[-1]["up_mps"]
            # match.cpp checks zero vertical speed and clock immediately before release.
            result["mean_net_up_mps2"] = result["climb_mps"] / (step[-1]["time_ms"] / 1000)
            check(result["climb_mps"] > 0 and step[-1]["height_m"] > 20, f"{name} punch")
    elif action == "catch":
        cut = rows[799]
        stop = next((t for t, x in enumerate(rows[800:], 1) if x["up_mps"] >= 0), 0)
        check(0 < cut["vx"] < 18 and 0 < cut["x"] < 18*.8 and cut["up_mps"] < 0, f"{name} cut")
        check(0 < stop < 750 and rows[-1]["up_mps"] > 0, f"{name} arrest")
        result.update(coast_m=cut["x"], side_mps=cut["vx"], entry_mps=cut["up_mps"],
                      cut_loss_m=20-cut["height_m"], loss_m=20-min(x["height_m"] for x in rows),
                      arrest_ms=stop)
        check(0 < result["cut_loss_m"] < result["loss_m"] < 20, f"{name} recovery height")
    else:
        for key, metric in (("setpoint_roll_dps", "command_ms"), ("roll_dps", "rate_ms")):
            check(rows[149][key] > 100 and rows[299][key] < -100, f"{name} reversal sense")
            result[metric] = next(t for t, x in enumerate(rows[150:], 1) if x[key] <= 0)
        check(result["command_ms"] < result["rate_ms"] and
              max(abs(x["roll_dps"]) for x in rows[-100:]) < 10, f"{name} rate arrest")
    return result


def compare(results, controllers):
    # Compare every edge of the 2 x 2 x 2 grid, changing only one input at a time.
    variants = {values: label for label, values in SETUPS.items() if values[3] == 1}
    for values, name in variants.items():
        for axis, new in enumerate((750, 50, 50)):
            if values[axis] == new:
                continue
            changed = variants[values[:axis] + (new,) + values[axis+1:]]
            a, b = results[name], results[changed]
            pair = f"{name} vs {changed}"
            if axis == 0:
                check(a["rig"]["thrust_n"] == b["rig"]["thrust_n"], f"{pair} static thrust")
                for key in ("roll_dps", "pitch_dps", "yaw_dps"):
                    check(a["torque"][key] != 0 and math.isclose(
                        b["torque"][key]/a["torque"][key], 670/750, rel_tol=1e-4),
                          f"{pair} inertia scaling {key}")
            else:
                check(b["rig"]["thrust_n"] < a["rig"]["thrust_n"] and
                      b["rig"]["min_v"] < a["rig"]["min_v"], f"{pair} electrical loading")
                if axis == 2:
                    check(b["rig"]["initial_v"] == a["rig"]["initial_v"] and
                          b["rig"]["drop_v"] > a["rig"]["drop_v"], f"{pair} pack sag")
            for controller in controllers:
                punch, coast = controller+"-punch", controller+"-catch"
                check(b[punch]["climb_mps"] < a[punch]["climb_mps"] and
                      b[coast]["arrest_ms"] > a[coast]["arrest_ms"] and
                      b[coast]["loss_m"] > a[coast]["loss_m"], f"{pair} {controller} flight response")
    low, stock, high = (results[name] for name in ("lowdrag", "stock", "highdrag"))
    # Same rotor speed and inflow on tick one. Subtract to isolate body drag from rotor drag.
    delta = high["torque"]["force_x"] - low["torque"]["force_x"]
    check(math.isclose(delta, -.5 * 1.225 * 18**2 * .5 * .012, rel_tol=1e-6), "side force delta")
    check(low["rig"] == stock["rig"] == high["rig"], "side drag changed static rig")
    for controller in controllers:
        for k in ("coast_m", "side_mps"):
            x, y, z = (trial[controller+"-catch"][k] for trial in (low, stock, high))
            check(x > y > z, f"{controller} side drag {k}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path, required=True, help="new absolute external directory")
    parser.add_argument("--firmware", type=Path, help="also use an approved local virtual bf_flight.dll")
    args = parser.parse_args()
    controllers = ["acro"] + (["bf"] if args.firmware else [])
    modes = ["rig", "torque"] + [c+"-"+a for c in controllers for a in ("punch", "catch", "roll")]
    plan = [(label, mode, spec) for label, spec in SETUPS.items() for mode in modes]
    plan.extend((k, "idle", v) for k, v in EDGES.items())
    path = args.scratch.resolve()
    hashes = prepare(args, path, plan)
    exact = hashes.get("bf_flight.dll") == RELEASE_SHA256
    results = {}
    for label, mode, setup in plan:
        results.setdefault(label, {})[mode] = verify(path, label, mode, setup, exact=exact)
    compare(results, controllers)
    stats = [r for t in results.values() for r in t.values()]
    ticks = sum(r["ms"] for r in stats)
    subnormals = sum(r["subnormal_setpoint_differences"] for r in stats)
    worst = max(r["max_balance_v"] for r in stats)
    report = dict(sha256=hashes, controllers=controllers, setup_units=["g", "percent", "mOhm", "side_scale"],
                  cases=SETUPS | EDGES, results=results, paired_ticks=ticks, max_balance_v=worst,
                  subnormal_setpoint_differences=subnormals)
    (path/"results.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="ascii")
    for controller in controllers:
        print(controller, "case          climb m/s   min V   side m   catch ms   loss m   roll ms")
        for name in SETUPS:
            punch, coast, roll = (results[name][controller+"-"+a] for a in ("punch", "catch", "roll"))
            print(f"{name:16} {punch['climb_mps']:8.3f} {punch['min_v']:8.3f} {coast['coast_m']:8.3f}"
                  f" {coast['arrest_ms']:8} {coast['loss_m']:10.3f} {roll['rate_ms']:8}")
    print(f"MATCH PASS {len(plan)} trials x 2, {ticks} paired ticks, max bus error {worst:.3g} V,"
          f" {subnormals} subnormal firmware setpoint differences")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError, csv.Error) as error:
        sys.exit(f"MATCH FAIL {error}")
