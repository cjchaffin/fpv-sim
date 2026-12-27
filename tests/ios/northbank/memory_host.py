"""Test the mobile controller path on Win64, using a private extracted offline kit.

Builds only a disposable GDExtension and virtual firmware. This runs the same
memory-backed controller and Pilot.cpp as the Apple target, with a Windows
link step. No network, physical device, installed game or pilot profile.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
IOS = ROOT / "tests/ios"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/ios"))
import build
from kit import verify


# The two host compilers must not share C++ objects. Only the 23 numeric
# controls cross this boundary. The firmware validates the values again.
BRIDGE = '''#include "VirtualTune.hpp"
extern "C" int nb4_memory(const int *data) {
    northbank::Tune t{};
    for (int i=0;i<23;++i) t[i]=data[i];
    return northbank::apply_memory(t);
}
'''
CALLER = '''#include "tests/ios/VirtualTune.hpp"
extern "C" __declspec(dllimport) int nb4_memory(const int *data);
int northbank::apply_memory(const northbank::Tune &t) { return nb4_memory(t.data()); }
'''
EXPORTS = ("bf_open", "bf_close", "bf_abi", "bf_step", "bf_step_mode", "bf_get_settings",
           "bf_port", "bf_reset", "nb4_memory")
# Keep core.cmake's exact firmware patches, EEPROM hooks and compile flags.
# Supply the Win64 parameter-group linker script instead of the Mach-O step.
TARGET = '''
if(LIBFPV_WITH_LWS OR NOT LIBFPV_STATIC_BUILD OR NOT MINGW)
  message(FATAL_ERROR "Expected the socket-free host")
endif()
add_library(nbmemory SHARED "${KILN_STAGE}/apple_bridge.cpp" "${KILN_STAGE}/host_entry.cpp"
  "${KILN_STAGE}/mem.def" src/shared/config/bf_config.cpp src/shared/util/log.cpp
  $<TARGET_OBJECTS:fpv_zstd>)
target_compile_definitions(nbmemory PRIVATE BF_STATIC FMT_HEADER_ONLY=1 NOMINMAX)
target_compile_features(nbmemory PRIVATE cxx_std_20)
target_compile_options(nbmemory PRIVATE -mno-ms-bitfields -Wa,-mbig-obj -ffp-contract=off -fno-fast-math)
target_include_directories(nbmemory PRIVATE include src/server src/shared src/client "${ZSTD_DIR}"
  "${SIMITL_DIR}/src" "${SIMITL_DIR}/lib" "${FMT_DIR}/include" "${KILN_STAGE}")
target_link_libraries(nbmemory PRIVATE "$<LINK_LIBRARY:WHOLE_ARCHIVE,simitl_core>" winmm)
target_link_options(nbmemory PRIVATE "-T${SIMITL_LINKER_SCRIPT}" -static-libgcc -static-libstdc++ -static)
set_target_properties(nbmemory PROPERTIES PREFIX "")
'''


def write(path, text):
    path.write_bytes(text.encode("utf8"))


def configure_host(stage, fpv):
    source = IOS / "core.cmake"
    cm = source.read_text("utf8")
    start = cm.index('include("${KILN_STAGE}/patches.cmake")')
    end = cm.index('add_library(kiln_config STATIC', start)
    write(stage / "host.cmake", cm[start:end] + TARGET)
    write(stage / "host_entry.cpp", BRIDGE)
    write(stage / "mem.def", "EXPORTS\n" + "\n".join(EXPORTS) + "\n")
    cf = fpv / "CMakeLists.txt"
    cm = cf.read_text("utf8")
    marker = "if(APPLE)\n  set(LIBFPV_STATIC_BUILD ON)"
    if cm.count(marker) != 1 or cm.count(source.as_posix()) != 1:
        raise ValueError("Review upstream simulator configuration")
    cm = cm.replace(marker, marker.replace("APPLE", "APPLE OR MINGW"))
    write(cf, cm.replace(source.as_posix(), (stage / "host.cmake").as_posix()))


def build_host(work, tools, kit, output):
    spec = json.loads((kit / "build.json").read_text("utf8"))
    if spec["mode"] != "offline":
        raise ValueError("Extract the local offline kit into a clean directory")
    verify.verify(kit, spec)
    # Use the reviewed local sources. Require exact correspondence to the
    # kit, including the bridge generator and all firmware build inputs.
    for item in (kit / "source").rglob("*"):
        if not item.is_file():
            continue
        name = item.relative_to(kit / "source")
        if name.parts[:3] == ("tests", "ios", "app"):
            continue
        if item.read_bytes().replace(b"\r\n", b"\n") != (ROOT / name).read_bytes().replace(b"\r\n", b"\n"):
            raise ValueError(f"Source mismatch for {name}")
    build.prepare(work)
    output.mkdir()
    stage, obj, host = output / "s", output / "b", output / "host"
    host.mkdir()
    paths = [tools / "mingw64/bin", tools / "cmake-3.31.10-windows-x86_64/bin", tools]
    for path, binary in zip(paths, ("gcc.exe", "cmake.exe", "ninja.exe")):
        if not (path / binary).is_file():
            raise FileNotFoundError(path / binary)
    os.environ.update(PATH=os.pathsep.join(map(str, paths)) + os.pathsep + os.environ["PATH"],
                      GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1",
                      GIT_CONFIG_GLOBAL="NUL", GIT_CONFIG_COUNT="2",
                      GIT_CONFIG_KEY_0="core.autocrlf", GIT_CONFIG_VALUE_0="false",
                      GIT_CONFIG_KEY_1="core.longpaths", GIT_CONFIG_VALUE_1="true",
                      GIT_COMMITTER_NAME="Local Build", GIT_COMMITTER_EMAIL="local@example.invalid",
                      HOME=str(output), USERPROFILE=str(output), KILN_SOURCE_PACKS=str(kit / "inputs"))
    def run(tag, *cmd):
        build.run(cmd, output / (tag + ".log"), output, timeout=600)
    run("prepare", sys.executable, "-B", IOS / "prepare.py", stage)
    run("pinned", sys.executable, "-B", IOS / "stage_core.py", stage, "iphoneos")
    fpv = stage / "iphoneos-src"
    configure_host(stage, fpv)
    run("configure", "cmake", "-S", fpv, "-B", obj, "-G", "Ninja", "-DKILN_STAGE=" + stage.as_posix(),
        "-DCMAKE_EXPORT_NO_PACKAGE_REGISTRY=ON", "-DFETCHCONTENT_FULLY_DISCONNECTED=ON",
        "-DLIBFPV_WITH_SDL=OFF", "-DLIBFPV_WITH_OVERLAY=OFF", "-DLIBFPV_BUILD_EXAMPLES=OFF",
        "-DLIBFPV_BUILD_TESTS=OFF", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_COMPILER=gcc",
        "-DCMAKE_CXX_COMPILER=g++", "-DCMAKE_RC_COMPILER=windres", "-DCMAKE_C_STANDARD=11",
        "-DCMAKE_OBJECT_PATH_MAX=400")
    run("build", "cmake", "--build", obj, "--target", "nbmemory", "--parallel", "4")
    dll = obj / "nbmemory.dll"
    imports = subprocess.check_output(["objdump", "-p", dll], text=True, errors="replace")
    if re.search(r"\b(socket|connect|listen|bind|WSAStartup|recvfrom|sendto)\b", imports) or \
            "serial_ws_web.c.obj" not in (obj / "build.ninja").read_text("utf8"):
        raise ValueError("Virtual UART or network-import check failed")
    cpp = work / "cpp"
    write(obj / "msvc_entry.cpp", CALLER)
    write(obj / "nbmemory.def", "LIBRARY nbmemory.dll\nEXPORTS\n" + "\n".join(EXPORTS) + "\n")
    command = ["/nologo", "/EHsc", "/std:c++20", "/Zc:__cplusplus", "/utf-8", "/MT", "/O2",
               "/permissive-", "/bigobj", "/W3", "/external:anglebrackets", "/external:W0",
               "/DTYPED_METHOD_BIND", "/DNOMINMAX", "/DWINDOWS_ENABLED", "/DTHREADS_ENABLED",
               "/DNDEBUG", "/DGDEXTENSION", "/DBF_STATIC",
               *["/I" + str(path) for path in (cpp / "include", cpp / "gen/include", ROOT, ROOT / "src", stage)],
               "/LD", "msvc_entry.cpp", str(IOS / "Pilot.cpp"),
               str(cpp / "bin/libgodot-cpp.windows.template_release.x86_64.lib"), "nbmemory.lib",
               "/link", "/INCREMENTAL:NO", "/OPT:REF", "/OPT:ICF", "/OUT:Pilot.dll"]
    write(obj / "pilot.rsp", subprocess.list2cmdline(command) + "\n")
    write(obj / "pilot.cmd", f'@call "{build.msvc()}" >nul || exit /b 1\n'
          '@lib.exe /nologo /DEF:nbmemory.def /MACHINE:X64 /OUT:nbmemory.lib || exit /b 1\n'
          '@cl.exe @pilot.rsp\n')
    build.run(["cmd.exe", "/D", "/C", "pilot.cmd"], output / "extension.log", obj)
    for name in (dll, obj / "Pilot.dll", kit / "Xcode/Kiln.pck"):
        shutil.copy2(name, host / name.name)
    print("PASS Win64 mobile firmware host", host, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--tools", type=Path, required=True)
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    paths = [p.resolve() for p in (args.tools, args.kit, args.output)]
    if any(work not in p.parents for p in paths) or any(p in paths[2].parents for p in paths[:2]):
        raise SystemExit("Keep tools, kit and a fresh output folder separate under the local work directory")
    build_host(work, *paths)
