"""Exercise the real flight pages and native controllers with two synthetic radios.

Run after tools/build.py WORK --firmware --world. No test hooks or test data
are compiled into the shipping game. All edits affect fresh scratch copies.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build import checksum, msvc, run, sync


def edit(file, *changes):
    text = file.read_text(encoding="utf8")
    for old, new, expected in changes:
        if text.count(old) != expected:
            raise ValueError(f"{file.name} changed. Check fixture insertion at {old!r}.")
        text = text.replace(old, new)
    file.write_text(text, encoding="utf8")


def prepare_game(work, scratch, game):
    # Keep the engine's imported fonts, textures and extension list. Overlay the
    # current scripts so reruns after UI or selection changes exercise that code.
    # Imported assets and the native extension list are needed at runtime.
    # Editor-only per-asset folding paths can exceed MAX_PATH in this copy.
    shutil.copytree(work / "sim-bf", game,
                    ignore=lambda path, _: {"editor", "shader_cache"}
                    if Path(path).name == ".godot" else set())
    sync(ROOT / "game", game)
    shutil.copy2(HERE / "Integration.gd", game)
    edit(game / "project.godot", ('custom_user_dir_name="KilnFPV"',
                                  'custom_user_dir_name="RadioQAFixture"', 1))
    # Headless startup normally skips user data and stops after checking
    # the site. Restore the fixture pilot before selecting the map, then
    # continue into the menus with placeholder lighting and no meshes.
    edit(game / "Main.gd",
         ('if scene_view and "--shots" not in args and "--models" not in args:',
          'if "--shots" not in args and "--models" not in args:', 1),
         ("if not scene_view:", "if false:", 1),
         ("\tapply_display()\n\trefresh_radio()",
          "\tsite.sun=DirectionalLight3D.new()\n\tadd_child(site.sun)\n"
          "\tsite.env=Environment.new()\n\tsite.env.sky=Sky.new()\n\tapply_display()\n\trefresh_radio()", 1))
    for name in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        path = scratch / name
        path.mkdir()
        os.environ[name] = str(path)
    os.environ["KILN_RADIO_ROOT"] = str(scratch / "APPDATA/RadioQAFixture")
    os.environ.pop("KILN_SHOTS", None)


def build_test_core(work, scratch, game):
    radio = scratch / "radio"
    radio.mkdir()
    shutil.copy2(ROOT / "src/Kiln.cpp", scratch)
    for file in ("Input.hpp", "Receiver.hpp", "Radio.hpp", "WindowsInput.hpp"):
        shutil.copy2(ROOT / "src/radio" / file, radio)
    shutil.copy2(HERE / "MockWinMM.hpp", radio)
    edit(radio / "WindowsInput.hpp",
         ("namespace fpv::radio {", 'namespace fpv::radio {\n#include "MockWinMM.hpp"', 1),
         ("joyGetNumDevs(", "fixtures::num(", 1),
         ("joyGetDevCapsW(", "fixtures::caps(", 2),
         ("joyGetPosEx(", "fixtures::pos(", 1),
         ("sample.timestamp = now();", "sample.timestamp = fixtures::tick();", 2),
         ("IsWindow(", "fixtures::isWindow(", 1))
    # A fixture packet changes the sampled OS state without resetting the
    # flight interlock. The next poll still follows the production read path.
    edit(scratch / "Kiln.cpp",
         ('if(action=="scan")ok=radio.refresh',
          'if(action=="fixture"){fpv::radio::fixtures::update(int(value),raw_text(detail));'
          'action="";}if(action=="scan")ok=radio.refresh', 1))
    cpp = work / "cpp"
    lib = cpp / "bin/libgodot-cpp.windows.template_release.x86_64.lib"
    firmware = work / "firmware/b"
    shutil.copy2(firmware / "bf_flight.dll", game / "bin")
    includes = [cpp / "include", cpp / "gen/include", ROOT / "src", ROOT / "firmware"]
    flags = ("/nologo /EHsc /std:c++17 /Zc:__cplusplus /utf-8 /MT /O2 /permissive- "
             "/bigobj /W3 /external:anglebrackets /external:W0 /DTYPED_METHOD_BIND "
             "/DNOMINMAX /DWINDOWS_ENABLED /DTHREADS_ENABLED /DNDEBUG /DGDEXTENSION "
             "/DKILN_BF /LD").split()
    flags += ["/DKILN_BF_SHA256=" + checksum(game / "bin/bf_flight.dll")]
    args = flags + ["/I" + str(d) for d in includes] + [
        "Kiln.cpp", str(lib), "/link",
        "/INCREMENTAL:NO", "/OPT:REF", "/OPT:ICF", "/OUT:" + str(game / "bin/kiln.dll")]
    (scratch / "build.rsp").write_text(subprocess.list2cmdline(args) + "\n", encoding="utf8")
    (scratch / "build.cmd").write_text(
        f'@call "{msvc()}" >nul || exit /b 1\n@cl @build.rsp\n', encoding="utf8")
    run(["cmd.exe", "/D", "/C", "build.cmd"], scratch / "build.log", scratch)
    # The source overlay may add or update UI textures since the last build.
    # A portable editor keeps its cache beside the executable. Give the import
    # step its own binaries so it never shares editor state with the lead build.
    editor = scratch / "editor"
    editor.mkdir()
    for suffix in ("", "_console"):
        shutil.copy2(work / f"engine/Godot_v4.8-stable_win64{suffix}.exe", editor)
    (editor / "_sc_").touch()
    exe = editor / "Godot_v4.8-stable_win64_console.exe"
    run([exe, "--headless", "--path", game, "--import"], scratch / "import.log", scratch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    work = parser.parse_args().work
    if not work.is_absolute() or work.name != "work" or ROOT in work.resolve().parents:
        parser.error("Pass the absolute local thread work directory.")
    work = work.resolve()
    if not (work / "sim-bf/Northbank.site").is_file():
        parser.error("Prepare the imported firmware game with tools/build.py first.")
    (work / "radio").mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="qa-", dir=work / "radio"))
    game = scratch / "g"
    print("Isolated test build", scratch, flush=True)
    prepare_game(work, scratch, game)
    build_test_core(work, scratch, game)
    exe = scratch / "editor/Godot_v4.8-stable_win64_console.exe"
    out = run([exe, "--headless", "--path", game, "--script", "res://Integration.gd",
               "--quit-after", "240"], scratch / "test.log", scratch)
    print(out, end="")
    if "QA_RESULT " not in out or "QA_FAIL " in out or "defects []" not in out:
        raise SystemExit("The radio integration suite did not finish cleanly.")


if __name__ == "__main__":
    main()
