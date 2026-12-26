"""Replay three stick traces against the 0.4.1c collision baseline without Godot.

Run from an x64 MSVC developer prompt. Use the expanded import project under
work/out (e.g. kiln-041-c). The packaged payload under work/stage lacks the
source tapes and expanded Northbank.site required here.
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
FIRMWARE = "20db87cb98a01b542a92a85f00adb362fd6c4d6d41898956addaadf33e283cb5"
SOLIDS = "e689e17d15ffe70feebe7ac30e00b6ce4dc6af5cc1975c0c18c95ec7f518d82c"
SCRIPTS = {
    "lines/StickTape.gd": "69d041e1cfca5a96b857fdcb40e0ffd22c83723d4acf6a57bd885245cbcacbd1",
    "lines/TurbineRun.gd": "d543c0a9b14828dc6798fe99e1f47657bf5ac34bb0db0cee4d780f15d39708b4",
    "lines/CoolingDive.gd": "c8c95bd58577a3e21e82d211dc07acf716ac38a5abc255825f54b8f72100a0ff",
    "lines/DispatchRun.gd": "aa20f854f26895726a7a8c2d8420948685f17762f33d8bd5a83e71e42f36a3d2",
    "catalog/Catalog.gd": "0e1209b609a6971a27bca85d8605c4e5d0deb402c1a257666e20adbb5bbb3f4f",
    "catalog/PartsData.gd": "64a8126e53fe25a40264f712d2dcd2c0b3f666d46f6f04d14ebc8bb9e42f2026",
}
# Stock replay.gd fixture(), in the same order as bf_loop.cpp's controlled coast.
STOCK = ("0.67 0.0 0.005422986578196287 0.0017537312814965844 "
         "0.002046846318989992 0.002941739046946168 0.0016493293223902583 "
         "0.012000000104308128 0.036000002175569534 0.008999999612569809 "
         "0.225 1850.0 5.1 4.3 3 6 1300.0 0.024 50.0 0.16 5.500152899999999e-06 8.0")
FIXTURE = "e50075127f97193c62d1383bf3d0e66023fb199520b7a93220ecf7e04f94a44e"
# Filename, duration, pad (x,y,z,yaw), benchmark.json final_m.
ROUTES = {
    "apron": ("TurbineRun", 15200, (0, .072, 66, 0), (.233452, 4.414067, -82.95831)),
    "cooling": ("CoolingDive", 14750, (-44, .072, -99, 0), (-44.10868, 5.459273, -204.483)),
    "dispatch": ("DispatchRun", 23200, (158, .072, 178, 0), (169.0001, 2.448043, 137.9735)),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def geometry(source, target):
    """Match site/World.gd surface order, ignoring materials and non-solid faces."""
    signature = hashlib.sha256()
    with source.open("rb") as src, target.open("xb") as out:
        def integer():
            return struct.unpack("<I", src.read(4))[0]

        check(src.read(4) == b"KFP3", "expected KFP3 Northbank.site")
        meta = json.loads(src.read(integer()))
        check(meta["seed"] == 198604, "unexpected site seed")
        for name, (_, _, pad, _) in ROUTES.items():
            found = [tuple(p[2:6]) for p in meta["pads"] if p[0] == name]
            check(found == [pad], f"unexpected launch pad for {name}")
        for _ in range(integer()):
            src.seek(integer(), 1)  # material key
            n, total, solid = struct.unpack("<III", src.read(12))
            check(n <= 10_000_000 and solid <= total <= 30_000_000 and solid % 3 == 0, "bad mesh batch")
            points = src.read(n*12)
            src.seek(n*36, 1)  # normals, UV, colors
            indices = struct.unpack(f"<{solid}I", src.read(4*solid))
            src.seek((total-solid)*4, 1)
            if indices:
                check(max(indices) < n, "invalid solid vertex")
                data = b"".join(points[12*i:12*i+12] for i in indices)
                out.write(data)
                signature.update(data)
        check(out.tell() == 425480*36 and signature.hexdigest() == SOLIDS, "solid geometry changed")
    print(f"Northbank 425480 solid triangles / {SOLIDS}")


def traces(project, target):
    scripts = {}
    for relative, expected in SCRIPTS.items():
        text = (project/relative).read_text(encoding="utf-8")
        check(digest(text.encode()) == expected, f"staged input changed in {relative}")
        check((ROOT/"game"/relative).read_text(encoding="utf-8") == text, f"checkout differs in {relative}")
        scripts[relative] = text
    with target.open("x", encoding="ascii") as out:
        for name, (line, duration, pad, endpoint) in ROUTES.items():
            script = scripts[f"lines/{line}.gd"]
            check(f'const PAD := "{name}"' in script and f"const DURATION_MS := {duration}" in script,
                  f"wrong route identity for {name}")
            rows = []
            for raw in script.split("const EVENTS := [")[1].split("\n]")[0].splitlines():
                token = raw.strip()
                if not token or token.startswith("#"):
                    continue
                match = re.fullmatch(r"\[(\d+),\s*Vector4(?:\.ZERO|\(([^()]*)\))\],?", token)
                check(match, f"unrecognized event in {line}")
                values = list(map(float, match[2].split(","))) if match[2] else [0.]*4
                check(len(values) == 4 and all(-1 <= x <= 1 for x in values) and values[3] >= 0,
                      f"invalid sticks in {line}")
                rows.append((int(match[1]), *values))
            check(rows[0] == (0, 0, 0, 0, 0) and rows[1][0] == 400 and rows[-1][0] < duration
                  and all(a[0] < b[0] for a, b in zip(rows, rows[1:])), f"event timing for {name}")
            print(name, duration, *pad, *endpoint, len(rows), file=out)
            for row in rows:
                print(*row, file=out)


def benchmark(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    check(data["seed"] == 198604 and not data["failures"], "wrong seed or failed benchmark")
    runs = {r["route"]: r for r in data["runs"]}
    check(len(data["runs"]) == len(ROUTES) and runs.keys() == ROUTES.keys(), "wrong route set")
    for name, (_, duration, _, endpoint) in ROUTES.items():
        row = runs[name]
        actual = tuple(map(float, row["final_m"].strip("()").split(",")))
        check(row["ticks"] == duration and math.dist(actual, endpoint) <= .0001,
              f"benchmark endpoint differs for {name}")
        check(row["sim_drops"] == row["contacts"] == row["clamped_us"] == 0,
              f"benchmark interruption for {name}")
    print("Recorded route ticks and benchmark positions agree")


def instrument(scratch):
    """Observe two existing operations in an isolated copy. Retain the actual solver."""
    src = (ROOT/"src/world/Collision.hpp").read_text(encoding="utf-8")
    approach = "const double incoming=std::max(0.,-velocity().dot(n));"
    rim = "if(motor>=0)friction=craft.rotorContact(motor,n,friction);"
    check(src.count(approach) == src.count(rim) == 1, "review updated contact solver before instrumenting")
    src = src.replace(approach, approach + "\n            observer.hit(n, start+arm, incoming);")
    src = src.replace(rim, """if(motor>=0){
                    const double beforeRpm=s.rpm[motor];
                    friction=craft.rotorContact(motor,n,friction);
                    if(s.rpm[motor]!=beforeRpm) ++observer.rims;
                }""")
    (scratch/"Collision.hpp").write_text(src, encoding="utf-8")
    (scratch/"flight").mkdir()
    shutil.copyfile(ROOT/"src/flight/Flight.hpp", scratch/"flight/Flight.hpp")
    shutil.copyfile(ROOT/"firmware/bf_flight.h", scratch/"bf_flight.h")
    shutil.copyfile(Path(__file__).with_suffix(".cpp"), scratch/"contacts.cpp")


def run(args):
    project = args.project.resolve()
    scratch = args.scratch.resolve()
    check(args.scratch.is_absolute() and not scratch.exists() and not scratch.is_relative_to(ROOT)
          and not scratch.is_relative_to(project), "scratch must be a new absolute folder outside both projects")
    check((project/"Northbank.site").is_file(), "use the expanded import project under work/out")
    check(shutil.which("cl"), "use an x64 MSVC developer prompt")
    if args.benchmark:
        benchmark(args.benchmark)
    fixture = args.fixture.read_bytes() if args.fixture else STOCK.encode("ascii")
    check(digest(fixture) == FIXTURE, "wrong stock fixture")
    scratch.mkdir(parents=True)
    (scratch/"spec.txt").write_bytes(fixture)
    dll = scratch/"bf_flight.dll"
    shutil.copyfile(project/"bin/bf_flight.dll", dll)
    actual = digest(dll.read_bytes())
    check(actual == args.controller_sha256.lower(), "controller digest mismatch")
    print(("Reference" if actual == FIRMWARE else "Alternate trusted") + f" controller / {actual}")
    traces(project, scratch/"routes.txt")
    geometry(project/"Northbank.site", scratch/"solids.bin")
    instrument(scratch)
    env = dict(os.environ, TEMP=str(scratch), TMP=str(scratch))
    for key in ("APPDATA", "LOCALAPPDATA"):
        (scratch/key).mkdir()
        env[key] = str(scratch/key)
    subprocess.run(["cl", "/nologo", "/std:c++17", "/O2", "/MT", "/EHsc", "/W4", "/WX",
                    "/fp:precise", "/utf-8", "/I.", "contacts.cpp"], cwd=scratch, env=env, check=True)
    sys.stdout.flush()
    subprocess.run([scratch/"contacts.exe"], cwd=scratch, env=env, check=True, timeout=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="expanded Godot import input in work/out")
    parser.add_argument("--scratch", type=Path, required=True, help="fresh absolute external test directory")
    parser.add_argument("--benchmark", type=Path, help="also check a completed benchmark.json against reference endpoints")
    parser.add_argument("--fixture", type=Path, help="verify a stock replay fixture.txt instead of the embedded copy")
    parser.add_argument("--controller-sha256", default=FIRMWARE,
                        help="expected digest from an independently trusted rebuild (default 0.4.1c)")
    try:
        run(parser.parse_args())
    except (OSError, ValueError, IndexError, KeyError, TypeError, struct.error, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
