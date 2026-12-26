"""Verify version 1 hangars from 0.5 and 0.6 with Godot 4.8 on Windows.

The default run recreates the pinned synthetic writer bytes. Optionally provide
--v05 and --v06 source roots to repeat with those exact historical writers.
All disk probes stay inside a new disposable directory outside the repository.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
COMMON = {
    "catalog/Catalog.gd": "0e1209b609a6971a27bca85d8605c4e5d0deb402c1a257666e20adbb5bbb3f4f",
    "catalog/PartsData.gd": "64a8126e53fe25a40264f712d2dcd2c0b3f666d46f6f04d14ebc8bb9e42f2026",
    "aircraft/Match.gd": "092ee12c7c6f378c9a414a36670312a90b67d118bcb37b85a4ea2b6170e99e26",
    "aircraft/ModesView.gd": "818708535e9f707bc8a6147a88e6009c2dafe34abee5c83ad13a01aac1b8924e",
}
WRITER = {
    5: "efbf3a5d7bcf391bac4facaa7d53ca4d64c20cc9e2671750154323a4d9db7426",
    6: "17a9491b463881be8b75f58873d7a3845ffaaace7cb784d1153c62fecf166092",
}
# SHA-256 of the original writer's synthetic primary and distinct previous save.
SEEDS = {
    5: ("0e6c19c9dbf48c8bf19195a047a031f7527818fc979085160ef830710f77139a",
        "39675eb512a95407aa2f25f1ff57a7f23ee96da622bbf3e7f871f8c636c9abfb"),
    6: ("fc174ade73e6d0a6dae33864f29edef8314c975478448b955a833264dc1d8ede",
        "62d5c7c71c1971975909d23862969b242431b8cff0924088c441cf0ff83e651f"),
}
IMAGES = {"controller.eeprom": 32768, "hd.osd": 172, "analog.osd": 172}


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def project(directory, source, minor=None):
    directory.mkdir()
    expected = {**COMMON, "Profiles.gd": WRITER.get(minor)}
    if minor is None:
        expected.update({"catalog/Kit.gd": None, "catalog/Fleet.gd": None, "aircraft/BuildEdit.gd": None})
    for name, reference in expected.items():
        target = directory / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(source / "game" / name, target)
        if minor is not None:
            require(digest(target) == reference, f"Unexpected 0.{minor} source for {name}")
        else:
            print(name, digest(target)[:16])
    shutil.copyfile(Path(__file__).with_name("PartsUpgrade.gd"), directory / "PartsUpgrade.gd")
    (directory / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Parts upgrade"\n'
        'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="PartsUpgradeFixture"\n',
        encoding="ascii")
    return directory


def markers(root, minor):
    # Opaque, synthetic files with the expected sizes. Never open a controller.
    for i in range(1, 32, 2):
        folder = root / f"fleet_{i:02}"
        folder.mkdir(parents=True)
        for name, length in IMAGES.items():
            seed = sha256(f"{minor}/{i}/{name}".encode()).digest()
            (folder / name).write_bytes((seed * (length // len(seed) + 1))[:length])


def files(directory):
    return {path.name: (digest(path), path.stat().st_mtime_ns) for path in directory.iterdir()}


def generations(primary, previous):
    return [(digest(p), p.stat().st_mtime_ns) for p in (primary, previous)]


def check_saved_rows(home):
    """Inspect actual JSON, without going through the normalizing reader a second time."""
    saved = json.loads((home / "hangar-v1.json").read_text(encoding="utf-8"))
    variants = json.loads((home / "expanded.json").read_text(encoding="utf-8"))
    cleaned = json.loads((home / "mixed.json").read_text(encoding="utf-8"))
    for data in (saved, variants, cleaned):
        require(data["version"] == 1 and len(data["airframes"]) == 32, "Changed hangar shape")
    for i, row in enumerate(saved["airframes"]):
        hd = i % 2 == 0
        other = "sd" if hd else "hd"
        memory = {"camera": "sd_nano", "vtx": "sd_pico", "goggles": "sd_box"} if hd else {
            "camera": "hd_sprint", "vtx": "hd_dash", "goggles": "hd_fast"}
        require(row["video_kits"] == {other: memory}, "Duplicated or changed kit")
        require(row["optics"][memory["camera"]] == ([i, 75+i] if hd else [60-i, 150-i]),
                "Incorrect inactive lens settings")
        require(("mode_ranges" in row) == (i % 3 != 0) and ("motor_limit" in row) == (i % 2 == 1),
                "Lost sparse controller fields")
        inputs = {"milliohm": 14+i, "charge": 95-i} if i % 4 >= 2 else None
        require(row.get("match_data") == inputs and ("match_data" in row) == bool(inputs),
                "Wrong packed Match fields")
        aircraft = variants["airframes"][i]
        require("match_data" not in aircraft and aircraft["video_kits"] == row["video_kits"],
                "Hardware edit lost memory or kept obsolete match data")
        repaired = cleaned["airframes"][i]
        require(("video_kits" in repaired) == (i % 6 == 5) and ("match_data" in repaired) == (i % 4 != 2),
                "Malformed optional fields persisted")
        require("unknown" not in repaired["optics"] and
                (memory["camera"] in repaired["optics"]) == (i % 16 in (12, 13, 14)),
                "Invalid optical memory persisted")


def exercise(run, engine, current, minor, source):
    case = run / f"v0{minor}"
    case.mkdir()
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME", "TEMP", "TMP"):
        (case / key).mkdir()
        env[key] = str(case / key)
    home = case / "APPDATA" / "PartsUpgradeFixture"
    env["KILN_PARTS_UPGRADE_ROOT"] = str(home)
    first = project(case / "writer", source, minor) if source else current

    def script(phase, directory):
        result = subprocess.run(
            [engine, "--headless", "--audio-driver", "Dummy", "--path", directory,
             "--log-file", case / f"{phase}-godot.log", "--quit-after", "120",
             "--script", "res://PartsUpgrade.gd", "--", phase, str(minor)],
            cwd=case, env=env, timeout=60, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
        (case / f"{phase}.log").write_bytes(result.stdout)
        text = result.stdout.decode("utf-8", "replace").replace("\r", "")
        print(text, end="", flush=True)
        require(result.returncode == 0 and "Godot Engine v4.8." in text
                and f"PARTS_UPGRADE PASS {phase} 0.{minor} " in text
                and "ERROR:" not in text and "PARTS_UPGRADE_FAIL" not in text, f"{phase} failed")

    script("write" if source else "seed", first)
    primary = home / "hangar-v1.json"
    previous = home / "hangar-v1.json.bak"
    fingerprints = (digest(primary), digest(previous))
    print(f"0.{minor} synthetic inputs", *fingerprints, flush=True)
    require(fingerprints == SEEDS[minor], "Synthetic historical save bytes changed")
    originals = primary.read_bytes()
    fleet = home / "aircraft"
    markers(fleet, minor)
    before = {p.name: files(p) for p in fleet.iterdir()}
    old = generations(primary, previous)
    script("inspect", current)
    require(old == generations(primary, previous), "First no-op rewrote a historical generation")
    script("upgrade", current)
    require(previous.read_bytes() == originals, "Lost original pre-upgrade save")
    upgraded = generations(primary, previous)
    script("reopen", current)
    check_saved_rows(home)
    require(upgraded == generations(primary, previous),
            "A no-op after reopening replaced a hangar generation")
    require(all(files(fleet / k) == v for k, v in before.items()), "An original image changed")
    expected = set(before)
    for mode in ("copy", "fresh"):
        data = json.loads((home / f"{mode}.json").read_text(encoding="utf-8"))
        copy = data["options"]["active"]
        require(copy not in expected and copy.isidentifier() and copy == copy.lower(), "Unexpected copy identity")
        expected.add(copy)
        actual = {name: info[0] for name, info in files(fleet / copy).items()}
        original = {name: info[0] for name, info in before["fleet_31"].items()}
        require(actual == (original if mode == "copy" else {}), "Wrong copy contents")
    require({p.name for p in fleet.iterdir()} == expected, "Orphan aircraft folder after rollback")
    require(not any(p.name.endswith(".new") or ".rollback-" in p.name for p in home.iterdir()),
            "Unexpected staging files")
    print(f"PARTS_DISK PASS 0.{minor} 32 aircraft, 48 source markers unchanged, upgraded {upgraded[0][0]}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scratch", type=Path, required=True)
    cli.add_argument("--godot", type=Path, required=True)
    cli.add_argument("--v05", type=Path, help="Optional pinned 0.5 source checkout")
    cli.add_argument("--v06", type=Path, help="Optional pinned 0.6 source checkout")
    args = cli.parse_args()
    work = args.scratch.resolve()
    source_paths = [p.resolve() for p in (ROOT, args.v05, args.v06) if p]
    if sys.platform != "win32" or not args.scratch.is_absolute() or any(work.is_relative_to(p) for p in source_paths):
        cli.error("Use Windows with an absolute local scratch path outside the checkout.")
    console = args.godot.resolve()
    companion = console.with_name(console.name.removesuffix("_console.exe") + ".exe")
    if not console.name.endswith("_console.exe") or not console.is_file() or not companion.is_file():
        cli.error("Supply the Godot 4.8 Windows console executable beside its companion.")
    work.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="parts-upgrade-", dir=work))
    print("Isolated run", run, flush=True)
    engine = run / "engine"
    engine.mkdir()
    for exe in (console, companion):
        shutil.copyfile(exe, engine / exe.name)
    (engine / "_sc_").touch()
    current = project(run / "current", ROOT)
    for minor, source in ((5, args.v05), (6, args.v06)):
        exercise(run, engine / console.name, current, minor, source)


if __name__ == "__main__":
    main()

