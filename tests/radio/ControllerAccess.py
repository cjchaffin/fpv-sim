"""Exercise controller buttons offline, with simulated connection and browser calls.

Run python -B tests/radio/ControllerAccess.py WORK on a prepared firmware build.
The private game copy uses real UI events, storage and virtual Betaflight.
It has no live Configurator, HTTP server, browser or physical receiver.
"""
import argparse
import os
from pathlib import Path
import shutil
import tempfile

from integration import HERE, ROOT, build_test_core, edit, prepare_game, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    arg = parser.parse_args().work
    work = arg.resolve()
    if not arg.is_absolute() or work.name != "work" or work.is_relative_to(ROOT):
        parser.error("Pass the absolute local work directory outside the checkout.")
    if not (work / "sim-bf/Northbank.site").is_file():
        parser.error("Prepare the firmware game with tools/build.py first.")
    (work / "radio").mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="fc-", dir=work / "radio"))
    print("Isolated offline controller test", scratch, flush=True)
    game = scratch / "g"
    prepare_game(work, scratch, game)
    shutil.copy2(HERE / "ControllerAccess.gd", game)
    # Keep the test tree alive for restart assertions after the real close
    # path saves and releases its endpoints. Only intercept the final quit.
    edit(game / "CloseGuard.gd", ("sim.get_tree().quit()",
                                  'sim.set_meta("qa_exit_requested", true)', 1))

    # Only substitute the transport and process boundaries. The production
    # scripts still select tabs, validate drafts and manage both lifecycles.
    endpoint = 'Engine.get_meta("qa_companion")'
    edit(game / "Tuning.gd",
         ('app=load("res://LocalApp.gd").new()', "app=" + endpoint, 1),
         ('sim.core.controller("connect",', endpoint + '.controller("connect",', 2),
         ("sim.core.firmware_state()", endpoint + ".firmware_state()", 1))
    edit(game / "Afterglow.gd",
         ("FileAccess.file_exists(edge)", endpoint + ".edge", 1),
         ("OS.create_process(", endpoint + ".create_process(", 1),
         ("OS.shell_open(", endpoint + ".shell_open(", 1))
    # Also prevent any accidental native listener from this test build.
    bridge = Path(shutil.copy2(ROOT / "src/Firmware.inc", scratch))
    edit(bridge, ("ok=bf.bf_configurator(value?5761:0)==BF_OK;", "ok=false;", 1))

    build_test_core(work, scratch, game)
    os.environ["KILN_OFFLINE_CONTROLLER"] = "1"
    exe = scratch / "editor/Godot_v4.8-stable_win64_console.exe"
    log = run([exe, "--headless", "--path", game, "--script", "res://ControllerAccess.gd",
               "--quit-after", "900"], scratch / "access.log", scratch)
    print(log, end="")
    if "CONTROLLER_ACCESS PASS " not in log or "QA_FAIL " in log:
        raise SystemExit("Offline controller checks did not finish cleanly.")


if __name__ == "__main__":
    main()
