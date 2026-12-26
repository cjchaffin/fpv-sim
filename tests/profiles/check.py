"""Exercise only native helper children and fresh, private fixture directories."""
from contextlib import ExitStack
import argparse
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT = 15


class Child:
    """The only process handles that this test may terminate are its own fixtures."""

    def __init__(self, helper, mode, *folders):
        self.proc = subprocess.Popen(
            [str(helper), mode, *map(str, folders)], cwd=helper.parent,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", creationflags=subprocess.CREATE_NO_WINDOW)
        self.lines = queue.Queue()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        for line in self.proc.stdout:
            self.lines.put(line.strip())
        self.lines.put("EOF")

    def read(self):
        return self.lines.get(timeout=TIMEOUT)

    def tell(self, command):
        self.proc.stdin.write(command + "\n")
        self.proc.stdin.flush()

    def exit(self, expected):
        code = self.proc.wait(timeout=TIMEOUT)
        if code != expected:
            raise RuntimeError(f"fixture exit {code}, expected {expected}")

    def crash(self):
        if self.proc.poll() is not None:
            raise RuntimeError("holder unexpectedly exited")
        self.proc.kill()
        if self.proc.wait(timeout=TIMEOUT) == 0:
            raise RuntimeError("expected abnormal fixture exit")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=TIMEOUT)
        self.reader.join(timeout=TIMEOUT)
        self.proc.stdin.close()
        self.proc.stdout.close()


def require(value, what):
    if not value:
        raise RuntimeError(what)


def probe(helper, folder, expected):
    with Child(helper, "probe", folder) as p:
        result = p.read()
        code = {"ACQUIRED": 0, "BUSY": 10, "MISSING": 11, "UNAVAILABLE": 12}[expected]
        require(result.split(" ", 1)[0] == expected, f"expected {expected}, saw {result}")
        if code:
            require(len(result.split(" ")) > 4 and str(folder) not in result, "diagnostic quality")
        p.exit(code)


def snapshot(folder):
    # Check contents and last-write times, including debris from interrupted saves.
    return {p.relative_to(folder): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
            for p in [folder, *folder.rglob("*")]}


def race(first, second, root, aliases, force):
    with ExitStack() as stack:
        clients = [stack.enter_context(Child(first if i % 2 else second, "race",
                                             aliases[i % len(aliases)])) for i in range(12)]
        for p in clients:
            require(p.read() == "READY", "race barrier")
        for p in clients:
            p.tell("claim")
        won = []
        for p in clients:
            result = p.read()
            if result == "ACQUIRED":
                won.append(p)
            else:
                require(result.startswith("BUSY "), "unexpected race status " + result)
                p.exit(10)
        require(len(won) == 1, f"expected a single owner, saw {len(won)}")
        probe(second, root, "BUSY")
        if force:
            won[0].crash()
        else:
            won[0].tell("release")
            won[0].exit(0)
        probe(first, root, "ACQUIRED")


