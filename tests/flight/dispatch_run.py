"""Headless Dispatch demonstration test, using a fresh volatile controller in local scratch."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scratch", type=Path, required=True)
    cli.add_argument("--bin", type=Path, required=True, help="Matching host and controller DLLs")
    cli.add_argument("--godot", type=Path, required=True, help="Portable Godot 4.8 console executable")
    world = cli.add_mutually_exclusive_group()
    world.add_argument("--seed", type=int, default=198604)
    world.add_argument("--site", type=Path, help="Optional previously generated complete Northbank.site")
    args = cli.parse_args()
    working = args.scratch.resolve()
    if not args.scratch.is_absolute() or working.is_relative_to(ROOT):
        cli.error("Use an absolute scratch directory outside the project.")
    working.mkdir(parents=True, exist_ok=True)
    project = Path(tempfile.mkdtemp(prefix="dispatch-", dir=working))
    print("Isolated test", project, flush=True)
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME", "TEMP", "TMP"):
        (project / key).mkdir()
        env[key] = str(project / key)
    for directory in (".godot", "bin", "catalog", "lines"):
        (project / directory).mkdir()
    (project / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="DispatchChecks"\n', encoding="ascii")
    (project / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
    for name in ("bf_flight.dll", "kiln.dll"):
        output = project / "bin" / name
        shutil.copy2(args.bin / name, output)
        print(name, sha256(output.read_bytes()).hexdigest())
    shutil.copy2(ROOT / "game/kiln.gdextension", project)
    for name in ("Catalog.gd", "PartsData.gd"):
        shutil.copy2(ROOT / "game/catalog" / name, project / "catalog")
    for name in ("DispatchRun.gd", "StickTape.gd", "TurbineRun.gd", "CoolingDive.gd"):
        shutil.copy2(ROOT / "game/lines" / name, project / "lines")
    shutil.copy2(Path(__file__).with_suffix(".gd"), project)
    site = project / "Northbank.site"
    if args.site:
        shutil.copy2(args.site, site)
    else:
        sys.path.insert(0, str(ROOT / "tools/site"))
        from generate import Northbank
        district = Northbank()
        district.create(args.seed)
        district.save(site, args.seed)
    print("Site", sha256(site.read_bytes()).hexdigest(), flush=True)
    test = subprocess.run(
        [str(args.godot.resolve()), "--headless", "--path", project,
         "--log-file", project / "dispatch.log", "--quit-after", "3",
         "--script", "res://dispatch_run.gd"],
        env=env, cwd=project, timeout=150, capture_output=True, text=True, errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    print(test.stdout, test.stderr)
    if test.returncode or "DISPATCH PASS" not in test.stdout or "ERROR:" in test.stdout + test.stderr:
        raise SystemExit("Dispatch flight failed")


if __name__ == "__main__":
    main()
