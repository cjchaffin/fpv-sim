"""Check recovery messages in the headless pilot menus with an inert core.

Run python -B tests/profiles/notice.py WORK with the external absolute work
directory containing the Godot 4.8 Win64 editor. No native build is needed.
"""
import argparse
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    arg = parser.parse_args().work
    work = arg.resolve(strict=True)
    if not arg.is_absolute() or work.name != "work" or work.is_relative_to(ROOT):
        parser.error("Use an absolute local work folder outside the checkout.")
    base = work / "recovery-notice"
    base.mkdir(exist_ok=True)
    if base.resolve().parent != work:
        parser.error("Keep recovery-notice inside WORK.")
    scratch = Path(tempfile.mkdtemp(prefix="check-", dir=base))
    print("Private notice fixture", scratch, flush=True)
    # Use the pilot suite's exact host, recorded labels and headless assets.
    # It copies only test scripts, game scripts and their static dependencies.
    prepare = runpy.run_path(str(ROOT / "tests/pilot/check.py"))["prepare"]
    game = prepare(scratch)
    shutil.copy2(HERE / "RecoveryNotice.gd", game)
    editor = scratch / "editor"
    editor.mkdir()
    for suffix in ("", "_console"):
        shutil.copy2(work / f"engine/Godot_v4.8-stable_win64{suffix}.exe", editor)
    (editor / "_sc_").touch()
    env = os.environ.copy()
    env.pop("KILN_SHOTS", None)
    for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "HOME", "USERPROFILE"):
        folder = scratch / key
        folder.mkdir()
        env[key] = str(folder)
    env["KILN_NOTICE_ROOT"] = env["APPDATA"]
    for name, flags in [("import", ["--import"]), ("notice", ["--script", "res://RecoveryNotice.gd"])]:
        result = subprocess.run(
            [editor / "Godot_v4.8-stable_win64_console.exe", "--headless",
             "--audio-driver", "Dummy", "--path", game, *flags],
            env=env, cwd=game, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
        (scratch / (name + ".log")).write_bytes(result.stdout)
        output = result.stdout.decode("utf-8", "replace").replace("\r", "")
        if result.returncode or "ERROR:" in output:
            raise SystemExit(output or f"Godot exited with {result.returncode}")
    print(output.strip())
    if "RECOVERY_NOTICE PASS" not in output:
        raise SystemExit("Recovery checks did not finish.")


if __name__ == "__main__":
    main()
