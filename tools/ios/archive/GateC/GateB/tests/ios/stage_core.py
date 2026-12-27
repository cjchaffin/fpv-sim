"""Prepare a disposable offline libfpv copy. Never edit the source checkout."""
from pathlib import Path
import re
import subprocess
import sys

stage, source = [Path(arg).resolve(strict=True) for arg in sys.argv[1:3]]
sdk = sys.argv[3]
if sdk not in ("macosx", "iphonesimulator") or source in (stage, *stage.parents):
    raise SystemExit("Use a separate stage and supported SDK")
root = Path(__file__).resolve().parents[2]
pins = (root / "firmware/Build-Firmware.ps1").read_text(encoding="utf8")
modules = dict(re.findall(r"'(\w+)' = '([0-9a-f]{40})'", pins))
modules["."] = re.search(r"\$pin = '([0-9a-f]{40})'", pins)[1]
if len(modules) != 6:
    raise SystemExit("Review firmware pins")


def git(folder, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(folder),
                                    *args], text=True).strip()


def clone_pin(src, dest, pin):
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(["git", "clone", "--local", "--no-hardlinks", "--quiet",
                           str(src), str(dest)])
    subprocess.check_call(["git", "-C", str(dest), "checkout", "--detach", "--quiet", pin])
    if git(dest, "rev-parse", "HEAD") != pin or git(dest, "status", "--porcelain",
                                                    "--untracked-files=no"):
        raise SystemExit("Disposable clone is not the pinned revision: " + str(dest))


for name, pin in modules.items():
    folder = source if name == "." else source / "third_party" / name
    if not (folder / ".git").exists():
        raise SystemExit("Missing pinned Git checkout: " + name)
    if git(folder, "rev-parse", "HEAD") != pin or git(folder, "status", "--porcelain",
                                                       "--untracked-files=no"):
        raise SystemExit("Missing, modified or wrong revision: " + name)
    print(name, pin)

dest = stage / (sdk + "-src")
# Independent local clones keep Git metadata so upstream can apply its patches.
clone_pin(source, dest, modules["."])
for name, pin in modules.items():
    if name == ".":
        continue
    clone_pin(source / "third_party" / name, dest / "third_party" / name, pin)

cmake = dest / "CMakeLists.txt"
text = cmake.read_text(encoding="utf8")
needle = "set(LIBFPV_STATIC_BUILD OFF)\n"
insert = needle + (
    "# Kiln Apple offline host: reuse the socket-free UART backend and skip\n"
    "# libwebsockets. The static-library layout itself is unused; kiln_archive\n"
    "# links simitl_core and kiln_config only.\n"
    "if(APPLE)\n"
    "  set(LIBFPV_STATIC_BUILD ON)\n"
    "endif()\n"
)
if needle not in text:
    raise SystemExit("Unexpected libfpv CMakeLists.txt")
cmake.write_text(text.replace(needle, insert, 1), encoding="utf8")
with cmake.open("a") as f:
    f.write('\ninclude("' + Path(__file__).with_name("core.cmake").resolve().as_posix() + '")\n')
print(dest)
