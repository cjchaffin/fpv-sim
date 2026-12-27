"""Fetch the six pinned public trees into a disposable Apple build directory."""
from pathlib import Path
import re
import subprocess
import sys

stage = Path(sys.argv[1]).resolve(strict=True)
sdk = sys.argv[2]
root = Path(__file__).resolve().parents[2]
pins = (root / "firmware/Build-Firmware.ps1").read_text(encoding="utf8")
modules = dict(re.findall(r"'(\w+)' = '([0-9a-f]{40})'", pins))
modules["."] = re.search(r"\$pin = '([0-9a-f]{40})'", pins)[1]
if len(modules) != 6:
    raise SystemExit("Review firmware pins")


def git(folder, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(folder),
                                    *args], text=True).strip()


def fetch(folder, url, pin):
    if not re.fullmatch(r"https://github.com/[\w-]+/[\w-]+\.git", url):
        raise SystemExit("Unexpected module URL")
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise SystemExit("Need a fresh source directory")
    git(folder, "init", "-q")
    git(folder, "remote", "add", "origin", url)
    git(folder, "fetch", "--quiet", "--no-tags", "--depth=1", "origin", pin)
    git(folder, "checkout", "--quiet", "--detach", "FETCH_HEAD")
    if git(folder, "rev-parse", "HEAD") != pin:
        raise SystemExit("Wrong revision for " + folder.name)
    print(folder.name, pin, flush=True)


if sdk not in ("macosx", "iphonesimulator", "iphoneos") or root in (stage, *stage.parents):
    raise SystemExit("Use a separate stage and supported SDK")
dest = stage / (sdk + "-src")
fetch(dest, "https://github.com/hammerill/libfpv.git", modules.pop("."))
for name, pin in modules.items():
    url = git(dest, "config", "-f", ".gitmodules", "--get", f"submodule.third_party/{name}.url")
    fetch(dest / "third_party" / name, url, pin)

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
