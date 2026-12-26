"""Run the controller and aircraft checks in fresh headless Godot projects."""
import argparse
import base64
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
ENGINE = "Godot_v4.8-stable_win64"
CATALOG = ("catalog/Catalog.gd", "catalog/PartsData.gd")
MATCH = CATALOG + ("aircraft/Match.gd",)
HANGAR = MATCH + ("Profiles.gd", "aircraft/ModesView.gd", "catalog/Kit.gd", "catalog/Fleet.gd")
FONTS = ("fonts/Barlow-Medium.ttf", "fonts/Barlow-SemiBold.ttf", "fonts/IBMPlexMono-Medium.ttf")
DLLS = ("kiln.dll", "bf_flight.dll")
# Some successful summaries end in "0 failed". Godot can also exit zero
# after a script error, including one that occurs after the summary.
ERROR = re.compile(r"ERROR:|(?:^|[ _])FAIL(?:ED)?\b|ObjectDB.*leaked|resources still in use")


@dataclass(frozen=True)
class Fixture:
    script: str
    files: tuple[str, ...]
    marker: str
    profile: str = "PanelFixture"
    guard: str = ""
    native: bool = False


# Only the fixtures using KilnCore get an extension and a controller DLL.
# Each marker captures the number of assertions. Require explicit success,
# including the model flag and the zero-failure variants used by the views.
CASES = {
    "setup": Fixture("pilot/SetupViewCheck.gd",
                     ("aircraft/SetupView.gd", "Studio.gd", "aircraft/Quad.gd", "aircraft/BenchGeometry.gd"),
                     r"SETUP_VIEW PASS (\d+) checks, model=true"),
    "gain": Fixture("flight/GainEditorCheck.gd", CATALOG + ("aircraft/GainEditor.gd",),
                    r"GAIN_EDITOR (\d+) checks, PASS", "GainFixture", "KILN_GAIN_ROOT", True),
    "receiver": Fixture("radio/ReceiverViewCheck.gd", FONTS + ("aircraft/ReceiverView.gd",),
                        r"RECEIVER_VIEW (\d+) checks, 0 failures"),
    "modes": Fixture("flight/ModesViewCheck.gd", FONTS + ("aircraft/ModesView.gd",),
                     r"MODES_VIEW (\d+) checks, 0 failures"),
    "motors": Fixture("flight/MotorViewCheck.gd", ("aircraft/MotorView.gd",),
                      r"MOTOR_VIEW PASS (\d+) checks, 0 failed"),
    "osd": Fixture("flight/OsdEditorCheck.gd", FONTS + ("aircraft/OsdEditor.gd",),
                   r"OSD_EDITOR checks=(\d+) failed=0"),
    "battery": Fixture("flight/PowerViewCheck.gd", MATCH + ("aircraft/PowerView.gd",),
                       r"POWER_VIEW (\d+) checks, PASS", "PowerFixture", "KILN_POWER_ROOT", True),
    "sticks": Fixture("flight/StickMenuCheck.gd", FONTS + ("aircraft/StickMenu.gd",),
                      r"STICK_MENU (\d+) checks, PASS", "StickMenuFixture", "KILN_STICK_ROOT", True),
    "presets": Fixture("flight/PresetsCheck.gd", HANGAR + ("aircraft/Presets.gd",),
                       r"PRESETS (\d+) checks, PASS", "PresetFixture", "KILN_PRESET_ROOT", True),
    "match": Fixture("pilot/MatchViewCheck.gd", MATCH + ("MatchView.gd",),
                     r"MATCH_VIEW PASS (\d+) checks, 0 failed"),
    "profiles": Fixture("profiles/Matching.gd", HANGAR,
                        r"MATCH {phase} PASS (\d+) checks, 0 failed", "MatchFixture", "KILN_MATCH_ROOT"),
    "kits": Fixture("catalog/KitCheck.gd", CATALOG + ("catalog/Kit.gd", "aircraft/BuildEdit.gd"),
                    r"KIT PASS (\d+) checks, 0 failures"),
    "catalog": Fixture("catalog/catalog_checks.gd", CATALOG,
                       r"CATALOG PASS checks=(\d+) failed=0", "CatalogFixture", native=True),
    "expansion": Fixture("catalog/Expansion.gd", HANGAR + (
                         "Studio.gd", "aircraft/Quad.gd", "aircraft/BenchGeometry.gd"),
                         r"EXPANSION PASS checks=(\d+) failed=0 geometry=true studio=true host=true",
                         "ComponentFixture", "KILN_COMPONENT_ROOT", True),
    "flight": Fixture("flight/FlightModesCheck.gd", HANGAR,
                      r"FLIGHT_MODES PASS checks=(\d+) failures=0 resets=[1-9]\d* ticks=[1-9]\d* max_switch_ms=\d+",
                      "KilnFlightModes", "KILN_MODES_ROOT", True),
}


def source(root, relative):
    path = root / relative
    if not path.is_file() or path.resolve(strict=True) != path:
        raise ValueError(f"Missing or redirected file: {relative}")
    return path


def copy(root, relative, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source(root, relative), dest)


def runtime(work, run, native):
    engine = run / "engine"
    for suffix in (".exe", "_console.exe"):
        name = ENGINE + suffix
        copy(work, "engine/" + name, engine / name)
    (engine / "_sc_").touch()
    if native:
        # Freeze a single pair before starting any tests. Print the actual
        # hashes so comparisons with a release record are possible.
        for name in DLLS:
            path = run / "bin" / name
            copy(work, "sim-bf/bin/" + name, path)
            print(name, hashlib.sha256(path.read_bytes()).hexdigest())
    return engine / (ENGINE + "_console.exe")


