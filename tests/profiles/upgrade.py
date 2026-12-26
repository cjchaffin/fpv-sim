"""Test 0.2 and 0.3 synthetic hangars against the current reader on Win64.

Run python -B tests/profiles/upgrade.py WORK after building the current
firmware. WORK is the absolute external work directory used by tools/build.py.
The manifests use the earlier v1 fields. The virtual controller library
creates the test EEPROMs today, so this checks tune identity across a hangar
upgrade without running an older build or using anyone's controller files.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from firmware.tests.imports.check import Virtual, files


def seed(fc, aircraft):
    # Two distinct tunes. The second was flown in both video formats and
    # its saved analog and HD voltage positions must remain independent.
    first = aircraft / "k5"
    second = aircraft / "k1766711000_745001"
    fc.open(first, 1)
    fc.apply("set roll_srate = 73")
    fc.open(second, 1)
    fc.apply("set roll_srate = 82\nset osd_vbat_pos = 2149")
    fc.open(second, 0)
    fc.apply("set osd_vbat_pos = 2115")
    fc.open(second, 1)
    fc.open(second, 0)
    fc.close()
    return first, second


def run(work, scratch):
    # Profiles, matching and the catalog only. This project has no native host, input
    # backend, game startup script, Configurator or network listener.
    for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        folder = scratch / key
        folder.mkdir()
        os.environ[key] = str(folder)
    profile = scratch / "APPDATA" / "UpgradeFixture"
    os.environ["KILN_UPGRADE_ROOT"] = str(profile)
    game = scratch / "project"
    game.mkdir()
    shutil.copy2(ROOT / "game/Profiles.gd", game)
    (game / "aircraft").mkdir()
    shutil.copy2(ROOT / "game/aircraft/Match.gd", game / "aircraft")
    shutil.copy2(ROOT / "game/aircraft/ModesView.gd", game / "aircraft")
    shutil.copy2(Path(__file__).with_name("Upgrade.gd"), game)
    shutil.copytree(ROOT / "game/catalog", game / "catalog")
    (game / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Upgrade fixture"\n'
        'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="UpgradeFixture"\n',
        encoding="utf-8")
    editor = scratch / "editor"
    editor.mkdir()
    for suffix in ("", "_console"):
        shutil.copy2(work / f"engine/Godot_v4.8-stable_win64{suffix}.exe", editor)
    (editor / "_sc_").touch()
    fc = Virtual(shutil.copy2(work / "firmware/b/bf_flight.dll", scratch))
    aircraft = profile / "aircraft"
    first, second = seed(fc, aircraft)
    before = files(aircraft)
    process = subprocess.run(
        [editor / "Godot_v4.8-stable_win64_console.exe", "--headless", "--path", game,
         "--script", "res://Upgrade.gd", "--log-file", scratch / "engine.log", "--quit-after", "120"],
        cwd=scratch, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS, timeout=60)
    (scratch / "upgrade.log").write_bytes(process.stdout)
    text = process.stdout.decode("utf-8", "replace")
    print(text, end="")
    # Compare bytes and write times before reopening any controller.
    if files(aircraft) != before:
        raise SystemExit("A controller file or directory changed during the upgrade.")
    fc.open(first, 1)
    assert fc.read().srate[0] == 73
    fc.open(second, 0)
    assert (fc.read().srate[0], fc.read().vbat) == (82, 2115)
    fc.close()
    assert files(aircraft) == before
    # Switching layouts writes a bank. Exercise that on a separate copy.
    other = shutil.copytree(second, scratch / "layout-check")
    fc.open(other, 1)
    assert (fc.read().srate[0], fc.read().vbat) == (82, 2149)
    fc.close()
    print("TUNE_IDENTITY PASS two aircraft and both layouts, source bytes and times preserved")
    if process.returncode or "UPGRADE PASS " not in text or "UPGRADE_FAIL" in text or "ERROR:" in text:
        raise SystemExit("Upgrade compatibility checks failed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    arg = parser.parse_args().work
    work = arg.resolve()
    if not arg.is_absolute() or work.name != "work" or work.is_relative_to(ROOT):
        parser.error("Pass your absolute local work directory outside the checkout.")
    if not __debug__ or sys.platform != "win32":
        parser.error("Use Windows Python without -O to exercise file sharing and native checks.")
    for name in ("engine/Godot_v4.8-stable_win64.exe", "engine/Godot_v4.8-stable_win64_console.exe",
                 "firmware/b/bf_flight.dll"):
        if not (work / name).is_file():
            parser.error(f"Prepare the current Godot and firmware builds. Missing {name}")
    root = work / "upgrade-qa"
    root.mkdir(exist_ok=True)
    if root.resolve().parent != work:
        parser.error("The upgrade scratch directory must be local to WORK.")
    scratch = Path(tempfile.mkdtemp(prefix="run-", dir=root))
    print("Private upgrade fixture", scratch, flush=True)
    run(work, scratch)


if __name__ == "__main__":
    main()
