"""Verify the four scenery products, orientation and measured light response.

Usage: python -B tests/site/LightCheck.py <scratch/work> [--repeat]
The optional second build uses its own newly allocated directory and never
updates the reference or calls an editor. Keep the printed hashes with QA.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parents[2]
PRODUCTS = ("Northbank.site", "Northbank-ground.site", "Northbank-canopy.png", "Northbank-light.site")


def check(test, why):
    if not test:
        raise ValueError(why)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify(work):
    with (work / PRODUCTS[0]).open("rb") as file:
        header, length = struct.unpack("<4sI", file.read(8))
        check(header == b"KFP3" and 0 < length < 1 << 24, "Scene header")
        meta = json.loads(file.read(length))
    check(len(meta["pads"]) >= 11 and len(meta["tests"]) >= 205, "Scene coverage")
    ground = work / PRODUCTS[1]
    with ground.open("rb") as file:
        header, size = struct.unpack("<4sI", file.read(8))
        check(header == b"KG01" and size == 2048 and ground.stat().st_size == 8+4*size*size, "Road map")
    with (work / PRODUCTS[2]).open("rb") as file:
        check(file.read(8) == b"\x89PNG\r\n\x1a\n", "Canopy header")
    with (work / PRODUCTS[3]).open("rb") as file:
        name, side, levels, apron = struct.unpack("<4sIII", file.read(16))
        check((name, side, levels, apron) == (b"KL02", 512, 40, 2048), "Light field header")
        volume = file.read(side*side*levels)
        floor, contact = (file.read(apron*apron) for _ in range(2))
        check(len(contact) == apron*apron and not file.read(1), "Light field length")

    def sample(x, z, layer=0):
        index = int(z+256)*side + int(x+256) + layer*side*side
        fine = int((z+256)*4)*apron + int((x+256)*4)
        return volume[index], floor[fine], contact[fine]

    # These points are in distinct architectural features. Inverting X or Z,
    # swapping planes or sampling through a ceiling must fail the fixture.
    for x, z in [(0, 0), (0, 10), (158, 137)]:
        volume_below, floor_below, nearby = sample(x, z)
        check(volume_below < 95 and floor_below < 90, f"Covered space at {x}, {z}")
        check(nearby > 175, f"Empty lane at {x}, {z}")
        check(sample(x, z, 39)[0] > 200, f"Sky above roof at {x}, {z}")
    check(min(sample(0, 140)) > 225, "Open test field")
    check(sample(8, 27)[2] < 80, "Lift contact at south end of turbine hall")
    check(sample(8, 27)[2]+100 < sample(0, 27)[2], "Distinct lift and aisle darkening")
    check(min(contact) < 8 and max(contact) > 245 and contact.count(255) > len(contact)//2, "Fine layer coverage")
    check(sum(volume[:side*side]) < sum(volume[-side*side:]), "Sky ordering")
    return meta["seed"], {name:digest(work/name) for name in PRODUCTS}


def run(work, repeat):
    check(work.is_absolute() and work.name == "work" and not work.is_relative_to(ROOT), "Absolute scratch work expected")
    seed, reference = verify(work)
    print(f"Northbank {seed} glass, roofs, lift and test field PASS")
    for name, h in reference.items():
        print(name, h)
    if not repeat:
        return
    target = Path(mkdtemp(prefix="light-repeat-", dir=work))
    env = dict(os.environ, TEMP=str(target), TMP=str(target), PYTHONDONTWRITEBYTECODE="1")
    for command in ([sys.executable, "-B", ROOT/"tools/site/generate.py", target/PRODUCTS[0], "--seed", str(seed)],
                    [work/"sky.exe", target/PRODUCTS[0], target/PRODUCTS[3]]):
        subprocess.run(command, check=True, env=env, cwd=target, timeout=240)
    check(verify(target) == (seed, reference), "Repeated generation changed output")
    print("Identical SHA-256 for all four scenery files PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    run(args.work.resolve(), args.repeat)
