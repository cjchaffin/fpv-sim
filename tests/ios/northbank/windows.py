"""Build the isolated Godot test host. Does not build, run or modify desktop Kiln.

Use a scratch root containing the pinned Godot editor, a release godot-cpp
build as in extension.sh (Windows platform) and a verified 1.6.0 BF DLL.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build

BF = "9d0dfd22ec2c98214322c5c3b5901fd91330f17d1c18536e7e0ca25efda423be"
IOS = ROOT / "tests/ios"


def compile_host(work: Path, dll: Path):
    if build.checksum(dll) != BF:
        raise ValueError("Expected the original Windows 1.6.0 virtual BF library")
    obj = work / "nb-obj"
    obj.mkdir(exist_ok=True)
    shutil.copy2(dll, obj / "bf_flight.dll")
    exports = ["bf_open", "bf_close", "bf_port", "bf_abi", "bf_reset", "bf_step", "bf_step_mode", "bf_get_settings", "bf_apply"]
    (obj / "bf.def").write_text("LIBRARY bf_flight.dll\nEXPORTS\n" + "\n".join(exports) + "\n")
    flags = ["/nologo", "/EHsc", "/std:c++20", "/Zc:__cplusplus", "/utf-8", "/MT", "/O2",
             "/permissive-", "/bigobj", "/W3", "/external:anglebrackets", "/external:W0",
             "/DTYPED_METHOD_BIND", "/DNOMINMAX", "/DWINDOWS_ENABLED", "/DTHREADS_ENABLED",
             "/DNDEBUG", "/DGDEXTENSION", "/I../cpp/include", "/I../cpp/gen/include",
             "/I"+str(ROOT), "/I"+str(ROOT / "src"), "/I"+str(ROOT / "firmware")]
    args = flags + ["/LD", str(IOS / "Pilot.cpp"),
                    "../cpp/bin/libgodot-cpp.windows.template_release.x86_64.lib",
                    "bf_flight.lib", "/link", "/INCREMENTAL:NO", "/OPT:REF", "/OPT:ICF", "/OUT:Pilot.dll"]
    (obj / "pilot.rsp").write_text(subprocess.list2cmdline(args)+"\n")
    (obj / "pilot.cmd").write_text(
        f'@call "{build.msvc()}" >nul || exit /b 1\n'
        '@lib.exe /nologo /DEF:bf.def /MACHINE:X64 /OUT:bf_flight.lib || exit /b 1\n'
        '@cl.exe @pilot.rsp\n', encoding="utf8")
    print(build.run(["cmd.exe", "/D", "/C", "pilot.cmd"], work / "nb-compile.log", obj))
    if build.checksum(obj / "bf_flight.dll") != BF:
        raise ValueError("Mismatched BF copy")


def stage(work: Path):
    target = work / "northbank-app"
    target.mkdir(exist_ok=True)
    for file in (IOS / "app").iterdir():
        if file.is_file() and file.suffix in {".gd", ".tscn", ".godot", ".cfg", ".gdshader", ".gdshaderinc", ".svg"}:
            shutil.copy2(file, target)
    for name in ("Pilot.dll", "bf_flight.dll"):
        shutil.copy2(work / "nb-obj" / name, target)
    for name in ("Northbank.nbk", "NorthbankBuild.gd"):
        shutil.copy2(work / "bake" / name, target)
    for file in ("game/input/UdpJoystick.gd", "game/site/Boundary.gd", "game/fonts/BarlowCondensed-Bold.ttf"):
        shutil.copy2(ROOT / file, target)
    sys.path.insert(0,str(ROOT / "tools/ios"))
    import shared
    shared.stage(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--compile", type=Path, metavar="BF_DLL")
    parser.add_argument("--stage", action="store_true")
    opt = parser.parse_args()
    path = opt.work.resolve()
    build.prepare(path)
    if opt.compile:
        compile_host(path, opt.compile)
    if opt.stage:
        print(stage(path))