def startup(run, engine, helper):
    """Verify the engine creates user:// before even a fresh SceneTree starts."""
    folder = run / "first-run"
    folder.mkdir()
    (folder / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Synthetic Profile Guard"\n'
        'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="KilnFPV"\n',
        encoding="utf-8")
    (folder / "first.gd").write_text(
        '''extends SceneTree
func _initialize():
    var expected = OS.get_environment("APPDATA").replace("\\\\", "/") + "/KilnFPV"
    if OS.get_user_data_dir().replace("\\\\", "/") != expected:
        quit(3)
        return
    if ProjectSettings.globalize_path("user://").trim_suffix("/") != expected:
        quit(4)
        return
    quit(0 if DirAccess.dir_exists_absolute(expected) else 5)
''', encoding="utf-8")
    for n, name in enumerate(("roaming", "missing", "Données 航空")):
        roaming = folder / name
        local = folder / f"local-{n}"
        local.mkdir()
        if name != "missing":
            roaming.mkdir()
        profile = roaming / "KilnFPV"
        require(not profile.exists(), "unexpected pre-existing folder")
        env = dict(os.environ, APPDATA=str(roaming), LOCALAPPDATA=str(local),
                   USERPROFILE=str(folder), TEMP=str(folder), TMP=str(folder))
        subprocess.run([engine, "--headless", "--path", folder, "--log-file", folder / f"run-{n}.log",
                        "--script", "res://first.gd"], cwd=folder, env=env, timeout=45, check=True,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        probe(helper, profile, "ACQUIRED")
    print("Fresh headless user directories passed for empty, absent and Unicode APPDATA.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--helper", required=True, type=Path)
    parser.add_argument("--peer", type=Path, help="Optional build of the same helper from another toolchain")
    parser.add_argument("--godot", type=Path, help="Optional Godot console binary for first-run checks")
    parser.add_argument("--scratch", required=True, type=Path)
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    if os.name != "nt" or not args.scratch.is_absolute() or scratch.is_relative_to(ROOT):
        parser.error("Run on Windows with an absolute local scratch path outside the project.")
    scratch.mkdir(exist_ok=True, parents=True)
    run = Path(tempfile.mkdtemp(prefix="ownership-", dir=scratch))
    a = args.helper.resolve(strict=True)
    b = args.peer.resolve(strict=True) if args.peer else a
    root = run / "Mécanique 航空 🚁" / "KilnFPV"
    other = run / "Separate account" / "KilnFPV"
    controller = root / "aircraft" / "k5"
    controller.mkdir(parents=True)
    other.mkdir(parents=True)
    primary = root / "hangar-v1.json"
    for suffix in ("", ".new", ".bak", ".bak.new", ".recovery-123-1"):
        (root / (primary.name + suffix)).write_bytes(b"synthetic profile " + suffix.encode())
    for name, count in (("controller.eeprom", 32768), ("analog.osd", 172), ("hd.osd", 172)):
        (controller / name).write_bytes(bytes([count % 251]) * count)
    aliases = [str(root), root.as_posix() + "/", str(root.with_name("KILNfpv")),
               str(root) + "\\.", str(root / "aircraft" / ".."), "\\\\?\\" + str(root)]
    before = snapshot(run)
    for helper in (a, b):
        probe(helper, root / "missing", "MISSING")
        probe(helper, primary, "UNAVAILABLE")
        with Child(helper, "local", root, other) as p:
            require(p.read() == "SAME_PROCESS_OK", "same process, duplicate or invalid path")
            p.exit(0)
    print("Same-thread claims, Unicode, invalid and missing folders, 1024 denials without leaks per helper passed.")
    for owner, contender in ((a, b), (b, a)):
        with Child(owner, "hold", root) as p:
            require(p.read() == "ACQUIRED", "holder")
            for alias in aliases:
                probe(contender, alias, "BUSY")
            probe(contender, other, "ACQUIRED")
            p.tell("release")
            p.exit(0)
        probe(contender, root, "ACQUIRED")
    print("Two cross-process rounds, six spellings, distinct roots and normal release passed.")
    for attempt in range(4):
        race(a, b, root, aliases, force=attempt % 2 == 1)
    require(snapshot(run) == before, "fixture contents or write times changed during arbitration")
    print("Four 12-way races, two forced exits, immediate reacquisition and untouched saves passed.")
    # The directory handle must permit ordinary atomic replacement of child files.
    with Child(a, "hold", root) as p:
        require(p.read() == "ACQUIRED", "owner before child write")
        for path in (primary, controller / "controller.eeprom", controller / "hd.osd"):
            pending = path.with_name(path.name + ".fixture")
            pending.write_bytes(b"synthetic replacement")
            pending.replace(path)
            require(path.read_bytes() == b"synthetic replacement", "child replacement")
        check = snapshot(run)
        probe(b, root, "BUSY")
        require(snapshot(run) == check, "rejected launch touched updates")
        p.tell("release")
        p.exit(0)
    if args.godot:
        startup(run, args.godot.resolve(strict=True), a)
    print("PROFILE LOCK PASS | child replacement and denial after save passed")


if __name__ == "__main__":
    main()
