"""Run the pilot menu checks with Godot 4.8 in an isolated local work directory."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def map_metadata():
    # Exercise the shipped names, approach cues and instrument values without
    # loading a native site. Keep only the pads and panorama in the fixture.
    sys.path.insert(0, str(ROOT / "tools/site"))
    try:
        from locations import LOCATIONS, make_site

        maps = {}
        for key in LOCATIONS:
            site = make_site(key, 198604)
            maps[key] = {"pads": site.pads, "views": site.views[:1]}
        return maps
    finally:
        sys.path.pop(0)


def prepare(work):
    game = work / "game"
    game.mkdir()
    (game / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="KilnMenuFixture"\n',
        encoding="utf8",
    )
    # Copy scripts and only their static dependencies. No GDExtension, launch
    # scene, live receiver, pilot directory or generated map is used here.
    source = ROOT / "game"
    files = set(source.rglob("*.gd"))
    for script in tuple(files):
        for path in re.findall(r'preload\("res://([^"]+)"\)', script.read_text(encoding="utf8")):
            files.add(source / path)
    for item in files:
        dest = game / item.relative_to(source)
        if item == source / "site/World.gd":
            # In this copy alone, replace the native site build with a small
            # subclass. Keep World constants, coordinates and pad routing.
            dest = game / "site/WorldSource.gd"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(item, dest)
    for script in HERE.glob("*.gd"):
        dest = game / ("site/World.gd" if script.name == "FixtureWorld.gd" else script.name)
        shutil.copyfile(script, dest)
    (game / "map-fixture.json").write_text(json.dumps(map_metadata()), encoding="utf8")
    return game


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="Local scratch outside the checkout")
    parser.add_argument("godot", type=Path, help="Godot 4.8 executable")
    args = parser.parse_args()
    base = args.work.resolve(strict=True)
    if base.is_relative_to(ROOT):
        parser.error("Use a local work directory outside this checkout")
    engine = args.godot.resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=base, prefix="pilot-") as folder:
        work = Path(folder)
        env = os.environ.copy()
        env.pop("KILN_SHOTS", None)
        env["KILN_MENU_WORK"] = str(work)
        for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "HOME", "USERPROFILE",
                    "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
            (work / key).mkdir()
            env[key] = str(work / key)
        game = prepare(work)
        for action in (["--import"], ["--script", "res://PilotReview.gd"]):
            proc = subprocess.run(
                [engine, "--headless", "--audio-driver", "Dummy", "--path", game, *action],
                cwd=game, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf8", errors="replace", timeout=90,
            )
            if proc.returncode or "ERROR:" in proc.stdout:
                raise SystemExit(proc.stdout or f"Godot exited with {proc.returncode}")
        if "PILOT_CHECK PASS" not in proc.stdout:
            raise SystemExit(f"No completion marker\n{proc.stdout}")
        print(proc.stdout.strip())


if __name__ == "__main__":
    main()
