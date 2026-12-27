"""Materialize pinned public sources. Mac kits can be entirely disconnected."""
import os
from pathlib import Path
import re
import subprocess
import sys


def git(folder, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(folder),
                                    *args], text=True).strip()


def fetch(folder, url, pin):
    if not re.fullmatch(r"https://github.com/[\w-]+/[\w-]+\.git", url) or not re.fullmatch("[0-9a-f]{40}", pin):
        raise SystemExit("Unexpected module URL or revision")
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise SystemExit("Need a fresh source directory")
    git(folder, "init", "-q")
    git(folder, "config", "core.autocrlf", "false")
    git(folder, "config", "core.longpaths", "true")
    archive = os.environ.get("KILN_SOURCE_PACKS")
    if archive:
        # Input is a depth-1 object pack with a complete tree and NO
        # repository configuration, worktree, refs, credentials or hooks.
        with (Path(archive) / (pin + ".pack")).open("rb") as stream:
            subprocess.run(["git", "-C", str(folder), "index-pack", "--stdin"],
                           stdin=stream, stdout=subprocess.DEVNULL, check=True)
        (folder / ".git" / "shallow").write_bytes((pin + "\n").encode("ascii"))
    else:
        git(folder, "fetch", "--quiet", "--no-tags", "--depth=1", url, pin)
    git(folder, "checkout", "--quiet", "--detach", pin)
    if git(folder, "rev-parse", "HEAD") != pin:
        raise SystemExit("Wrong revision for " + folder.name)
    print(folder.name, pin, flush=True)


if __name__ == "__main__":
    fetch(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
