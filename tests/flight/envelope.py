"""Audit catalog acceptance, legacy fixture bytes and native flight margins with x64 MSVC."""
import argparse
import hashlib
import itertools
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
LEGACY = "a7d0b8b45e6be2316b86c50caf3c79f524033494f5eef790fa8c68b8a3d092ae"


def expected():
    """Enumerate dimensions independently of the in-game compatibility functions."""
    axes = (
        ("standard", "light", "loaded"),
        ("yard225", "light215", "brace235", "dash212", "relay242"),
        ("m1850", "m1750", "m1950", "xing2", "m1680", "m2020", "m2550"),
        ("tri43", "tri35", "bi40", "hqv2", "bms", "p5140", "tri5038", "quad5038", "bi5240"),
        ("p1300", "p1550", "rl3", "rl5", "p1100", "p1800", "p4s1500"),
        ("fifty", "compact", "sixty", "mini45", "mini52"),
    )
    legal, blocked = set(), set()
    for key in itertools.product(*axes):
        load, frame, motor, prop, pack, esc = key
        fits = pack == "p4s1500" or (motor != "m2550" and esc != "mini45")
        if frame == "dash212":
            fits &= load == "light" and esc in ("compact", "mini45", "mini52")
            fits &= prop in ("bi40", "hqv2", "tri5038", "quad5038")
        if prop == "bi5240":
            fits &= frame in ("brace235", "relay242")
        (legal if fits else blocked).add(key)
    return legal, blocked


def audit(path):
    legal, blocked = expected()
    legacy = path.with_suffix(".txt.legacy")
    rejected = path.with_suffix(".txt.rejected.tsv")
    for p in (path, rejected, legacy):
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        print(p.name, digest)
        if p == legacy and digest != LEGACY:
            raise SystemExit("Legacy catalog inputs changed")
    with path.open(encoding="utf-8") as rows, legacy.open(encoding="utf-8") as old:
        previous = next(old, None)
        for row in rows:
            fields = row.split()
            key = tuple(fields[:6])
            if key not in legal or len(fields) != 29 or not all(math.isfinite(float(v)) for v in fields[6:]):
                raise SystemExit(f"Unexpected, duplicate or malformed build {key}")
            legal.remove(key)
            cells = "4" if key[4] == "p4s1500" else "6"
            fit = key[2:4] == ("xing2", "p5140") and cells == "6"
            if fields[23] != cells or fields[28] != str(int(fit)):
                raise SystemExit(f"Cell count or bench fit mismatch {key}")
            if row == previous:
                previous = next(old, None)
        if previous is not None or legal:
            raise SystemExit("Missing legacy or expanded builds")
    with rejected.open(encoding="utf-8") as rows:
        if next(rows).strip().split("\t") != ["load", "frame", "motor", "prop", "battery", "esc", "warnings"]:
            raise SystemExit("Malformed rejection header")
        for row in rows:
            fields = row.rstrip().split("\t")
            key = tuple(fields[:6])
            if key not in blocked or len(fields) != 7 or not fields[6].strip():
                raise SystemExit(f"Unexpected, duplicate or unexplained rejection {key}")
            blocked.remove(key)
        if blocked:
            raise SystemExit("Missing rejections")
    print("MATRIX PASS 33075 raw builds, 18630 valid, 14445 rejected, 2592 original", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scratch", type=Path, required=True)
    cli.add_argument("--godot", type=Path, required=True, help="Godot 4.8 Windows console executable")
    args = cli.parse_args()
    scratch = args.scratch.resolve()
    if not args.scratch.is_absolute() or scratch.is_relative_to(ROOT):
        cli.error("Use absolute local scratch outside the checkout.")
    compiler = shutil.which("cl.exe")
    if not compiler:
        cli.error("Start from an x64 Visual Studio developer prompt.")
    engine = args.godot.resolve()
    companion = engine.with_name(engine.name.removesuffix("_console.exe") + ".exe")
    if not engine.name.endswith("_console.exe") or not engine.is_file() or not companion.is_file():
        cli.error("Supply the Windows console executable alongside its engine.")
    scratch.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="envelope-", dir=scratch))
    print("Isolated test", run, flush=True)
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME", "TEMP", "TMP"):
        (run / key).mkdir()
        env[key] = str(run / key)
    for file in (engine, companion):
        shutil.copyfile(file, run / file.name)
    (run / "_sc_").touch()
    for name in ("game/catalog/Catalog.gd", "game/catalog/PartsData.gd", "src/flight/Flight.hpp",
                 "src/world/Collision.hpp", "tests/world/PropSupport.cpp", "tests/flight/envelope.cpp"):
        (run / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, run / name)
    shutil.copyfile(Path(__file__).with_suffix(".gd"), run / "game/envelope.gd")
    (run / "game/project.godot").write_text("config_version=5\n", encoding="ascii")

    def execute(log, command, marker=""):
        result = subprocess.run(command, cwd=run, env=env, timeout=600,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        (run / log).write_bytes(result.stdout)
        output = result.stdout.decode("utf-8", errors="replace")
        print(output, flush=True)
        if result.returncode or marker not in output or "ERROR:" in output:
            raise SystemExit(f"Failed {log}")

    fixtures = run / "fixtures.txt"
    execute("export.log", [run / engine.name, "--headless", "--audio-driver", "Dummy",
            "--path", run / "game", "--log-file", run / "godot.log",
            "--script", "res://envelope.gd", "--", fixtures], "Flight fixtures 18630 accepted")
    audit(fixtures)
    for source in ("tests/world/PropSupport.cpp", "tests/flight/envelope.cpp"):
        name = Path(source).stem
        execute(name + "-build.log", [compiler, "/nologo", "/std:c++17", "/O2", "/MT", "/W4",
                "/WX", "/EHsc", "/utf-8", "/permissive-", "/fp:precise", "/Isrc", source,
                "/Fe:" + name + ".exe"])
    execute("support.log", [run / "PropSupport.exe"], "PROP_SUPPORT PASS")
    execute("legacy.log", [run / "envelope.exe", "fixtures.txt.legacy", "--legacy"], "ENVELOPE PASS 2592")
    execute("expanded.log", [run / "envelope.exe", "fixtures.txt"], "ENVELOPE PASS 18630")


if __name__ == "__main__":
    main()

