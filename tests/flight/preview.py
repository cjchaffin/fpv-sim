"""Run the Windows preview's K5 regression in a fresh local scratch directory."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build import msvc

CONTROLLER = "9d0dfd22ec2c98214322c5c3b5901fd91330f17d1c18536e7e0ca25efda423be"
FROZEN = (
    "8a49dd11daadb1bf3a47d0a338ad809a961a19e01a8c6b712c36b4c06efdf8d7",
    "3cb518056720d22cd332d902ae40ba8418804c7da559b042198455d9d8f8bde5",
    "0a077b9feef5fb8a4607def74259c5de6a26ee51de01e1bcd2195bf2230e0be7",
)


def verify(file, expected):
    if hashlib.sha256(file.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected bytes in {file.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("package", type=Path, help="Verified Win64 package or stage")
    args = parser.parse_args()
    base = args.work.resolve(strict=True)
    if base.name != "work" or base.is_relative_to(ROOT):
        parser.error("Use a local work folder outside the source tree")
    source = args.package.resolve(strict=True) / "bf_flight.dll"
    verify(source, CONTROLLER)
    work = Path(tempfile.mkdtemp(prefix="k5-", dir=base))
    print(f"Preview checks in {work}", flush=True)
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        (work / key).mkdir()
        env[key] = str(work / key)

    def run(*cmd):
        subprocess.run(cmd, cwd=work, env=env, check=True, timeout=120)

    # Use a limited import library solely as a stand-in for the eight Apple
    # bridge exports. The static host fixture still calls real Win64 firmware.
    exports = ("bf_abi", "bf_version", "bf_last_error", "bf_open",
               "bf_close", "bf_port", "bf_reset", "bf_step")
    (work / "probe.def").write_text(
        "LIBRARY bf_flight.dll\nEXPORTS\n" + "\n".join(exports) + "\n", encoding="ascii")
    flags = ["/nologo", "/std:c++17", "/EHsc", "/permissive-", "/utf-8",
             "/MT", "/O2", "/fp:precise", "/W4", "/WX", "/DNOMINMAX",
             "/I" + str(ROOT), "/I" + str(ROOT / "firmware")]
    commands = [f'@call "{msvc()}" >nul || exit /b 1',
                "@lib /nologo /machine:x64 /def:probe.def /out:probe.lib || exit /b 1"]
    for target, files, extra in (
        ("fixture", ["StaticController.cpp"], ["/DBF_STATIC"]),
        ("dynamic", ["ClosedLoop.cpp"], ["/DKILN_BF_SHA256=" + CONTROLLER]),
        ("limited", ["ClosedLoop.cpp", "FlightOnly.cpp"],
         ["/DBF_STATIC", "/DKILN_FLIGHT_ONLY", "probe.lib"]),
    ):
        args = flags + [str(HERE / f) for f in files] + extra + ["/Fe:" + target + ".exe"]
        (work / (target + ".rsp")).write_text(subprocess.list2cmdline(args) + "\n", encoding="utf8")
        commands.append(f"@cl @{target}.rsp || exit /b 1")
    (work / "compile.cmd").write_text("\n".join(commands) + "\n", encoding="utf8")
    run("cmd.exe", "/D", "/C", "compile.cmd")
    for mode in ("run", "abi", "shutdown"):
        run(work / "fixture.exe", mode)
    dll = work / source.name
    shutil.copyfile(source, dll)
    verify(dll, CONTROLLER)
    for host in ("dynamic", "limited"):
        for case, expected in enumerate(FROZEN):
            for repeat in (1, 2):
                output = work / f"{host}-{case}-{repeat}.bin"
                run(work / (host + ".exe"), str(case), output.name)
                if output.stat().st_size != 3000 * 192:
                    raise ValueError(f"Invalid length in {output.name}")
                verify(output, expected)
    print("K5_PREVIEW PASS 12 traces, 36000 ticks, Win64 only")


if __name__ == "__main__":
    main()
