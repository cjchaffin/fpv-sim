"""Make offline source packs from the seven public, depth-one Apple build inputs.

Use the stage created by prepare.py, stage_core.py (iphoneos), and pinned.py
(cpp) before CMake or SCons. Only pinned objects are packed. Neither the
modified libfpv CMakeLists.txt nor any other worktree files are imported.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess

from kit.verify import require, sha

ROOT = Path(__file__).resolve().parents[2]


def git(folder, *args, **kwargs):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(folder), *args],
                          check=True, **kwargs)


def read(folder, *args):
    return git(folder, *args, stdout=subprocess.PIPE, text=True).stdout.strip()


def trees(stage):
    core = stage / "iphoneos-src"
    core_pin = (ROOT/"firmware/Build-Firmware.ps1").read_text(encoding="utf8")
    extension = (ROOT/"tests/ios/extension.sh").read_text(encoding="utf8")
    cpp = re.search(r"(https://github.com/godotengine/godot-cpp\.git) ([0-9a-f]{40})",extension)
    yield "godot-cpp", stage / "cpp", cpp[1], cpp[2]
    head = re.search(r"\$pin = '([0-9a-f]{40})'",core_pin)[1]
    yield "libfpv", core, "https://github.com/hammerill/libfpv.git", head
    for name, rev in re.findall(r"'(\w+)' = '([0-9a-f]{40})'",core_pin):
        url = read(core, "config", "--blob", head+":.gitmodules", "--get", f"submodule.third_party/{name}.url")
        yield name, core / "third_party" / name, url, rev


def collect(stage, out):
    require(ROOT not in (out, *out.parents), "Keep generated inputs outside the checkout")
    entries = []
    out.mkdir(parents=True)
    for name, path, url, rev in trees(stage):
        require(re.fullmatch(r"https://github.com/[\w-]+/[\w-]+\.git",url), "Unexpected module URL")
        require(read(path, "rev-parse", "HEAD") == rev and
                read(path, "rev-list", "--count", rev) == "1", "Expected shallow pinned input " + name)
        archive = out / (rev+".pack")
        with archive.open("xb") as stream:
            git(path, "pack-objects", "--threads=1", "--no-reuse-delta", "--revs", "--stdout",
                input=(rev+"\n").encode("ascii"),stdout=stream)
        entries.append(dict(name=name, revision=rev, url=url, size=archive.stat().st_size, sha256=sha(archive)))
        print(name, rev, flush=True)
    require(len(entries)==7,"Unexpected module count")
    (out/"sources.json").write_bytes((json.dumps(entries,indent=2)+"\n").encode("ascii"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    collect(args.stage.resolve(strict=True),args.out.resolve())
