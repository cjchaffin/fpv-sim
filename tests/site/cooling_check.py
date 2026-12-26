"""Check Northbank's cooling district in a fresh, headless KilnCore project."""
import argparse
import hashlib
import os
from math import isfinite
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/site"))
import cooling
import generate
from works import Works


SEEDS = (198604, 0, 1, 2, 42, 777, 2026, 98765)
MATERIALS = set("wall clad brick paint plate floor green iron lamp glass asphalt red crack bark".split())


def district(project, seed):
    site = Works()
    cooling.build(site, seed)
    assert len(site.pads) == 1 and len(site.views) == 5
    assert len(site.tests) >= 13 and len(set(t[0] for t in site.tests)) == len(site.tests)
    triangles = solid = 0
    bounds = [[float("inf"), -float("inf")] for _ in range(3)]
    for (_, _, mat), batch in site.chunks.items():
        assert mat in MATERIALS, mat
        solid += len(batch.solid) // 3
        triangles += (len(batch.solid) + len(batch.decor)) // 3
        assert all(isfinite(v) for buf in (batch.p, batch.n, batch.uv, batch.colors) for v in buf)
        assert all(abs(sum(v*v for v in n)-1) < .0001
                   for n in zip(batch.n[::3], batch.n[1::3], batch.n[2::3]))
        assert all(len(buf) % 3 == 0 and all(0 <= v < len(batch.p)//3 for v in buf)
                   for buf in (batch.solid, batch.decor))
        for i, extent in enumerate(bounds):
            verts = batch.p[i::3]
            extent[0] = min(extent[0], min(verts))
            extent[1] = max(extent[1], max(verts))
    assert bounds[0][0] >= -98 and bounds[0][1] <= 93, bounds
    assert bounds[2][0] >= -208 and bounds[2][1] <= -95, bounds
    assert 94.5 < bounds[1][1] < 100, bounds
    assert 0 < solid <= triangles < 70000, (solid, triangles)
    if seed == SEEDS[0]:
        print(f"Cooling only | {triangles} triangles, {solid} solid, {len(site.chunks)} batches", bounds)
    site.face([(-98, 0, -95), (93, 0, -95), (93, 0, -208), (-98, 0, -208)], "asphalt")
    path = project / f"north-{seed}.site"
    site.save(path, seed)
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--bin", type=Path, required=True)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--flight-only", action="store_true", help="Use the full site without seed checks")
    parser.add_argument("--hall-first", action="store_true", help="Fly the turbine line before the dive")
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    if scratch.is_relative_to(ROOT):
        parser.error("Choose an external scratch path")
    scratch.mkdir(parents=True, exist_ok=True)
    project = Path(mkdtemp(prefix="cooling-", dir=scratch))
    print("Staging", project)
    env = dict(os.environ)
    for item in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "TMP", "TEMP"):
        (project / item).mkdir()
        env[item] = str(project / item)
    (project / ".godot").mkdir()
    (project / "bin").mkdir()
    (project / "catalog").mkdir()
    (project / "lines").mkdir()
    (project / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="CoolingChecks"\n', encoding="ascii")
    (project / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
    for name in ("bf_flight.dll", "kiln.dll"):
        shutil.copy2(args.bin / name, project / "bin")
        print(name, hashlib.sha256((project / "bin" / name).read_bytes()).hexdigest())
    shutil.copy2(ROOT / "game/kiln.gdextension", project)
    for name in ("Catalog.gd", "PartsData.gd"):
        shutil.copy2(ROOT / "game/catalog" / name, project / "catalog")
    for name in ("CoolingDive.gd", "TurbineRun.gd", "StickTape.gd"):
        shutil.copy2(ROOT / "game/lines" / name, project / "lines")
    shutil.copy2(Path(__file__).with_name("cooling_ccd.gd"), project)
    samples = []
    if not args.flight_only:
        samples = [district(project, seed) for seed in SEEDS]
        assert samples[0] == district(project, SEEDS[0]), "seed replay varied"
        assert len(set(digest for _, digest in samples)) == len(SEEDS)
    full = generate.Northbank()
    full.create(SEEDS[0])
    assert any(pad[0] == "cooling" for pad in full.pads), "Northbank did not include cooling"
    full.save(project / "combined.site", SEEDS[0])
    sys.stdout.flush()
    run = subprocess.run([str(args.godot.resolve()), "--headless", "--path", str(project),
                          "--log-file", str(project / "test.log"), "--quit-after", "4",
                          "--script", "res://cooling_ccd.gd", "--",
                          *(path.name for path, _ in samples), "combined.site",
                          *(["--hall-first"] if args.hall_first else [])],
                         cwd=project, env=env, capture_output=True, text=True, timeout=120)
    print(run.stdout, run.stderr)
    if (run.returncode or "COOLING PASS" not in run.stdout or run.stdout.count("NORTH FLIGHT ") != 3
            or run.stdout.count("HALL FLIGHT ") != 3 or "ERROR:" in run.stderr):
        raise SystemExit("Cooling collision check failed")


if __name__ == "__main__":
    main()
