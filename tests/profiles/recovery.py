"""Check synthetic hangar recovery and controller writes in a private game copy.

Run python -B tests/profiles/recovery.py WORK after tools/build.py WORK --firmware
--world. Use the same absolute local work folder. No hardware, browser, network
listener or installed pilot profile is used.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "radio"))
from integration import ROOT, build_test_core, prepare_game, run


def main():
    # A redirected Windows console may use cp1252. Keep the full Unicode log
    # in scratch and escape unsupported characters on the terminal.
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    arg = parser.parse_args().work
    work = arg.resolve()
    if not arg.is_absolute() or work.name != "work" or work.is_relative_to(ROOT):
        parser.error("Pass the absolute local work directory outside your checkout.")
    exe = work / "engine/Godot_v4.8-stable_win64_console.exe"
    for required in (exe, work / "sim-bf/Northbank.site", work / "firmware/b/bf_flight.dll"):
        if not required.is_file():
            parser.error("Prepare the firmware build first. Missing " + str(required))

    # A short prefix accommodates long Godot import cache names on Windows.
    (work / "radio").mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="r-", dir=work / "radio"))
    print("Isolated save recovery test", scratch, flush=True)
    game = scratch / "g"
    prepare_game(work, scratch, game)
    shutil.copy2(HERE / "Recovery.gd", game)
    build_test_core(work, scratch, game)
    print("Test firmware SHA-256", hashlib.sha256((game / "bin/bf_flight.dll").read_bytes()).hexdigest())
    # Source overlays can introduce a new texture since the staged build.
    # Import any missing resources only in this disposable headless copy.
    if any(not asset.with_suffix(".png.import").is_file() for asset in game.rglob("*.png")):
        run([exe, "--headless", "--path", game, "--import"], scratch / "import.log", scratch)

    # Also exercise the UTF-8 controller path on Windows. The test double-checks
    # this exact directory before starting Main or creating any synthetic saves.
    profile = scratch / "APPDATA" / "QA-\u65e5"
    profile.mkdir()
    os.environ["APPDATA"] = str(profile)
    os.environ["KILN_RECOVERY_ROOT"] = str(profile / "RadioQAFixture")
    out = run([exe, "--headless", "--path", game, "--script", "res://Recovery.gd",
               "--quit-after", "1200"], scratch / "recovery.log", scratch)
    print(out, end="")
    if "SAVE_RECOVERY PASS " not in out or "QA_FAIL " in out:
        raise SystemExit("Save recovery checks did not finish cleanly.")


if __name__ == "__main__":
    main()
