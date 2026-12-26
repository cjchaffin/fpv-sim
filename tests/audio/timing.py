"""Stage the native audio timing check in a new, local headless Godot project."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True, help="Godot 4.8 console executable")
    parser.add_argument("--bin", type=Path, required=True, help="Matching host and controller DLLs")
    parser.add_argument("--scratch", type=Path, required=True, help="New absolute output folder")
    args = parser.parse_args()
    work = args.scratch.resolve()
    if not args.scratch.is_absolute() or work.exists() or work.is_relative_to(ROOT):
        parser.error("Choose a new absolute scratch path outside the repository.")

    (work / "bin").mkdir(parents=True)
    (work / ".godot").mkdir()
    for binary in ("kiln.dll", "bf_flight.dll"):
        path = work / "bin" / binary
        shutil.copyfile(args.bin / binary, path)
        print(binary, hashlib.sha256(path.read_bytes()).hexdigest())
    shutil.copyfile(ROOT / "game/kiln.gdextension", work / "kiln.gdextension")
    shutil.copyfile(ROOT / "game/FlightDemo.gd", work / "FlightDemo.gd")
    for name in ("catalog", "lines"):
        (work / name).mkdir()
        for source in (ROOT / "game" / name).glob("*.gd"):
            shutil.copyfile(source, work / name / source.name)
    shutil.copyfile(HERE / "Timing.gd", work / "Timing.gd")
    (work / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
    (work / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="SoundFixture"\n'
        'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="SoundFixture"\n'
        'run/max_fps=165\n[audio]\ndriver/output_latency=15\n', encoding="ascii")

    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME", "TMP", "TEMP"):
        (work / key).mkdir()
        env[key] = str(work / key)
    env["KILN_AUDIO_TEST_ROOT"] = str(work / "APPDATA/SoundFixture")
    result = subprocess.run(
        [args.godot.resolve(), "--headless", "--audio-driver", "Dummy", "--path", work,
         "--log-file", work / "engine.log", "--quit-after", "1200", "--script", "res://Timing.gd"],
        cwd=work, env=env, timeout=45, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    (work / "run.txt").write_text(result.stdout, encoding="utf-8")
    print(result.stdout, end="")
    if (result.returncode or "AUDIO_TIMING PASS" not in result.stdout
            or "ERROR:" in result.stdout or "WARNING:" in result.stdout):
        raise SystemExit("Audio timing checks did not finish cleanly.")


if __name__ == "__main__":
    main()
