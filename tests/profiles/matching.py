"""Test aircraft matching in two isolated, headless Godot processes on Windows.

Run python -B tests/profiles/matching.py WORK with the absolute local work
folder containing the project's portable Godot 4.8 executables.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ENGINE = "Godot_v4.8-stable_win64"


def exercise(work, scratch):
    game = scratch / "game"
    game.mkdir()
    for name in ("Profiles.gd", "aircraft/Match.gd", "aircraft/ModesView.gd",
                 "catalog/Catalog.gd", "catalog/PartsData.gd", "catalog/Kit.gd", "catalog/Fleet.gd"):
        target = game / name
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(ROOT / "game" / name, target)
    shutil.copy2(HERE / "Matching.gd", game)
    (game / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Match fixture"\n'
        'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="MatchFixture"\n',
        encoding="utf8")

    # Keep the portable runtime, settings, logs and synthetic files together.
    engine = scratch / "engine"
    engine.mkdir()
    for suffix in (".exe", "_console.exe"):
        shutil.copy2(work / "engine" / (ENGINE + suffix), engine)
    (engine / "_sc_").touch()
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "HOME", "USERPROFILE"):
        folder = scratch / key
        folder.mkdir()
        env[key] = str(folder)
    env["KILN_MATCH_ROOT"] = str(scratch / "APPDATA" / "MatchFixture")
    for phase in ("save", "read"):
        env["KILN_MATCH_PHASE"] = phase
        result = subprocess.run(
            [engine / (ENGINE + "_console.exe"), "--headless", "--audio-driver", "Dummy",
             "--path", game, "--script", "res://Matching.gd", "--quit-after", "120",
             "--log-file", scratch / (phase + "-engine.log")],
            cwd=scratch, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=60, creationflags=subprocess.CREATE_NO_WINDOW)
        (scratch / (phase + ".log")).write_bytes(result.stdout)
        output = result.stdout.decode("utf8", "replace")
        print(output, end="")
        if (result.returncode or f"MATCH {phase} PASS " not in output
                or "MATCH_FAIL" in output or "ERROR:" in output):
            raise SystemExit(f"Aircraft match {phase} checks failed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    path = parser.parse_args().work
    work = path.resolve(strict=True)
    if not path.is_absolute() or work.name != "work" or work.is_relative_to(ROOT):
        parser.error("Use the absolute local work folder outside the checkout.")
    base = work / "airframes"
    base.mkdir(exist_ok=True)
    if base.resolve() != base:
        parser.error("Keep the aircraft fixture directly inside the local work folder.")
    scratch = Path(tempfile.mkdtemp(prefix="match-", dir=base))
    print("Isolated match fixture", scratch, flush=True)
    exercise(work, scratch)


if __name__ == "__main__":
    main()
