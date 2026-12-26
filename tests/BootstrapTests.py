"""Offline Kiln setup checks. Run python -B tests/BootstrapTests.py --scratch <absolute-path>.

Uses Python 3.10+ and a trusted Git installation. No real downloads, compilation,
extraction or installation. Git fetches only from synthetic file repositories.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack, redirect_stdout
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("kiln_bootstrap", ROOT / "tools/bootstrap.py")
boot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(boot)
SCRATCH = None
URL = "https://example.invalid/templates.tpz"
ARCHIVE = "engine/templates.tpz"
BLOCK = 8 << 20
# Each range differs. Concatenating ranges in completion order would fail verification.
DATA = b"A" * BLOCK + b"B" * BLOCK + b"C" * BLOCK + b"tail" * 13
HASH = hashlib.sha256(DATA).hexdigest()


def forbidden(*args, **kwargs):
    raise AssertionError("Unexpected network, tool or installation attempt")


class ScratchCase(unittest.TestCase):
    def setUp(self):
        if SCRATCH is None:
            self.skipTest("Use --scratch to select an isolated directory")
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.folder = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=SCRATCH, prefix="boot-")))
        stack.callback(os.chdir, Path.cwd())
        stack.enter_context(patch.dict(os.environ, {}))
        for key in list(os.environ):
            if key.startswith("GIT_"):
                del os.environ[key]
        self.cache = self.folder / "cache"
        self.cache.mkdir()
        self.work = self.folder / "work"
        self.work.mkdir()
        boot.isolate(self.work)
        stack.enter_context(redirect_stdout(io.StringIO()))
        stack.enter_context(patch.object(boot, "urlopen", forbidden))
        stack.enter_context(patch.object(socket.socket, "connect", forbidden))
        self.stack = stack

    def setup_for(self, *, cache=None, work=None, offline=False, **kwargs):
        args = argparse.Namespace(work=work or self.work, cache=cache or self.cache,
                                  source=self.folder, offline=offline, **kwargs)
        return boot.Setup(args)


class Downloads(ScratchCase):
    def setUp(self):
        super().setUp()
        # The marker selects the Windows range path on any test host. It is never launched.
        self.curl = self.folder / "System32/curl.exe"
        self.curl.parent.mkdir()
        self.curl.touch()
        os.environ["SystemRoot"] = str(self.folder)
        self.stack.enter_context(patch.dict(boot.LENGTHS, {"templates.tpz": len(DATA)}))
        self.stack.enter_context(patch.object(boot, "run", self.fake_curl))
        self.stack.enter_context(patch.object(subprocess, "Popen", forbidden))
        self.previous = self.cache / ARCHIVE
        self.previous.parent.mkdir()
        self.calls = Counter()
        self.lock = threading.Lock()
        self.responses = {}
        self.later = {2 * BLOCK: threading.Event(), 3 * BLOCK: threading.Event()}

    def fake_curl(self, tool, *args):
        self.assertEqual(tool, self.curl)
        self.assertEqual(args[0], "--disable")
        self.assertEqual(args[-1], URL)
        for flag in ("--proto", "--proto-redir"):
            self.assertEqual(args[args.index(flag) + 1], "=https")
        start, end = map(int, args[args.index("--range") + 1].split("-"))
        self.assertEqual(start % BLOCK, 0)
        self.assertEqual(end, min(start + BLOCK, len(DATA)) - 1)
        target = Path(args[args.index("--output") + 1])
        self.assertTrue(target.resolve().is_relative_to(self.folder))
        self.assertFalse(target.resolve().is_relative_to(self.cache))
        with self.lock:
            index = self.calls[start]
            self.calls[start] += 1
        replies = self.responses.get(start, [])
        response = replies[index] if index < len(replies) else "normal"
        if isinstance(response, int):
            if start == BLOCK and index == 2:
                # Finish the two later fragments before the earlier range gives up.
                self.assertTrue(all(event.wait(5) for event in self.later.values()))
            target.write_bytes(b"incomplete transfer")
            raise subprocess.CalledProcessError(response, ["fake-curl"])
        if response == "whole":
            target.write_bytes(DATA)
            return "200"
        target.write_bytes(DATA[start:end + 1 - (response == "short")])
        if start in self.later:
            self.later[start].set()
        return "200" if response == "wrong-status" else "206"

    def get(self, **options):
        setup = self.setup_for(**options)
        path = setup.get(ARCHIVE, URL, HASH)
        self.assertEqual(boot.digest(path), HASH)
        self.assertEqual(setup.records["sha256"], {ARCHIVE: HASH})
        self.assertFalse(list(path.parent.glob("*.part-*")))

    def test_resume_completed_ranges_from_interruption(self):
        self.responses[BLOCK] = [28, 56, 18]
        with self.assertRaises(subprocess.CalledProcessError):
            self.get()
        self.assertEqual(self.calls[BLOCK], 3)
        self.assertEqual((self.work / ARCHIVE).stat().st_size, BLOCK)
        later = (self.work / ARCHIVE).with_suffix(f".part-{2 * BLOCK:010d}")
        self.assertEqual(later.stat().st_size, BLOCK)
        folder = self.work / "engine"
        before = {p.name: boot.digest(p) for p in folder.iterdir()}
        self.calls.clear()
        self.responses.clear()
        self.get(work=self.folder / "next/work", cache=self.work)
        self.assertEqual(self.calls, {BLOCK: 1})
        self.assertEqual(before, {p.name: boot.digest(p) for p in folder.iterdir()})

    def test_partial_prefix_and_separate_tail(self):
        self.previous.write_bytes(DATA[:BLOCK + 3])
        self.previous.with_suffix(f".part-{2 * BLOCK:010d}").write_bytes(b"short")
        self.previous.with_suffix(f".part-{3 * BLOCK:010d}").write_bytes(DATA[3 * BLOCK:])
        self.get()
        self.assertEqual(self.calls, {BLOCK: 1, 2 * BLOCK: 1})

    def test_corrupt_complete_fragment_fails_final_hash(self):
        self.previous.with_suffix(".part-0000000000").write_bytes(b"X" * BLOCK)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.get()
        self.assertNotIn(0, self.calls)

    def test_full_response_and_successful_retry(self):
        self.responses[0] = [28, "whole"]
        self.get()
        self.assertEqual(self.calls, {0: 2})

    def test_refuse_non_range_response_midway(self):
        self.responses[BLOCK] = ["wrong-status"]
        with self.assertRaisesRegex(ValueError, "range"):
            self.get()

    def test_refuse_truncated_range(self):
        self.responses[0] = ["short"]
        with self.assertRaisesRegex(ValueError, "range"):
            self.get()
        self.assertEqual(self.calls, {0: 1})

    def test_non_retryable_failure_stops(self):
        self.responses[0] = [23]
        with self.assertRaises(subprocess.CalledProcessError):
            self.get()
        self.assertEqual(self.calls, {0: 1})

    def test_offline_partial_never_downloads(self):
        self.previous.write_bytes(DATA[:BLOCK])
        with self.assertRaisesRegex(ValueError, "Offline"):
            self.get(offline=True)
        self.assertFalse(self.calls)

    def test_offline_complete_cache_checks_hash(self):
        self.previous.write_bytes(DATA)
        self.get(offline=True)
        with self.previous.open("r+b") as stream:
            stream.write(b"X")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.get(work=self.folder / "second/work", offline=True)
        self.assertFalse(self.calls)


class Integrity(ScratchCase):
    def setUp(self):
        super().setUp()
        self.stack.enter_context(patch.object(boot, "run", forbidden))
        self.stack.enter_context(patch.object(subprocess, "Popen", forbidden))

    def test_invalid_engine_rejected_before_extraction(self):
        engine = self.cache / "engine"
        engine.mkdir()
        for name in ("editor.zip", "templates.tpz"):
            (engine / name).write_bytes(b"not an archive")
        with patch.dict(boot.LENGTHS, {}, clear=True), patch.object(boot.zipfile, "ZipFile", forbidden):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.setup_for(offline=True).engine()

    def test_invalid_wheel_rejected_before_pip(self):
        wheel = self.cache / "wheels" / boot.WHEEL
        wheel.parent.mkdir()
        wheel.write_bytes(b"not a wheel")
        with self.assertRaisesRegex(ValueError, "SCons"):
            self.setup_for(offline=True).scons()

    def test_wrong_controller_companion_library(self):
        folder = self.cache / "firmware/b"
        folder.mkdir(parents=True)
        for name in ("bf_flight.dll", "bf_flight.lib"):
            (folder / name).write_bytes(b"fixture")
        pins = (hashlib.sha256(b"fixture").hexdigest(), "0" * 64)
        setup = self.setup_for(offline=True, firmware="cached", controller_hashes=pins)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            setup.firmware()
        self.assertNotIn("firmware/b/bf_flight.lib", setup.records["sha256"])

    def test_custom_app_hash_still_checks_embedded_license(self):
        bundle = self.cache / "bf-app" / boot.APP_ZIP
        bundle.parent.mkdir()
        with zipfile.ZipFile(bundle, "x") as z:
            z.comment = boot.APP.encode()
            z.writestr("LICENSE", "unrelated text")
            z.writestr("index.html", "fixture")
        setup = self.setup_for(offline=True, app="cached", app_hash=boot.digest(bundle))
        with self.assertRaisesRegex(ValueError, "Invalid Betaflight App archive"):
            setup.app()


class GitCache(ScratchCase):
    def setUp(self):
        super().setUp()
        self.git = shutil.which("git")
        self.assertIsNotNone(self.git, "A trusted Git installation is required")
        hooks = self.folder / "empty-hooks"
        hooks.mkdir()
        os.environ.update(
            GIT_ALLOW_PROTOCOL="file", GIT_NO_REPLACE_OBJECTS="1",
            GIT_CEILING_DIRECTORIES=str(self.folder), GIT_CONFIG_GLOBAL=str(hooks / "none"),
            GIT_CONFIG_COUNT="4", GIT_CONFIG_KEY_2="core.hooksPath", GIT_CONFIG_VALUE_2=str(hooks),
            GIT_CONFIG_KEY_3="gc.auto", GIT_CONFIG_VALUE_3="0", GIT_TEMPLATE_DIR=str(hooks),
            GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="user@example.invalid",
            GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="user@example.invalid",
            GIT_AUTHOR_DATE="2024-01-02T12:00:00Z", GIT_COMMITTER_DATE="2024-01-02T12:00:00Z",
        )
        self.fetches = []
        self.real_run = boot.run
        self.stack.enter_context(patch.object(boot, "run", self.local_git))
        self.upstream = self.folder / "local origin"
        self.upstream.mkdir()
        self.pin = self.commit(self.upstream, "pinned")
        self.url = self.upstream.as_uri()
        self.dest = self.work / "dependency"

    def local_git(self, tool, *args, cwd=None, env=None, **options):
        self.assertEqual(tool, "git")
        self.assertTrue(Path(cwd or Path.cwd()).resolve().is_relative_to(self.folder))
        self.assertEqual((env or os.environ).get("GIT_ALLOW_PROTOCOL"), "file")
        if args[0] == "fetch":
            self.assertEqual((env or os.environ).get("GIT_NO_LAZY_FETCH"), "1")
            self.fetches.append(str(args[-2]))
        if args[0] == "rev-parse" and cwd == self.cache:
            self.assertIn("--verify", args)
            self.assertIn("--quiet", args)
            self.assertEqual((env or os.environ).get("GIT_NO_LAZY_FETCH"), "1")
        return self.real_run(self.git, *args, cwd=cwd, env=env, **options)

    def commit(self, folder, value):
        self.real_run(self.git, "init", "-q", cwd=folder)
        (folder / "source.txt").write_text(value, encoding="utf8")
        self.real_run(self.git, "add", "source.txt", cwd=folder)
        self.real_run(self.git, "commit", "-q", "-m", value, cwd=folder)
        return self.real_run(self.git, "rev-parse", "HEAD", cwd=folder)

    def assert_pinned(self, url):
        self.assertEqual((self.dest / "source.txt").read_text("utf8"), "pinned")
        self.assertEqual(self.real_run(self.git, "rev-parse", "HEAD", cwd=self.dest), self.pin)
        self.assertEqual(self.real_run(self.git, "remote", "get-url", "origin", cwd=self.dest), url)
        self.assertEqual(self.real_run(self.git, "status", "--porcelain", cwd=self.dest), "")

    def test_initialized_but_empty_cache(self):
        self.real_run(self.git, "init", "-q", cwd=self.cache)
        self.check_unusable_cache()

    def test_missing_revision_in_otherwise_valid_cache(self):
        other = self.commit(self.cache, "other")
        self.assertNotEqual(other, self.pin)
        self.check_unusable_cache()
        self.assertEqual(self.real_run(self.git, "rev-parse", "HEAD", cwd=self.cache), other)

    def check_unusable_cache(self):
        with self.assertRaisesRegex(ValueError, self.pin):
            boot.checkout(self.dest, self.url, self.pin, self.cache, True)
        self.assertFalse(self.dest.exists())
        self.assertFalse(self.fetches)
        # Online policy still fetches from a file-only synthetic origin in this test.
        boot.checkout(self.dest, self.url, self.pin, self.cache, False)
        self.assertEqual(self.fetches, [self.url])
        self.assert_pinned(self.url)

    def test_pinned_non_head_ignores_cache_edits(self):
        self.assertEqual(self.commit(self.cache, "pinned"), self.pin)
        self.commit(self.cache, "newer")
        dirty = self.cache / "source.txt"
        dirty.write_bytes(b"uncommitted")
        (self.cache / "local.bin").write_bytes(b"ignored build")
        absent = (self.folder / "missing upstream").as_uri()
        boot.checkout(self.dest, absent, self.pin, self.cache, True)
        self.assertEqual(self.fetches, [str(self.cache)])
        self.assert_pinned(absent)
        self.assertFalse((self.dest / "local.bin").exists())
        self.assertEqual(dirty.read_bytes(), b"uncommitted")

    def test_short_name_is_not_the_exact_pin(self):
        self.assertEqual(self.commit(self.cache, "pinned"), self.pin)
        with self.assertRaises(ValueError):
            boot.checkout(self.dest, self.url, self.pin[:12], self.cache, True)
        self.assertFalse(self.fetches)
        self.assertFalse(self.dest.exists())

    def test_partial_clone_holds_commit_but_lacks_blob(self):
        self.real_run(self.git, "config", "uploadpack.allowFilter", "true", cwd=self.upstream)
        self.real_run(self.git, "clone", "-q", "--no-checkout", "--filter=blob:none",
                      self.url, self.cache, cwd=self.folder)
        # The cache cannot fill its own missing blob. The trusted fallback is
        # deliberately separate and reachable, even during the offline test.
        self.real_run(self.git, "remote", "set-url", "origin",
                      (self.folder / "absent").as_uri(), cwd=self.cache)

        def missing():
            objects = self.real_run(self.git, "rev-list", "--objects", "--missing=print",
                                    self.pin, cwd=self.cache, env=dict(os.environ, GIT_NO_LAZY_FETCH="1"))
            return [line for line in objects.splitlines() if line.startswith("?")]

        before = missing()
        self.assertEqual(len(before), 1)
        # Suppress expected upload-pack diagnostics for this deliberately incomplete clone.
        capture = subprocess.check_output

        def quiet(*args, **opts):
            opts.setdefault("stderr", subprocess.PIPE)
            return capture(*args, **opts)

        with patch.object(subprocess, "check_output", quiet):
            with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                boot.checkout(self.dest, self.url, self.pin, self.cache, True)
            self.assertEqual(self.fetches, [str(self.cache)])
            self.assertFalse((self.dest / "source.txt").exists())
            self.fetches.clear()
            self.dest = self.work / "retry"
            boot.checkout(self.dest, self.url, self.pin, self.cache, False)
        self.assertEqual(self.fetches, [str(self.cache), self.url])
        self.assert_pinned(self.url)
        self.assertEqual(missing(), before)

    def test_nonempty_destination_preserved(self):
        self.dest.mkdir()
        sentinel = self.dest / "keep.txt"
        sentinel.write_bytes(b"existing")
        with self.assertRaisesRegex(ValueError, "empty directory"):
            boot.checkout(self.dest, self.url, self.pin, self.cache, False)
        self.assertFalse(self.fetches)
        self.assertEqual(sentinel.read_bytes(), b"existing")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scratch", required=True, type=Path, help="absolute directory outside the repository")
    args, rest = cli.parse_known_args()
    SCRATCH = args.scratch.resolve()
    if not args.scratch.is_absolute() or SCRATCH.is_relative_to(ROOT):
        cli.error("Use a separate absolute scratch path outside the checkout.")
    SCRATCH.mkdir(parents=True, exist_ok=True)
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