def studio_font(project):
    # The geometry script preloads a FontFile. Wrap the unmodified font
    # bytes as a Godot resource so no editor or asset import is required.
    name = "fonts/BarlowCondensed-Bold.ttf"
    font = source(ROOT / "game", name)
    data = base64.b64encode(font.read_bytes()).decode("ascii")
    (project / "studio.tres").write_text(
        '[gd_resource type="FontFile" format=4]\n[resource]\n'
        f'data = PackedByteArray("{data}")\n', encoding="ascii")
    (project / "fonts").mkdir()
    (project / (name + ".remap")).write_text('[remap]\npath="res://studio.tres"\n', encoding="ascii")


def stage(run, name, fixture):
    base = run / name
    base.mkdir()
    project = base / "game"
    project.mkdir()
    copy(ROOT / "tests", fixture.script, project / Path(fixture.script).name)
    for file in fixture.files:
        copy(ROOT / "game", file, project / file)
    if name in {"setup", "expansion"}:
        studio_font(project)
    if fixture.native:
        copy(ROOT / "game", "kiln.gdextension", project / "kiln.gdextension")
        for lib in DLLS:
            copy(run / "bin", lib, project / "bin" / lib)
        (project / ".godot").mkdir()
        (project / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
    (project / "project.godot").write_text(
        f'config_version=5\n[application]\nconfig/name="{fixture.profile}"\n'
        f'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="{fixture.profile}"\n',
        encoding="ascii")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("KILN_", "GODOT_"))}
    env["PATH"] = os.environ["SystemRoot"] + r"\System32;" + os.environ["SystemRoot"]
    for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "USERPROFILE", "HOME",
                "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
        (base / key).mkdir()
        env[key] = str(base / key)
    if fixture.guard:
        env[fixture.guard] = str(base / "APPDATA" / fixture.profile)
    return project, env


def exercise(engine, run, name):
    fixture = CASES[name]
    project, env = stage(run, name, fixture)
    total = 0
    # Two separate processes intentionally share this fixture's new profile.
    for phase in (("save", "read") if name == "profiles" else ("check",)):
        if name == "profiles":
            env["KILN_MATCH_PHASE"] = phase
        log = project.parent / (phase + ".log")
        cmd = [engine, "--headless", "--audio-driver", "Dummy", "--path", project,
               "--log-file", project.parent / (phase + "-engine.log"), "--quit-after", "120",
               "--script", "res://" + Path(fixture.script).name]
        if name == "sticks":
            cmd.extend(["--", "--native"])
        if name == "catalog":
            cmd.extend(["--", "--integrated"])
        try:
            proc = subprocess.run(cmd, cwd=project, env=env, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, timeout=120, creationflags=subprocess.CREATE_NO_WINDOW)
        except subprocess.TimeoutExpired as exc:
            log.write_bytes(exc.stdout or b"")
            raise ValueError(f"{phase} timed out after 120 seconds") from exc
        log.write_bytes(proc.stdout)
        output = proc.stdout.decode("utf8", "replace")
        results = [m for line in output.splitlines()
                   if (m := re.fullmatch(fixture.marker.format(phase=phase), line.strip()))]
        diagnostic = next((line.strip() for line in output.splitlines() if ERROR.search(line)), "")
        if proc.returncode or diagnostic:
            raise ValueError(f"{name}/{log.name} exit {proc.returncode} {diagnostic}".strip())
        if len(results) != 1 or int(results[0][1]) < 1:
            raise ValueError(f"{name}/{log.name} expected one complete success report")
        if fixture.native:
            images = (project.parent / "APPDATA" / fixture.profile).rglob("controller.eeprom")
            if not any(p.is_file() and p.stat().st_size for p in images):
                raise ValueError("Missing virtual controller image after native test")
        print(f"{name:<9} {results[0][0]}", flush=True)
        total += int(results[0][1])
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, nargs="?", help="Absolute local work folder outside the checkout")
    parser.add_argument("--list", action="store_true", help="List fixtures without running Godot")
    parser.add_argument("--only", action="append", choices=CASES, help="Run one fixture, repeat for a subset")
    args = parser.parse_args()
    if args.list:
        for key, fixture in CASES.items():
            print(f"{key:<9} tests/{fixture.script}")
        return 0
    work = args.work
    if os.name != "nt" or not work or not work.is_absolute() or work.name != "work" or not work.is_dir() \
            or str(work).startswith("\\\\") or work.resolve() != work or work.is_relative_to(ROOT):
        parser.error("Choose an absolute, local Windows work folder outside the checkout")
    selected = list(dict.fromkeys(args.only or CASES))
    run = Path(tempfile.mkdtemp(prefix="panels-", dir=work))
    print("Panel logs", run, flush=True)
    engine = runtime(work, run, any(CASES[name].native for name in selected))
    failed = []
    checks = 0
    for name in selected:
        try:
            checks += exercise(engine, run, name)
        except (OSError, ValueError) as exc:
            print(f"{name:<9} FAIL {exc}", flush=True)
            failed.append(name)
    if failed:
        print("PANELS FAIL |", ", ".join(failed))
        return 1
    print(f"PANELS PASS | {len(selected)} fixtures, {checks} checks")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(f"PANELS FAIL | {error}")
