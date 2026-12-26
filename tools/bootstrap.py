"""Prepare Kiln's portable Windows dependencies outside the source tree."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.request import Request, urlopen
import zipfile


ROOT = Path(__file__).resolve().parents[1]
GODOT = "https://github.com/godotengine/godot/releases/download/4.8-stable/"
EDITOR = "Godot_v4.8-stable_win64"
CPP_REPO = "https://github.com/godotengine/godot-cpp.git"
CPP = "7d69bf214ce5f4bd2a75ce9047f606bdd536e679"  # 10.0.1-stable
WHEEL = "scons-4.10.1-py3-none-any.whl"
SCONS = "bd9d1c52f908d874eba92a8c0c0a8dcf2ed9f3b88ab956d0fce1da479c4e7126"
APP = "9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a"
APP_ZIP = "Betaflight-App.zip"
APP_RELEASE = "1a195c4cd198af3a50afb1fbe86d3aac9f713351256543dbdf65b55c486e1c6f"
APP_LICENSE = "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986"
# Pinned release lengths allow bounded ranges without an initial HEAD request.
# The immutable archive digests below remain the acceptance criterion.
LENGTHS = {
    "editor.zip": 70001334, "templates.tpz": 1351038273,
    "cmake-3.31.10-windows-x86_64.zip": 46660154,
    "x86_64-16.2.0-release-posix-seh-ucrt-rt_v14-rev1.7z": 107890935,
    "ninja-win.zip": 291570,
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    with path.open("rb") as f:
        h = sha256()
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def verify(path, expected):
    require(path.is_file() and digest(path) == expected.lower(), f"SHA-256 mismatch: {path}")


def long_path(path):
    # npm's content-addressed cache uses 124-character filenames. A thread directory
    # can put them over MAX_PATH on Windows even when the engine itself fits.
    path = str(path.resolve())
    if os.name != "nt" or path.startswith("\\\\?\\"):
        return path
    return "\\\\?\\UNC\\" + path[2:] if path.startswith("\\\\") else "\\\\?\\" + path


def isolate(work):
    os.chdir(work)
    for key, subdir in {
        "TEMP": "temp", "TMP": "temp", "TMPDIR": "temp", "PYTHONPYCACHEPREFIX": "pycache",
        "PIP_CACHE_DIR": "pip", "APPDATA": "test/roaming", "LOCALAPPDATA": "test/local",
        "HOME": "test/home", "USERPROFILE": "test/home", "XDG_CACHE_HOME": "test/cache",
        "NODE_COMPILE_CACHE": "test/node-cache",
    }.items():
        value = work / subdir
        value.mkdir(parents=True, exist_ok=True)
        os.environ[key] = str(value)
    os.environ.pop("PYTHONPATH", None)
    os.environ.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
                      GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
                      GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="2",
                      GIT_CONFIG_KEY_0="core.autocrlf", GIT_CONFIG_VALUE_0="false",
                      GIT_CONFIG_KEY_1="core.longpaths", GIT_CONFIG_VALUE_1="true",
                      PIP_DISABLE_PIP_VERSION_CHECK="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")


def run(*argv, cwd=None, log=None, env=None):
    cmd = [str(a) for a in argv]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if log is None:
        return subprocess.check_output(cmd, cwd=cwd, creationflags=flags, env=env,
                                       text=True, encoding="utf8", errors="replace").strip()
    print(f"Running {log.name}", flush=True)
    with log.open("wb") as out:
        status = subprocess.call(cmd, cwd=cwd, creationflags=flags, env=env,
                                 stdout=out, stderr=subprocess.STDOUT)
    if status:
        print(log.read_text("utf8", errors="replace")[-2600:], file=sys.stderr)
        raise RuntimeError(f"{log} exited {status}")


def archive_download(url, destination, previous=None):
    # A single connection for the 1.3 GB template transfer can sit idle for
    # minutes on a slow link. Windows curl handles progress, per-part retries
    # and HTTPS redirect policy. Never download outside the local work tree.
    length = LENGTHS.get(destination.name)
    curl = Path(os.environ.get("SystemRoot", "")) / "System32/curl.exe"
    if not length or not curl.is_absolute() or not curl.is_file():
        with urlopen(Request(url, headers={"User-Agent": "Kiln-Win64-bootstrap"}), timeout=180) as r:
            require(r.geturl().startswith("https://"), "Expected an HTTPS download")
            with destination.open("xb") as out:
                shutil.copyfileobj(r, out, 1 << 20)
        return
    block = 8 << 20
    parts = range(0, length, block)

    def fetch(start):
        end = min(start + block, length) - 1
        path = destination.with_suffix(f".part-{start:010d}")
        require(not path.exists(), "Unexpected existing download fragment")
        if previous:
            # A failed range transfer may have a contiguous prefix plus a few
            # later completed fragments. Reuse complete ranges read-only. The
            # combined file still needs the pinned digest before extraction.
            fragment = previous.with_suffix(path.suffix)
            if previous.is_file() and previous.stat().st_size > end:
                with previous.open("rb") as source:
                    source.seek(start)
                    data = source.read(end-start+1)
                require(len(data) == end-start+1, "Input cache changed during copy")
                path.write_bytes(data)
                return path
            if fragment.is_file() and fragment.stat().st_size == end-start+1:
                shutil.copyfile(fragment, path)
                return path
        # Retry starved CDN connections promptly. On the final attempt allow
        # genuinely slow links to make progress. Never reuse an unverified
        # partial response from a failed curl process.
        attempts = [(131072, 12, 100), (65536, 18, 160), (8192, 45, 1100)]
        for limit, seconds, timeout in attempts:
            try:
                status = run(curl, "--disable", "--silent", "--show-error", "--fail", "--location",
                             "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "18",
                             "--max-time", timeout, "--speed-limit", limit, "--speed-time", seconds,
                             "--range", f"{start}-{end}", "--write-out", "%{http_code}",
                             "--output", path, url)
                break
            except subprocess.CalledProcessError as exc:
                if exc.returncode not in (6, 7, 18, 22, 28, 35, 52, 55, 56, 92) or timeout == attempts[-1][-1]:
                    raise
                print(f"  retrying {destination.name} from byte {start}", flush=True)
        size = path.stat().st_size
        if start == 0 and status == "200" and size == length:
            return path
        require(status == "206" and size == end - start + 1, "Truncated or unexpected download range")
        return path

    first = fetch(0)
    if first.stat().st_size == length:
        first.rename(destination)
        return
    with destination.open("xb") as output:
        def append(path):
            with path.open("rb") as source:
                shutil.copyfileobj(source, output, 1 << 20)
            path.unlink()

        append(first)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for index, part in enumerate(pool.map(fetch, parts[1:]), 2):
                append(part)
                if index % 8 == 0 or index == len(parts):
                    print(f"  {destination.name} {index * 100 // len(parts)}%", flush=True)
    require(destination.stat().st_size == length, "Incomplete archive")


def checkout(dest, upstream, revision, cache, offline):
    """Fetch only committed objects. Cached worktree changes and build outputs stay behind."""
    require(not dest.exists() or not any(dest.iterdir()), f"Expected an empty directory: {dest}")
    cached = cache is not None and (cache / ".git").exists()
    if cached:
        # A setup interrupted between git init and fetch leaves an empty .git.
        # Probe locally even for partial clones. Do not let Git fetch on demand.
        try:
            cached = run("git", "rev-parse", "--verify", "--quiet", revision + "^{commit}",
                         cwd=cache, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"}) == revision
        except subprocess.CalledProcessError:
            cached = False
    require(cached or not offline, f"Missing local Git revision {revision} for {dest.name}")
    source = cache if cached else upstream
    print(f"{dest.name} {revision} ({'local' if cached else 'download'})", flush=True)
    run("git", "init", "-q", dest)
    run("git", "remote", "add", "origin", upstream, cwd=dest)
    def fetch(remote):
        run("git", "fetch", "--quiet", "--depth=1", "--update-shallow", "--no-tags",
            remote, revision, cwd=dest, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})

    try:
        fetch(source)
    except subprocess.CalledProcessError:
        if offline or not cached:
            raise
        print(f"Unable to use {dest.name} cache. Retrying the pinned revision upstream.", flush=True)
        fetch(upstream)
    run("git", "checkout", "-q", "--detach", revision, cwd=dest)
    require(run("git", "rev-parse", "HEAD", cwd=dest) == revision, "Wrong Git revision")
    require(not run("git", "status", "--porcelain", "--untracked-files=no", cwd=dest),
            f"Modified dependency checkout: {dest}")


class Setup:
    def __init__(self, args):
        self.work = args.work.resolve()
        self.cache = args.cache.resolve() if args.cache else None
        self.source = args.source.resolve()
        self.args = args
        self.records = {"python": sys.version.split()[0], "godot_cpp": CPP, "sha256": {}}

    def cached(self, name):
        return self.cache / name if self.cache else None

    def record(self, path):
        h = digest(path)
        key = path.relative_to(self.work).as_posix()
        self.records["sha256"][key] = h
        print(f"{key} {h}", flush=True)
        return h

    def get(self, name, url, expected):
        dest = self.work / name
        cached = self.cached(name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        partial = (cached and dest.name in LENGTHS and
                   (not cached.is_file() or cached.stat().st_size < LENGTHS[dest.name]))
        if cached and cached.is_file() and not partial:
            shutil.copyfile(cached, dest)
        else:
            require(not self.args.offline, f"Offline cache missing {name}")
            print(f"Downloading {url}", flush=True)
            archive_download(url, dest, cached if partial else None)
        require(self.record(dest) == expected.lower(), f"Unexpected SHA-256 for {name}")
        return dest

    def engine(self):
        editor = self.get("engine/editor.zip", GODOT + EDITOR + ".exe.zip",
                          "a7e86c1dcbf8a1846f5f26c3d35a2bdd222459b5fc74c52f13f4422941e38001")
        templates = self.get("engine/templates.tpz", GODOT + "Godot_v4.8-stable_export_templates.tpz",
                             "b8469c093e25fab3b78c8e3e12474cd962550116ba363eac7bb83adc9c730c78")
        root = self.work / "engine"
        for archive, files in [
            (editor, [EDITOR + ".exe", EDITOR + "_console.exe"]),
            (templates, ["templates/version.txt", "templates/windows_release_x86_64.exe",
                         "templates/windows_debug_x86_64.exe"]),
        ]:
            with zipfile.ZipFile(archive) as z:
                for filename in files:
                    z.extract(filename, root)
                    self.record(root / filename)
        require((root / "templates/version.txt").read_text("ascii").strip() == "4.8.stable",
                "Incorrect export templates")
        (root / "_sc_").touch(exist_ok=False)
        version = run(root / (EDITOR + "_console.exe"), "--headless", "--version")
        require(version.startswith("4.8.stable.official."), f"Unexpected engine version {version}")
        self.records["godot"] = version

    def scons(self):
        target = self.work / "wheels" / WHEEL
        target.parent.mkdir()
        cached = self.cached("wheels/" + WHEEL)
        # Accept the wheel body from a previous pip download after verifying the published hash.
        http = self.cached("pip/http-v2")
        if http and http.is_dir() and not cached.is_file():
            cached = next((p for p in http.rglob("*.body")
                           if p.stat().st_size == 4136069 and digest(p) == SCONS), None)
        # pip stages the wheel in a temporary directory before moving it into
        # pylibs. SCons includes deeply nested DocBook resources in that wheel.
        env = os.environ.copy()
        for key in ("TEMP", "TMP", "TMPDIR"):
            env[key] = long_path(self.work / "temp")
        pip = [sys.executable, "-B", "-m", "pip", "--isolated", "--disable-pip-version-check",
               "--cache-dir", long_path(self.work / "pip")]
        if cached and cached.is_file():
            shutil.copyfile(cached, target)
        else:
            require(not self.args.offline, f"Offline cache missing {WHEEL}")
            run(*pip, "download", "--index-url", "https://pypi.org/simple", "--no-deps",
                "--only-binary=:all:", "--dest", target.parent, "SCons==4.10.1",
                env=env, log=self.work / "pip-download.log")
        require(self.record(target) == SCONS, "Unexpected SCons wheel")
        run(*pip, "install", "--no-index", "--no-deps", "--no-compile", "--target",
            long_path(self.work / "pylibs"), target, env=env, log=self.work / "pip-install.log")
        version = run(sys.executable, "-B", "-S", "-c", "import SCons;print(SCons.__version__)",
                      cwd=self.work / "pylibs")
        require(version == "4.10.1", f"Unexpected SCons {version}")
        self.records["scons"] = version

    def firmware(self):
        root = self.work / "firmware"
        root.mkdir()
        if self.args.firmware == "cached":
            require(self.cache and self.args.controller_hashes,
                    "Cached firmware requires --cache and --controller-hashes DLL_SHA256 LIB_SHA256")
            (root / "b").mkdir()
            for name, expected in zip(("bf_flight.dll", "bf_flight.lib"), self.args.controller_hashes):
                dest = root / "b" / name
                shutil.copyfile(self.cache / "firmware/b" / name, dest)
                verify(dest, expected)
                self.record(dest)
            return
        require((Path(os.environ["ProgramFiles"]) / "7-Zip/7z.exe").is_file(), "7-Zip required")
        script = self.source / "firmware/Build-Firmware.ps1"
        text = script.read_text("utf8")
        packages = re.findall(r"@\('([\w./_-]+)', '([0-9a-f]{64})',", text)
        deps = re.findall(r"^\s*'([\w-]+)' = '([0-9a-f]{40})'", text, re.MULTILINE)
        pin = re.search(r"\$pin = '([0-9a-f]{40})'", text)
        require(len(packages) == 3 and len(deps) == 5 and pin, "Check firmware build pins")
        for url, expected in packages:
            self.get("firmware/" + url.split("/")[-1], "https://github.com/" + url, expected)
        checkout(root / "libfpv", "https://github.com/hammerill/libfpv.git", pin.group(1),
                 self.cached("firmware/libfpv"), self.args.offline)
        self.records["libfpv"] = pin.group(1)
        self.records["modules"] = dict(deps)
        for module, revision in deps:
            sub = f"third_party/{module}"
            url = run("git", "config", "-f", ".gitmodules", "--get", f"submodule.{sub}.url",
                      cwd=root / "libfpv")
            require(re.fullmatch(r"https://github\.com/[\w-]+/[\w-]+\.git", url), "Bad module URL")
            checkout(root / "libfpv" / sub, url, revision, self.cached("firmware/libfpv/" + sub),
                     self.args.offline)
        shell = shutil.which("pwsh.exe") or shutil.which("powershell.exe")
        require(shell, "PowerShell required")
        run(shell, "-NoLogo", "-NoProfile", "-NonInteractive", "-File", script,
            "-WorkDir", root, "-Jobs", self.args.jobs, "-ExperimentalStaticCleanup",
            log=self.work / "controller-build.log")
        for name in ("bf_flight.dll", "bf_flight.lib"):
            self.record(root / "b" / name)

    def app(self):
        root = self.work / "bf-app"
        root.mkdir()
        bundle = root / APP_ZIP
        if self.args.app == "cached":
            require(self.cache, "Cached App requires --cache")
            shutil.copyfile(self.cached("bf-app/" + APP_ZIP), bundle)
            verify(bundle, self.args.app_hash or APP_RELEASE)
        else:
            require(shutil.which("node"), "Node.js and npm required for source builds")
            self.records["node"] = run("node", "--version")
            checkout(root / "upstream", "https://github.com/betaflight/betaflight-app.git", APP,
                     self.cached("bf-app/upstream"), self.args.offline)
            npm = self.cached("bf-app/npm-cache/_cacache")
            if npm and npm.is_dir():
                shutil.copytree(long_path(npm), long_path(root / "npm-cache/_cacache"))
            if self.args.offline:
                require(npm and npm.is_dir(), "Missing npm cache")
                os.environ["npm_config_offline"] = "true"
            run(sys.executable, "-B", self.source / "tools/companion.py", "--work", root,
                log=self.work / "app-build.log")
        with zipfile.ZipFile(bundle) as archive:
            require(APP.encode("ascii") in archive.comment and "index.html" in archive.namelist()
                    and sha256(archive.read("LICENSE")).hexdigest() == APP_LICENSE
                    and archive.testzip() is None, "Invalid Betaflight App archive")
        self.records["betaflight_app"] = APP
        self.record(bundle)

    def prepare(self):
        require(os.name == "nt" and sys.version_info >= (3, 10), "Use Python 3.10+ on Windows")
        require(self.args.work.is_absolute() and self.work.name == "work"
                and not self.work.is_relative_to(self.source) and not self.work.is_relative_to(ROOT),
                "Use an absolute scratch directory named work outside the source tree")
        require(self.cache != self.work, "Use a separate input cache")
        require(not self.work.exists() or not any(self.work.iterdir()), "Choose a new empty work directory")
        require((self.source / "tools/build.py").is_file(), "Missing simulator source")
        require(not self.args.offline or self.cache, "Offline setup requires --cache")
        self.work.mkdir(parents=True, exist_ok=True)
        isolate(self.work)
        self.records["git"] = run("git", "--version")
        vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
        vs = Path(run(vswhere, "-latest", "-products", "*", "-requires",
                      "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"))
        require((vs / "VC/Auxiliary/Build/vcvars64.bat").is_file(), "MSVC x64 build tools required")
        self.records["msvc"] = (vs / "VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt").read_text().strip()
        self.engine()
        checkout(self.work / "cpp", CPP_REPO, CPP, self.cached("cpp"), self.args.offline)
        self.scons()
        if self.args.firmware != "skip":
            self.firmware()
        if self.args.app != "skip":
            self.app()
        (self.work / "bootstrap.json").write_text(json.dumps(self.records, indent=2)+"\n", encoding="utf8")
        print("Prepared", self.work)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path, help="New absolute out-of-tree scratch directory named work")
    cli.add_argument("--source", type=Path, default=ROOT, help="Optional separate Kiln source archive root")
    cli.add_argument("--cache", type=Path, help="Read-only input tree laid out like an existing work directory")
    cli.add_argument("--offline", action="store_true", help="Require local Git sources, archives and npm cache")
    cli.add_argument("--firmware", choices=("source", "cached", "skip"), default="source")
    cli.add_argument("--app", choices=("source", "cached", "skip"), default="source")
    cli.add_argument("--controller-hashes", nargs=2, metavar=("DLL_SHA256", "LIB_SHA256"))
    cli.add_argument("--app-hash", help="Trusted SHA-256 for a cached archive other than the reference package")
    cli.add_argument("--jobs", type=int, default=4, help="Parallel jobs during controller build")
    args = cli.parse_args()
    require(1 <= args.jobs <= 64, "Use 1-64 jobs")
    Setup(args).prepare()
