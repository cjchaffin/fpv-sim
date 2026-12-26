"""Check only our own headless static host and staged Betaflight ZIP on loopback."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import http.client
import os
from pathlib import Path
import shutil
import socket
import subprocess
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOST = "127.0.0.1"
PORT = 53761
AUTHORITY = f"{HOST}:{PORT}"
URL = f"http://{AUTHORITY}/?connect=ws%3A%2F%2F127.0.0.1%3A5761"


def check(test, message):
    if not test:
        raise RuntimeError(message)


def fetch(path, code=200, method="GET", headers=None, expected=None):
    client = http.client.HTTPConnection(HOST, PORT, timeout=8)
    try:
        client.request(method, path, headers=headers or {})
        r = client.getresponse()
        body = r.read()
        check(r.status == code, f"{path}: {r.status}, expected {code}")
        check(r.getheader("Cache-Control") == "no-store", "Cache policy")
        check(r.getheader("Connection") == "close", "Connection lifecycle")
        check(r.getheader("Cross-Origin-Resource-Policy") == "same-origin", "Resource policy")
        check(r.getheader("X-Content-Type-Options") == "nosniff", "MIME sniffing")
        directives = [part.strip() for part in r.getheader("Content-Security-Policy").split(";")]
        check("connect-src 'self' ws://127.0.0.1:5761 blob: data:" in directives, "Local origin")
        # The pinned Vue App compiles its local root template at runtime.
        # Require that exact exception, without allowing inline or remote scripts.
        scripts = [d for d in directives if d.startswith("script-src")]
        check("default-src 'none'" in directives and scripts == ["script-src 'self' 'unsafe-eval'"],
              "Unexpected companion script policy")
        for restriction in ("object-src 'none'", "frame-ancestors 'none'", "base-uri 'none'",
                            "form-action 'none'"):
            check(restriction in directives, "Missing " + restriction)
        check(all(k in r.getheader("Permissions-Policy") for k in ("usb=()", "serial=()", "hid=()")),
              "Physical device policy")
        if expected is not None:
            check(int(r.getheader("Content-Length")) == len(expected), "Declared size")
            check(body == (b"" if method == "HEAD" else expected), "Response mismatch " + path)
        if code == 200:
            for suffix, mime in ((".js", "text/javascript"), (".css", "text/css"),
                                 (".json", "application/json"), (".svg", "image/svg+xml"),
                                 (".woff2", "font/woff2"), (".html", "text/html")):
                if path.endswith(suffix):
                    check(r.getheader("Content-Type").startswith(mime), "MIME " + path)
    finally:
        client.close()


def exercise(path):
    with zipfile.ZipFile(path) as z:
        static = {name: z.read(name) for name in z.namelist()
                  if name not in ("_redirects", "sw.js") and not name.startswith("workbox-")}
    index = static["index.html"]
    fetch(URL.split(AUTHORITY)[1], expected=index)
    fetch("/", method="HEAD", expected=index)
    fetch("/LICENSE", expected=static["LICENSE"])
    fetch("/sw.js", 404)
    fetch("/_redirects", 404)
    fetch("/index.html", 403, headers={"Service-Worker": "script"})
    fetch("/", 403, headers={"Host": "localhost"})
    fetch("/", 403, headers={"Origin": "https://example.invalid"})
    fetch("/?connect=serial", 403)
    fetch("/project.godot", 404)
    fetch("/absent.txt", 404)
    fetch("/", 405, method="POST")
    with socket.create_connection((HOST, PORT), timeout=5) as sock:
        sock.sendall(b"GET /index.html HTTP/1.1\r\nHo")
        time.sleep(.04)
        sock.sendall(f"st: {AUTHORITY}\r\n\r\n".encode("ascii"))
        r = http.client.HTTPResponse(sock)
        r.begin()
        check(r.status == 200 and r.read() == index, "Fragmented request")
    largest = max(static, key=lambda name: len(static[name]))
    with socket.create_connection((HOST, PORT), timeout=5) as reader:
        reader.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8192)
        reader.sendall(f"GET /{largest} HTTP/1.1\r\nHost: {AUTHORITY}\r\n\r\n".encode("ascii"))
        # Leave one large response unread while the ordinary App assets transfer.
        with ThreadPoolExecutor(max_workers=6) as pool:
            start = time.monotonic()
            results = [pool.submit(fetch, "/" + key, expected=value) for key, value in static.items()]
            for result in results:
                result.result()
            duration = time.monotonic() - start
        print(f"Checked {len(static)} resources, {sum(map(len,static.values()))} bytes in {duration:.2f}s")
    with socket.create_connection((HOST, PORT), timeout=6) as idle:
        idle.sendall(b"GET / HTTP/1.1\r\n")
        fetch("/", expected=index)
        try:
            check(idle.recv(1) == b"", "Idle header was not retired")
        except ConnectionResetError:
            pass
    for _ in range(4):
        with socket.create_connection((HOST, PORT), timeout=5) as disconnected:
            disconnected.sendall(b"GET / HTTP/1.1\r\n")
    fetch("/", expected=index)


def run(args):
    work = args.scratch
    check(work.is_absolute() and not work.exists() and ROOT not in work.resolve().parents,
          "Supply a new absolute local scratch directory outside the project")
    work.mkdir(parents=True)
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "TEMP", "TMP"):
        (work / key).mkdir()
        env[key] = str(work / key)
    (work / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="HostCheck"\n'
        'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="HostCheck"\n',
        encoding="ascii")
    shutil.copyfile(ROOT / "game/LocalApp.gd", work / "LocalApp.gd")
    shutil.copyfile(HERE / "host.gd", work / "host.gd")
    bundle = work / "test.zip"
    shutil.copyfile(args.bundle, bundle)
    data = work / "APPDATA/HostCheck"
    output = work / "stdout.log"
    with output.open("w", encoding="utf-8") as out:
        proc = subprocess.Popen([str(args.godot.resolve()), "--headless", "--path", str(work),
                                 "--log-file", str(work / "engine.log"), "--script", "res://host.gd",
                                 "--", str(bundle)], cwd=work, env=env, stdout=out, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            start = time.monotonic()
            while proc.poll() is None and time.monotonic()-start < 10:
                if (data / "ready").exists() and (data / "ready").read_text(encoding="ascii") == URL:
                    break
                time.sleep(.025)
            else:
                raise RuntimeError("Host failed to start. Inspect " + str(output))
            # The ZIP in this temporary stage is deliberately unavailable during requests.
            bundle.rename(work / "unmounted.zip")
            exercise(args.bundle)
        finally:
            if data.exists():
                (data / "done").touch()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait(timeout=4)
    log = output.read_text(encoding="utf-8", errors="replace")
    print(log)
    check(proc.returncode == 0 and "COMPANION STOPPED" in log and "ERROR:" not in log, "Host error")
    print("COMPANION PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    run(parser.parse_args())
