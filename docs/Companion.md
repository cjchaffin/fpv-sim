# Optional local Betaflight App

The companion is the [Betaflight App 2026.12.2](https://github.com/betaflight/betaflight-app/tree/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a) browser build. It uses a virtual flight controller. No serial driver, installed Configurator, npm server or internet connection is needed to serve the packaged app. Keep the real quad disconnected. Use the selected simulator profile and the prefilled local WebSocket.

## Runtime contract

- Place Betaflight-App.zip beside the simulator executable. Its root contains the upstream dist files and the [original LICENSE](https://github.com/betaflight/betaflight-app/blob/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a/LICENSE). The application identifies itself as GPL-3.0 in package.json. Its existing model license notices are retained. The local package is intended for private use.
- [LocalApp.gd](../game/LocalApp.gd) is a RefCounted object. Call start(absolute_zip_path) only on explicit request in the disarmed controller page. If it returns false, display error and leave the browser closed. Open url only after the virtual firmware listener is also ready. Call poll() every frame and stop() on leaving the page or stopping the connection. Close the firmware listener separately. The browser tab may remain open.
- The application origin is `http://127.0.0.1:53761`. The launch address appends `/?connect=ws%3A%2F%2F127.0.0.1%3A5761`. Port 53761 serves static files. Port 5761 belongs to the firmware bridge and carries controller messages. Neither port is needed for ordinary flight.
- Startup reads the trusted installed bundle once with [ZIPReader](https://docs.godotengine.org/en/stable/classes/class_zipreader.html). The ZIP stays packaged and its files are held in memory while open. Requests use exact dictionary keys. There is no extraction, filesystem fallback, write endpoint, forwarding or directory listing. Leaving the Betaflight App tab inside Kiln or using Close link releases the client queue and static data. Closing the browser alone leaves Kiln listening.
- [TCPServer](https://docs.godotengine.org/en/stable/classes/class_tcpserver.html) binds to IPv4 loopback explicitly. The host accepts GET and HEAD with the expected numeric authority, rejects mismatched origins, limits headers to 16 KiB, and closes each connection after a response. At most 12 clients are retained. Headers expire after three seconds and stalled transfers expire after five seconds without progress. A connection lasts at most 20 seconds. [Partial sends](https://docs.godotengine.org/en/stable/classes/class_streampeer.html#class-streampeer-method-put-partial-data) limit body chunks to 256 KiB, cycling clients against a soft 2 ms poll budget. A single operation may finish beyond the budget.
- The response policy allows [scripted connections](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/connect-src) to the same origin, the explicit local firmware WebSocket, blob and data URLs. Styles allow inline declarations. Scripts come from this static origin. Vue in the [pinned startup module](https://github.com/betaflight/betaflight-app/blob/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a/src/components/init.ts#L73-L85) compiles the local root template at runtime, so this page’s script policy permits dynamic evaluation. No machine or browser settings are changed. The packaged simulator checks the ZIP against a SHA-256 embedded at export before opening the HTTP listener. The server withholds the PWA service worker, its root Workbox file and hosting redirects. Requests for service-worker registration are rejected. The response carries no-store, same-origin resource and no-referrer policies.
- Device permission directives request that the browser block serial, USB, HID and other physical APIs. Support for these directives [depends on the browser](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Permissions-Policy/serial). The original App can still display hardware and cloud features. Do not select any physical port or flash/update action. Online maps, remote presets, downloads and account services may be unavailable. External links can still open other pages if clicked. The simulator's HTTP server never enumerates devices.

## Packaging

Use a dedicated, absolute directory under the active session's local work folder. Keep generated checkouts, npm caches and ZIPs out of the source tree. [companion.py](../tools/companion.py) checks the full Git revision and tracked changes, license digest, package identity, browser revision, index dependencies, member paths and sizes. It writes an ordinary ZIP with sorted members, fixed metadata, upstream file bytes and a comment identifying the release. An existing different archive is preserved.

To build from the pinned release, set FPV and WORK to the absolute project and local session work directories. A new work directory triggers a shallow single-tag checkout, npm ci --ignore-scripts with audit and funding notices disabled, then npm run build. The release [declares](https://github.com/betaflight/betaflight-app/blob/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a/package.json) Node ^24.21.0 and npm >=11.19.0. The local build used Node 24.16.0 and npm 11.13.0 with an engine warning. No global software change was made.

```bat
python -B "%FPV%\tools\companion.py" --work "%WORK%\bf-app"
```

To reuse an already built pinned checkout without changing it, supply --source pointing to its repository root. This mode requires src/dist/index.html.

```bat
python -B "%FPV%\tools\companion.py" --work "%WORK%\bf-pack" --source "%WORK%\bf-app\upstream" --output "%WORK%\bf-app\Betaflight-App.zip"
```

The 26 December 2026 reference archive contained 412 members and 13,595,585 bytes. SHA-256 was `1a195c4cd198af3a50afb1fbe86d3aac9f713351256543dbdf65b55c486e1c6f`. Packaging the same checkout again produced identical bytes. A second checkout at the same commit, built with an offline copy of the npm cache and Git autocrlf disabled, reproduced every filename and all browser entry modules. Its 11 glTF files and hosting redirect used LF line endings in place of CRLF. The generated service worker also differed. Both builds retain their upstream file contents. Archive hashes can change with checkout settings and the build toolchain.

## Isolated verification

Stop the optional app page first so port 53761 is free. Set GODOT to the Windows console executable. The [test harness](../tests/companion/check.py) starts a minimal headless scene with only the static server. It redirects runtime data to scratch, temporarily moves its own copy of the ZIP out of the way after preload, then compares the bytes of every available route to the original archive. No game, firmware or browser is started during this test.

```bat
python -B "%FPV%\tests\companion\check.py" --godot "%GODOT%" --bundle "%WORK%\bf-app\Betaflight-App.zip" --scratch "%WORK%\companion-test-01"
```

Godot 4.8 stable Win64 passed 409 resource comparisons totalling 47,144,048 bytes. The parallel transfer took 0.74 seconds with a large unread response held open. Tests also covered a missing bundle, the encoded launch URL, HEAD, fragmented headers, a closed client, timeout, unsupported method, nonmatching origin and host, denied service worker, unknown routes and idempotent shutdown. Preload took 490 ms. Over 594 polls the mean was 0.191 ms and the peak was 2.160 ms. These are headless HTTP measurements. The actual browser connection, firmware UI and packaged controller changes need their own integration test.
