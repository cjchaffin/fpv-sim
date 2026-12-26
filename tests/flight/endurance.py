"""Measure calm simulator endurance from a verified envelope.py fixture export."""
import argparse
import csv
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

import envelope

ROOT = Path(__file__).resolve().parents[2]
BUILDS = {
    "K5": "standard yard225 m1850 tri43 p1300 fifty",
    "K5_1800": "standard yard225 m1850 tri43 p1800 fifty",
    "Dash": "light dash212 m1850 tri5038 p1800 mini52",
    "Dash_bi": "light dash212 m1850 bi40 p1800 mini52",
    "Dash_quad": "light dash212 m2020 quad5038 p1800 compact",
    "Light": "light light215 m1850 p5140 p1800 compact",
    "Light_fit": "light light215 xing2 p5140 p1800 compact",
}
SPEEDS = (8, 12, 14, 15, 16, 18, 20, 23, 26, 29)


def jobs(fixtures, sweep):
    """Use only compatible builds from a matching catalog export."""
    for name in ("catalog/Catalog.gd", "catalog/PartsData.gd", "envelope.gd"):
        source = ROOT / ("tests/flight" if name == "envelope.gd" else "game") / name
        if source.read_bytes() != (fixtures.parent / "game" / name).read_bytes():
            raise SystemExit(f"Refresh the export for {name}")
    envelope.audit(fixtures)
    configs = {}
    for row in fixtures.read_text(encoding="utf-8").splitlines():
        fields = row.split()
        configs[" ".join(fields[:6])] = " ".join(fields[6:])
    result = {}
    for name, key in BUILDS.items():
        for speed in SPEEDS:
            for leg in (0, 3800, 7800):
                result[name, speed, leg] = (3000, configs[key])
    # Same K5, five seconds longer on station.
    result["K5_pause", 14, 7800] = (8000, configs[BUILDS["K5"]])
    if sweep:
        for key, values in configs.items():
            if key.startswith(("light dash212 ", "light light215 ")) and key.endswith(" p1800 compact"):
                result[key.replace(" ", "_"), 15, 0] = (3000, values)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--sweep", action="store_true", help="Also screen both light frames at 15 m/s")
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    if not args.scratch.is_absolute() or scratch.is_relative_to(ROOT):
        parser.error("Use absolute scratch outside the checkout.")
    compiler = shutil.which("cl.exe")
    if not compiler:
        parser.error("Use an x64 Visual Studio developer prompt.")
    trials = jobs(args.fixtures.resolve(), args.sweep)
    scratch.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="endurance-", dir=scratch))
    env = dict(os.environ, TEMP=str(run), TMP=str(run))
    print("Isolated run", run, flush=True)
    (run / "flight").mkdir()
    shutil.copyfile(ROOT / "src/flight/Flight.hpp", run / "flight/Flight.hpp")
    shutil.copyfile(ROOT / "tests/flight/Endurance.cpp", run / "Endurance.cpp")
    subprocess.run([compiler, "/nologo", "/O2", "/MT", "/std:c++17", "/EHsc", "/W4", "/WX",
                    "/utf-8", "/permissive-", "/fp:precise", "/I.", "Endurance.cpp"],
                   check=True, cwd=run, env=env, timeout=120)
    requests = "".join(f"{n} {s} {d} {ms} {c}\n" for (n, s, d), (ms, c) in trials.items())
    path = run / "endurance.csv"
    with path.open("wb") as out:
        subprocess.run([run / "Endurance.exe"], input=requests.encode("ascii"), check=True,
                       stdout=out, cwd=run, env=env, timeout=600)
    ticks, count = 0, len(trials)
    marks = []
    with path.open(encoding="ascii", newline="") as log:
        for row in csv.DictReader(log):
            speed, leg = float(row["mps"]), float(row["leg_m"])
            if row["event"] == "reserve":
                marks.append(round(float(row["left_pct"])))
            elif row["event"] == "cross":
                marks.append(round(float(row["along_m"])))
            elif row["event"] == "far":
                marks.append("far")
            else:
                event = row["event"]
                if leg:
                    valid = (event == "home" and marks == ["far"]) or (
                        event == "empty" and marks in ([], ["far"]))
                else:
                    distance = float(row["along_m"])
                    expected = [m for m in (3800, 7600, 7800, 15600) if m <= distance]
                    valid = event == "empty" and sorted(marks) == [15, 20, 25, *expected]
                if not valid:
                    raise SystemExit(f"Unexpected checkpoints {marks} before {row}")
                del trials[row["build"], speed, leg]
                ticks += int(row["ticks"])
                marks.clear()
    if trials or marks:
        raise SystemExit("Incomplete trials")
    print(f"ENDURANCE PASS {count} trials, {ticks} measured ticks in {path}")


if __name__ == "__main__":
    main()
