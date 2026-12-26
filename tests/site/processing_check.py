"""Test the Northbank process network against Kiln's native swept sphere.

Run from the repository with Python 3.10+, a C++17 GCC and a local scratch path.
python -B tests/site/processing_check.py --scratch C:/local/work/qa --compiler C:/tools/g++.exe
"""
import argparse
from array import array
import hashlib
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/site"))
from generate import Northbank
import processing
from works import Works


def terminals():
    """Probe across each pipe 34 cm past the existing steelwork."""
    rows = []
    for x, direction, base in ((-85, -1, 42), (-19, 1, 42), (-85, -1, 53.2), (-19, 1, 53.2),
                               (-68, -1, -55.58), (22, 1, -55.58), (27, -1, -42.8), (89, 1, -42.8)):
        level = {42: 5.82, 53.2: 4.35, -55.58: 8.18, -42.8: 7.38}[base]
        for k, radius in enumerate((.46, .23, .32, .41)):
            z = base - 1.51 + .99 * k
            q, h = x + direction * .34, level + radius
            rows.append([f"outlet {x}/{base}/{k}", q, h + 1, z, q, h - 1, z, .045, False])
    return rows


def lines():
    """Continuous paths through the split duct and decommissioned end plate."""
    data = [["full casing clearance", -58.7, 3.36, -49., -58.7, 3.36, -24., 1.984, True]]
    for direction in (-1, 1):
        start = (-58.7, 3.36, -31.)
        for i in range(33):
            t = math.pi * i / 64
            p = (-58.7 + direction * 3.1 * (1 - math.cos(t)), 3.36, -34.2 - 3.1 * math.sin(t))
            data.append(["turn through side slot", *start, *p, .39, True])
            start = p
        data.append(["extend beyond shell", *start, -58.7 + direction * 7.5, 3.36, -37.3, .39, True])
    start = (-65.4, 3.72, -37.)
    for i in range(1, 65):
        a = math.tau * i / 64
        p = (-65.4 + math.sin(a), 2.72 + math.cos(a), -37. + 10.6 * i / 64)
        data.append(["spiral through flange", *start, *p, .33, True])
        start = p
    return data


def probe(site, checks, folder, program):
    data = array("f")
    for batch in site.chunks.values():
        for i in batch.solid:
            data.extend(batch.p[3*i:3*i+3])
    assert data.itemsize == 4 and sys.byteorder == "little"
    with (folder / "geometry.bin").open("wb") as f:
        f.write(struct.pack("<I", len(data) // 9))
        data.tofile(f)
        for row in checks:
            f.write(struct.pack("<7f", *row[1:8]))
    hits = subprocess.check_output([str(program), "geometry.bin"], cwd=folder, text=True).splitlines()
    assert len(hits) == len(checks)
    for value, row in zip(hits, checks):
        fraction = float(value)
        if (fraction < 0) != row[-1]:
            pos = tuple(round(a + (b - a) * fraction, 3) for a, b in zip(row[1:4], row[4:7]))
            raise AssertionError((row, "contact at" if fraction >= 0 else "no contact", pos))
    return len(data) // 9


def district(seed, folder, program):
    site = Works()
    processing.build(site, seed)
    assert len(site.tests) >= 18 and len(site.views) >= 4
    assert len(set(row[0] for row in site.tests)) == len(site.tests)
    assert not site.pads
    triangles = 0
    for (_, _, material), batch in site.chunks.items():
        assert material in {"paint", "wall", "green", "clad", "plate", "crack", "iron"}
        triangles += (len(batch.solid) + len(batch.decor)) // 3
        assert all(math.isfinite(v) for buf in (batch.p, batch.n, batch.uv, batch.colors) for v in buf)
        assert all(abs(x*x + y*y + z*z - 1.) < .0001
                   for x, y, z in zip(batch.n[::3], batch.n[1::3], batch.n[2::3]))
        for i, (a, b) in enumerate(((-94, 96), (-.01, 37), (-69, 59))):
            assert min(batch.p[i::3]) >= a and max(batch.p[i::3]) <= b
    assert 0 < triangles < 50000
    checks = site.tests + terminals() + lines()
    solids = probe(site, checks, folder, program)
    path = folder / "processing.site"
    site.save(path, seed)
    print(f"Process network | {solids} solid | {len(checks)} checks")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    root = args.scratch.resolve()
    if not args.scratch.is_absolute() or root.is_relative_to(ROOT):
        parser.error("Choose an absolute scratch location outside the project.")
    root.mkdir(exist_ok=True, parents=True)
    folder = Path(tempfile.mkdtemp(prefix="process-", dir=root))
    compiler = args.compiler.resolve()
    program = folder / "probe.exe"
    environment = dict(os.environ, TEMP=str(folder), TMP=str(folder), TMPDIR=str(folder))
    environment["PATH"] = str(compiler.parent) + os.pathsep + environment.get("PATH", "")
    source = Path(__file__).with_name("processing_probe.cpp").resolve()
    subprocess.run([str(compiler), "-std=c++17", "-static", "-O2", "-I", str(ROOT / "src"),
                    str(source), "-o", str(program)], check=True, cwd=folder, env=environment)
    seeds = (198604, 0, 1, 42, 777, 198605, 987654)
    digests = [district(seed, folder, program) for seed in seeds]
    assert len(set(digests)) == len(seeds)
    assert district(seeds[0], folder, program) == digests[0]
    world = Northbank()
    world.create(seeds[0])
    assert sum(row[0] == "pump filter bore" for row in world.tests) == 1
    checks = world.tests + terminals() + lines()
    tests = checks.copy()
    for name, x, y, z, a, b, c, radius, clear in checks:
        if clear:
            tests.append([name + " reverse", a, b, c, x, y, z, radius, True])
    for key, _, x, y, z, angle in world.pads:
        tests.append([key + " launch", x, y, z, x, y + 1.45, z, .064, True])
    solids = probe(world, tests, folder, program)
    print(f"PROCESS PASS | {len(seeds)} seeds | {len(tests)} combined sweeps | "
          f"{solids} solid | {len(world.pads)} launch pads")


if __name__ == "__main__":
    main()
