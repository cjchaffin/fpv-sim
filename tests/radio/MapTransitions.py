"""Exercise map, replay and receiver transitions in an isolated firmware build.

Run after tools/build.py WORK --firmware --world. Add --link to test a real
loopback virtual controller listener. No companion browser, USB or pilot files
are used. All binaries and the disposable profile stay in WORK/radio.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile

from integration import HERE, ROOT, build_test_core, edit, prepare_game, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--link", action="store_true", help="Exercise the local virtual FC listener")
    args = parser.parse_args()
    work = args.work.resolve()
    if not args.work.is_absolute() or work.name != "work" or work.is_relative_to(ROOT):
        parser.error("Pass the absolute local thread work directory.")
    dll = work / "firmware/b/bf_flight.dll"
    if not (work / "sim-bf/Northbank.site").is_file() or not dll.is_file():
        parser.error("Build the firmware game and site first.")
    if b":demo:" not in dll.read_bytes():
        parser.error("Rebuild the firmware with isolated demo support first.")

    (work / "radio").mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="map-", dir=work / "radio"))
    print("Isolated map and replay test", scratch, flush=True)
    game = scratch / "g"
    prepare_game(work, scratch, game)
    # Keep the test runner alive through all three simulated window closes.
    # The isolated copy still saves, closes the controller and requests exit.
    edit(game / "CloseGuard.gd", ("sim.get_tree().quit()",
                                  'sim.set_meta("qa_exit_requested", true)', 1))
    if args.link:
        bundle = work / "bf-app/Betaflight-App.zip"
        if not bundle.is_file():
            parser.error("Build the local App bundle before running --link.")
        destination = scratch / "bf-app"
        destination.mkdir()
        copied = Path(shutil.copy2(bundle, destination))
        digest = hashlib.sha256(copied.read_bytes()).hexdigest()
        staged = (work / "sim-bf/BuildInfo.gd").read_text(encoding="utf8")
        if f'COMPANION="{digest}"' not in staged:
            parser.error("The companion archive does not match this staged build.")
        print("App bundle SHA-256", digest, flush=True)
    shutil.copy2(HERE / "MapTransitions.gd", game)
    build_test_core(work, scratch, game)
    exe = scratch / "editor/Godot_v4.8-stable_win64_console.exe"
    cmd = [exe, "--headless", "--path", game, "--script", "res://MapTransitions.gd",
           "--quit-after", "1200"]
    if args.link:
        cmd.extend(["--", "--link"])
    out = run(cmd, scratch / "test.log", scratch)
    print(out, end="")
    if "MAP_TRANSITIONS PASS " not in out or "QA_FAIL " in out or "SCRIPT ERROR" in out:
        raise SystemExit("Map and replay checks did not finish cleanly.")


if __name__ == "__main__":
    main()
