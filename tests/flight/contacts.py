"""Replay stock stick traces against the exported collision meshes without Godot.

Run from an x64 MSVC developer prompt. Use the expanded import project under
work/out, which contains the source tapes and .site files. Northbank remains
the default for the original 0.4.1 command. Select all for the eleven lines
or the original nine on a verified pre-Violet project.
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
# Ordered little-endian float32 XYZ coordinates of the solid triangles.
SOLIDS = {
    "Northbank": (425480, "e689e17d15ffe70feebe7ac30e00b6ce4dc6af5cc1975c0c18c95ec7f518d82c"),
    "Tideway": (45152, "a7640bb4a54c5f49968df7bc316ad064fd90549e3289ae50a321a27d69d7b708"),
    "Mesa": (166937, "ccc27429ef78707884b7005843159762e950d6b51c7e46d583ce3940d2cd79b5"),
    "Meridian": (131328, "32b78658d0be7f2f6e36e163e955b56366d57be9c67cf9b89da1f43542fdf5d8"),
    "Violet": (55048, "0648b9e77d5a247115b4094a51ff0516c88c741368b19eb4e2902c17306ff84b"),
}
# 0.4.3 had the same stick holds and three approach entries. The new file
# adds Prism pass and edits the opening comment. Only accept these two pins.
APPROACH_043 = "e07d6f07dd9bde87f5d1c4578ba4eaa9a9ab66a68e7466d9f9e6230259533f20"
SCRIPTS = {
    "lines/StickTape.gd": "69d041e1cfca5a96b857fdcb40e0ffd22c83723d4acf6a57bd885245cbcacbd1",
    "lines/TurbineRun.gd": "d543c0a9b14828dc6798fe99e1f47657bf5ac34bb0db0cee4d780f15d39708b4",
    "lines/CoolingDive.gd": "c8c95bd58577a3e21e82d211dc07acf716ac38a5abc255825f54b8f72100a0ff",
    "lines/DispatchRun.gd": "aa20f854f26895726a7a8c2d8420948685f17762f33d8bd5a83e71e42f36a3d2",
    "lines/Approach.gd": "fe419c306d96c47a469de910f18b02649bc472be145a82a471404396467debe7",
    "lines/DockRun.gd": "5a0b2b234ba745bf24eeea23cabedf288023276829dc04dfd68cd3c742edd11b",
    "lines/MesaRun.gd": "b4e5ddad0646bea9146998b756205213f70dc416e0f54ef640cd82c852a4dfd6",
    "lines/CrownDive.gd": "16b4173abe73f734e6a282b3aef453a4302c0b9d23f4cabc180002a4b62b0138",
    "lines/VioletDive.gd": "73386b689b3e17f2b035005fc8f51979508a86fac7911be91a040093166fee09",
    "catalog/Catalog.gd": "0e1209b609a6971a27bca85d8605c4e5d0deb402c1a257666e20adbb5bbb3f4f",
    "catalog/PartsData.gd": "64a8126e53fe25a40264f712d2dcd2c0b3f666d46f6f04d14ebc8bb9e42f2026",
}
# Stock replay.gd fixture(), in the same order as bf_loop.cpp's controlled coast.
STOCK = ("0.67 0.0 0.005422986578196287 0.0017537312814965844 "
         "0.002046846318989992 0.002941739046946168 0.0016493293223902583 "
         "0.012000000104308128 0.036000002175569534 0.008999999612569809 "
         "0.225 1850.0 5.1 4.3 3 6 1300.0 0.024 50.0 0.16 5.500152899999999e-06 8.0")
FIXTURE = "e50075127f97193c62d1383bf3d0e66023fb199520b7a93220ecf7e04f94a44e"
# Script, duration (ms), pad (x, y, z, yaw in degrees), reference final_m.
ROUTES = {
    "Northbank": {
        "apron": ("TurbineRun", 15200, (0, .072, 66, 0), (.233452, 4.414067, -82.95831)),
        "cooling": ("CoolingDive", 14750, (-44, .072, -99, 0), (-44.10868, 5.459273, -204.483)),
        "dispatch": ("DispatchRun", 23200, (158, .072, 178, 0), (169.0001, 2.448043, 137.9735)),
    },
    "Tideway": {
        "Tideway/tide_cranes": ("Approach", 15300, (-21, 4.072, 115, 0), (-21.08763, 10.64904, -148.0208)),
        "Tideway/tide_ship": ("DockRun", 27000, (24, 10.072, 82, 0), (23.93579, 15.82814, -55.32661)),
    },
    "Mesa": {
        "Mesa/wash": ("Approach", 17300, (0, .072, 148, 0), (-.114889, 7.083108, -161.0246)),
        "Mesa/chimney": ("MesaRun", 21100, (151, .072, -136, -90), (23.02124, 18.26625, -142.6572)),
    },
    "Meridian": {
        "Meridian/ribbon": ("Approach", 11900, (0, .072, 92, 0), (-.054564, 6.005005, -93.054)),
        "Meridian/crown": ("CrownDive", 21200, (-13.65, 112.072, -32, 90), (-2.650974, 11.06066, 85.54371)),
    },
    "Violet": {
        "Violet/prism": ("Approach", 15300, (0, .072, 120, 0), (-.08763422, 6.64904264, -143.02083874)),
        "Violet/spire": ("VioletDive", 22200, (74.35, 112.072, -64, 90), (87.66095114, 12.77464846, 88.68570754)),
    },
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def geometry(source, target, key):
    """Preserve the ordering in World.gd, hashing just the collision faces."""
    signature = hashlib.sha256()
    count, expected = SOLIDS[key]
    size = source.stat().st_size
    with source.open("rb") as src, target.open("xb") as out:
        def integer():
            return struct.unpack("<I", src.read(4))[0]

        check(src.read(4) == b"KFP3", f"expected KFP3 {key}.site")
        length = integer()
        check(2 <= length <= 8*1024*1024, "bad metadata size")
        meta = json.loads(src.read(length))
        check(meta["seed"] == 198604, "unexpected site seed")
        for name, (_, _, pad, _) in ROUTES[key].items():
            found = [tuple(p[2:6]) for p in meta["pads"] if p[0] == name]
            check(found == [pad], f"unexpected launch pad for {name}")
        batches = integer()
        check(0 < batches <= 65536, "bad batch count")
        for _ in range(batches):
            length = integer()
            check(1 <= length <= 128, "bad material key size")
            src.seek(length, 1)
            n, total, solid = struct.unpack("<III", src.read(12))
            check(3 <= n <= 10_000_000 and 3 <= total <= 30_000_000
                  and solid <= total and total % 3 == solid % 3 == 0
                  and src.tell()+n*48+total*4 <= size, "bad mesh batch")
            points = src.read(n*12)
            src.seek(n*36, 1)  # normals, UV, colors
            indices = struct.unpack(f"<{total}I", src.read(4*total))
            check(max(indices) < n, "invalid vertex index")
            if solid:
                data = b"".join(points[12*i:12*i+12] for i in indices[:solid])
                out.write(data)
                signature.update(data)
        check(src.tell() == size, f"unexpected trailing data in {key}.site")
        check(out.tell() == count*36 and signature.hexdigest() == expected, f"{key} solid geometry changed")
    print(f"{key} {count} solid triangles / {expected}")


def script(project, relative):
    text = (project/relative).read_text(encoding="utf-8")
    checkout = (ROOT/"game"/relative).read_text(encoding="utf-8")
    if relative == "lines/Approach.gd" and digest(text.encode()) == APPROACH_043:
        check(not (project/"Violet.site").exists() and not (project/"lines/VioletDive.gd").exists(),
              "Violet project contains the old approach table")
        check(digest(checkout.encode()) in (APPROACH_043, SCRIPTS[relative]), "unverified approach checkout")
        return text
    check(digest(text.encode()) == SCRIPTS[relative], f"staged input changed in {relative}")
    check(checkout == text, f"checkout differs in {relative}")
    return text


def events(project, key, name, line, duration):
    text = script(project, f"lines/{line}.gd")
    if line == "Approach":
        entry = re.search(rf'^\s*"{key}"\s*:\s*\[\s*"([^"]+)",\s*"[^"]+",\s*(\d+),', text, re.M)
        check(entry and entry[1] == name and int(entry[2]) == duration, f"wrong approach for {key}")
    else:
        check(re.search(rf'^const PAD\s*:?=\s*"{name}"$', text, re.M)
              and re.search(rf'^const DURATION_MS\s*:?=\s*{duration}$', text, re.M),
              f"wrong route identity for {name}")

    table = re.search(r"^const EVENTS\s*:?=\s*\[(.*?)^\]", text, re.M | re.S)
    check(table, f"missing stick table in {line}")
    rows = []
    for raw in table[1].splitlines():
        token = raw.strip()
        if not token or token.startswith("#"):
            continue
        match = re.fullmatch(r"\[(\d+),\s*Vector4(?:\.ZERO|\(([^()]*)\))\],?", token)
        check(match, f"unrecognized event in {line}")
        values = list(map(float, match[2].split(","))) if match[2] else [0.]*4
        check(len(values) == 4 and all(-1 <= x <= 1 for x in values) and values[3] >= 0,
              f"invalid sticks in {line}")
        rows.append((int(match[1]), *values))
    check(len(rows) >= 2 and rows[0] == (0, 0, 0, 0, 0) and rows[1][0] == 400
          and all(a[0] < b[0] for a, b in zip(rows, rows[1:])), f"event timing for {name}")
    # Art walk finishes before the last event in the shared Approach table.
    if line == "Approach":
        return [row for row in rows if row[0] < duration]
    check(rows[-1][0] < duration, f"unused event for {name}")
    return rows


def traces(project, target, key, measured):
    with target.open("x", encoding="ascii") as out:
        print(SOLIDS[key][0], len(ROUTES[key]), file=out)
        for name, (line, duration, pad, endpoint) in ROUTES[key].items():
            rows = events(project, key, name, line, duration)
            print(name, duration, *pad, *measured.get(name, endpoint), len(rows), file=out)
            for row in rows:
                print(*row, file=out)


def benchmark(path, key):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    # The 0.4.1 benchmark recorded only Northbank and had no location field.
    check(data.get("location", "Northbank") == key and data["seed"] == 198604 and data["failures"] == [],
          f"{key} benchmark location, seed or failure list")
    runs = {r["route"]: r for r in data["runs"]}
    check(len(data["runs"]) == len(runs) and runs.keys() == ROUTES[key].keys(), f"{key} wrong route set")
    measured = {}
    for name, (_, duration, _, endpoint) in ROUTES[key].items():
        row = runs[name]
        final = row["final_m"]
        check(isinstance(final, str) and final.startswith("(") and final.endswith(")"), f"{name} missing XYZ")
        actual = tuple(map(float, final[1:-1].split(",")))
        check(row["ticks"] == duration and math.dist(actual, endpoint) <= .0001,
              f"benchmark endpoint or ticks differ for {name}")
        check(row["sim_drops"] == row["contacts"] == row["clamped_us"] == row.get("over100", 0) == 0,
              f"benchmark interruption for {name}")
        measured[name] = actual
    print(f"{key} recorded route ticks and benchmark positions agree")
    return measured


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
    check(shutil.which("cl"), "use an x64 MSVC developer prompt")
    locations = list(ROUTES) if args.location == "all" else [args.location]
    if args.location == "all" and digest(script(project, "lines/Approach.gd").encode()) == APPROACH_043:
        locations.remove("Violet")
        print("Verified 0.4.3 approach table, checking the original nine lines")
    check(all((project/f"{key}.site").is_file() for key in locations),
          "use the expanded import project under work/out with the selected .site files")
    measured = {}
    if args.benchmark:
        check(len(locations) == 1 or args.benchmark.is_dir(), "all locations require a benchmark directory")
        for key in locations:
            path = args.benchmark/f"{key}.json" if args.benchmark.is_dir() else args.benchmark
            measured.update(benchmark(path, key))
    else:
        print("Comparing against embedded reference endpoints only")
    for relative in ("lines/StickTape.gd", "catalog/Catalog.gd", "catalog/PartsData.gd"):
        script(project, relative)
    fixture = args.fixture.read_bytes() if args.fixture else STOCK.encode("ascii")
    check(digest(fixture) == FIXTURE, "wrong stock fixture")
    scratch.mkdir(parents=True)
    (scratch/"spec.txt").write_bytes(fixture)
    dll = scratch/"bf_flight.dll"
    shutil.copyfile(project/"bin/bf_flight.dll", dll)
    actual = digest(dll.read_bytes())
    check(actual == args.controller_sha256.lower(), "controller digest mismatch")
    print(("Reference" if actual == FIRMWARE else "Alternate trusted") + f" controller / {actual}")
    for key in locations:
        target = scratch/key
        target.mkdir()
        traces(project, target/"routes.txt", key, measured)
        geometry(project/f"{key}.site", target/"solids.bin", key)
    instrument(scratch)
    print("Native Flight.hpp /", digest((scratch/"flight/Flight.hpp").read_bytes()))
    env = dict(os.environ, TEMP=str(scratch), TMP=str(scratch))
    for key in ("APPDATA", "LOCALAPPDATA"):
        (scratch/key).mkdir()
        env[key] = str(scratch/key)
    subprocess.run(["cl", "/nologo", "/std:c++17", "/O2", "/MT", "/EHsc", "/W4", "/WX",
                    "/fp:precise", "/utf-8", "/I.", "contacts.cpp"], cwd=scratch, env=env, check=True)
    sys.stdout.flush()
    subprocess.run([scratch/"contacts.exe", *locations], cwd=scratch, env=env, check=True, timeout=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="expanded Godot import input in work/out")
    parser.add_argument("--scratch", type=Path, required=True, help="fresh absolute external test directory")
    parser.add_argument("--location", choices=[*ROUTES, "all"], default="Northbank",
                        help="location key or all eleven lines (nine for 0.4.3, default Northbank)")
    parser.add_argument("--benchmark", type=Path,
                        help="optional benchmark.json, or a directory of <Location>.json files for all")
    parser.add_argument("--fixture", type=Path, help="verify a stock replay fixture.txt instead of the embedded copy")
    parser.add_argument("--controller-sha256", default=FIRMWARE,
                        help="expected digest from an independently trusted rebuild (default 0.4.1c)")
    try:
        run(parser.parse_args())
    except (OSError, ValueError, IndexError, KeyError, TypeError, struct.error, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
