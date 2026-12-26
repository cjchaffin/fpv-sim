"""Stage the pinned upstream Betaflight App as an ordinary, local static ZIP."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile


REMOTE = "https://github.com/betaflight/betaflight-app.git"
TAG = "2026.12.2"
REVISION = "9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a"
LICENSE_SHA256 = "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986"
BUNDLE = "Betaflight-App.zip"
ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def local_env(work):
    env = os.environ.copy()
    for var, sub in {
        "APPDATA": "roaming", "LOCALAPPDATA": "local", "USERPROFILE": "home",
        "HOME": "home", "TMP": "tmp", "TEMP": "tmp", "TMPDIR": "tmp",
        "NODE_COMPILE_CACHE": "node-cache", "npm_config_cache": "npm-cache"
    }.items():
        directory = work / sub
        directory.mkdir(parents=True, exist_ok=True)
        env[var] = str(directory)
    env.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", HUSKY="0",
               npm_config_audit="false", npm_config_fund="false",
               npm_config_update_notifier="false")
    return env


def run(cwd, env, *args, capture=False):
    return subprocess.run(list(args), cwd=cwd, env=env, check=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                          stdout=subprocess.PIPE if capture else None,
                          text=True, encoding="utf-8", errors="replace").stdout


def source_tree(work, source, env):
    # --source is always read-only. Only a checkout owned by this command can
    # be installed into. This also avoids running npm ci in a developer tree.
    tree = source.resolve() if source else work / "upstream"
    if not tree.exists() and not source:
        run(work, env, "git", "-c", "core.autocrlf=false", "clone", "--branch", TAG,
            "--depth", "1", "--single-branch", REMOTE, str(tree))
    require((tree / ".git").exists(), "A pinned Git checkout is required")
    revision = run(tree, env, "git", "rev-parse", "HEAD", capture=True).strip()
    require(revision == REVISION, "Unexpected Betaflight App commit")
    require(not run(tree, env, "git", "status", "--porcelain", "--untracked-files=no",
                    capture=True).strip(), "Tracked upstream changes detected")
    package = json.loads((tree / "package.json").read_text(encoding="utf-8"))
    require(package["version"] == TAG and package["name"] == "betaflight-app", "Wrong release")
    require(sha256(tree / "LICENSE") == LICENSE_SHA256, "Unexpected upstream license bytes")
    if not (tree / "src/dist/index.html").is_file():
        require(source is None, "Read-only source needs an existing src/dist build")
        node = shutil.which("node")
        require(node, "Install a compatible Node.js and npm before building")
        npm_cli = Path(node).parent / "node_modules/npm/bin/npm-cli.js"
        npm = [node, str(npm_cli)] if npm_cli.is_file() else ["npm"]
        print("Upstream engines", package["engines"], flush=True)
        run(tree, env, node, "--version")
        run(tree, env, *npm, "--version")
        run(tree, env, *npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund")
        run(tree, env, *npm, "run", "build")
    return tree


def members(tree):
    dist = tree / "src/dist"
    require(not dist.is_symlink(), "Expected a regular static distribution")
    files = {"LICENSE": tree / "LICENSE"}
    for path in dist.rglob("*"):
        require(not path.is_symlink() and dist.resolve() in path.resolve().parents,
                "Links outside the static distribution are unsupported")
        if not path.is_file():
            continue
        name = path.relative_to(dist).as_posix()
        require(name not in files and re.fullmatch(r"[A-Za-z0-9_./-]+", name)
                and all(not part.startswith(".") for part in name.split("/")),
                f"Unsupported member name {name}")
        require(0 < path.stat().st_size <= 4*1024*1024, f"Unexpected size {name}")
        files[name] = path
    require(len(files) <= 1024 and sum(f.stat().st_size for f in files.values()) <= 64*1024*1024,
            "Distribution exceeds the local server limits")
    index = files["index.html"].read_text(encoding="utf-8")
    assets = re.findall(r'(?:src|href)="\./([^"]+)"', index)
    require(assets and all(name in files for name in assets), "Incomplete index assets")
    main = next((files[p] for p in assets if p.startswith("assets/main-") and p.endswith(".js")), None)
    require(main, "No browser entry module")
    module = main.read_text(encoding="utf-8")
    require(TAG in module and REVISION[:7] in module, "Browser build identifies another release")
    return files


def package(tree, work, target):
    require(target.is_absolute() and target.suffix.lower() == ".zip", "Use an absolute ZIP output")
    require(ROOT not in target.resolve().parents and tree not in target.resolve().parents,
            "Stage archives outside the project and source checkout")
    files = members(tree)
    with tempfile.TemporaryDirectory(prefix="pack-", dir=work) as temp:
        built = Path(temp) / BUNDLE
        with zipfile.ZipFile(built, "x") as z:
            z.comment = f"Betaflight App {TAG} | {REVISION} | {REMOTE}".encode("ascii")
            for name, path in sorted(files.items()):
                item = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                item.create_system = 3
                item.external_attr = 0o100644 << 16
                z.writestr(item, path.read_bytes(), zipfile.ZIP_DEFLATED, compresslevel=6)
        with zipfile.ZipFile(built) as z:
            require(z.testzip() is None, "Archive integrity check failed")
        digest = sha256(built)
        if target.exists():
            require(target.is_file() and sha256(target) == digest,
                    "Another archive already exists. Choose a fresh output path.")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            built.rename(target)
        print(f"{target} | {len(files)} members | {target.stat().st_size} bytes | SHA-256 {digest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path, help="Dedicated absolute local scratch folder")
    parser.add_argument("--source", type=Path, help="Optional read-only pinned checkout with src/dist")
    parser.add_argument("--output", type=Path, help=f"Absolute output, defaults to --work/{BUNDLE}")
    args = parser.parse_args()
    work = args.work.resolve()
    require(args.work.is_absolute() and work != ROOT and ROOT not in work.parents,
            "Supply an absolute local scratch folder outside the project")
    tree = source_tree(work, args.source, local_env(work))
    package(tree, work, args.output or work / BUNDLE)


if __name__ == "__main__":
    main()
