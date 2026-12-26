# Build Kiln for Windows x64

The build uses a clean, local directory named `work`. It keeps the engine, compilers, downloaded sources, dependency caches, generated scenery, editor database and exported game outside the repository. The bootstrap helper does not modify the system PATH, install global packages or request administrator access.

## Prerequisites

Use a trusted checkout and a short, unsynced, absolute path on a local drive. On CJ's machine put the build under the active session's designated scratch root. Start PowerShell in the checkout with these tools available.

- Python 3.10 or later with pip, Git for Windows, and Visual Studio 2022 with x64 C++ build tools and a Windows SDK. The controller build looks for the standard VS 2022 installation under Program Files.
- For a controller source build, 7-Zip under Program Files and PowerShell able to run the project's local build script.
- For the App source build, Node.js and npm. The [pinned App](https://github.com/betaflight/betaflight-app/blob/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a/package.json) requests Node `^24.21.0` and npm `>=11.19.0`. Prefer those versions for new setups.

## Build and check

Set `$env:KILN_SCRATCH` for this session to the absolute local scratch root. Use the designated scratch folder when one is assigned. On a separate contributor PC without a designated root, set `$env:KILN_SCRATCH = Join-Path $env:LOCALAPPDATA 'KilnScratch'` in PowerShell. Choose a new build folder each time. Keep source and dependencies on separate paths. No Git branch change is required.

```powershell
$src = (Get-Location).Path
$work = Join-Path $env:KILN_SCRATCH 'proof01\work'
python -B "$src\tools\bootstrap.py" $work
if ($LASTEXITCODE) { throw 'Dependency setup failed' }
python -B "$src\tools\build.py" $work --firmware --world --export proof01
if ($LASTEXITCODE) { throw 'Host build failed' }
$exe = Join-Path $work 'stage\proof01\Kiln.exe'
python -B "$src\tools\run.py" $work smoke --exe $exe --headless --clean-path --user smokeuser -- --checks --require-bf
if ($LASTEXITCODE) { throw 'Exported smoke test failed' }
Get-Content -LiteralPath "$work\smoke\session.log"
foreach ($key in 'Northbank','Tideway','Mesa','Meridian','Violet','Estuary') {
    python -B "$src\tools\run.py" $work "site-$key" --exe $exe --headless --clean-path --user smokeuser -- "--location=$key"
    if ($LASTEXITCODE) { throw "Location check failed for $key" }
}
```

The controller smoke check runs the staged executable on a test plane with a fresh user profile and a Windows-only search path. Look for `KILN_CHECK PASS` and controller evidence in the log. The six separate site checks load the collision geometry, launch envelopes and route probes. Each should print the requested map name and `0 failed`. None of these checks exercise a radio, graphics driver, browser or network listener. Retain the entire staged folder together, including the PCK, two DLLs, App archive and licenses. For rendered tests see [flight locations](Locations.md).

The first command runs [bootstrap.py](../tools/bootstrap.py). It verifies the two Godot archives, extracts the console and editor executables, creates the portable `_sc_` marker, and selects the Windows debug and release x64 templates plus `version.txt`. It checks out pinned Git commits and installs a verified SCons wheel into `work\pylibs` with pip's `--target` option. It invokes [Build-Firmware.ps1](../firmware/Build-Firmware.ps1) for the controller DLL and matching MSVC import library. The controller's patches apply inside scratch. [companion.py](../tools/companion.py) checks the App revision and license, runs `npm ci --ignore-scripts` then the upstream build, and writes the static ZIP with its original license. See [Companion](Companion.md) for its scope and limitations.

The second command builds the Godot bindings and native host, generates all six locations and bakes a light volume for each one. For each named export it creates a fresh project under `work\out`, imports the game headlessly and records SHA-256 values of the inputs and the staged files alongside the project. Development imports in `sim-bf` remain available to the test fixtures. The [4 km light export](Sound-Light.md) verifies a lossless per-plane copy of the Estuary field. Keep the raw bake in the work directory for comparison. The App digest is embedded at build time. Rebuild the host and export again if replacing the App archive. Always rebuild the native host against the matching controller import library after controller changes. Use a new candidate ID on every attempt.

The first download includes about 1.35 GB of export templates. On Windows with system curl the helper fetches bounded HTTPS ranges and retries stalled connections. If interrupted, wait for the old command to finish, choose a new empty work folder and pass the previous `work` path to `--cache` without `--offline`. This can reuse complete ranges. Only archives matching the pinned SHA-256 are extracted. If the bytes fail verification, start from a fresh folder without that cache.

## Dependencies and integrity

| Dependency | Pinned input |
| --- | --- |
| [Godot 4.8 stable](https://github.com/godotengine/godot/releases/tag/4.8-stable) Win64 editor ZIP | SHA-256 `a7e86c1dcbf8a1846f5f26c3d35a2bdd222459b5fc74c52f13f4422941e38001` |
| Godot 4.8 stable export templates TPZ | SHA-256 `b8469c093e25fab3b78c8e3e12474cd962550116ba363eac7bb83adc9c730c78` |
| [godot-cpp 10.0.1-stable](https://github.com/godotengine/godot-cpp/releases/tag/10.0.1-stable) | `7d69bf214ce5f4bd2a75ce9047f606bdd536e679` |
| [SCons 4.10.1](https://pypi.org/project/SCons/4.10.1/#files) Python wheel | SHA-256 `bd9d1c52f908d874eba92a8c0c0a8dcf2ed9f3b88ab956d0fce1da479c4e7126` |
| [libfpv](https://github.com/hammerill/libfpv/tree/b571cf8322ff321ad8a119b5734130293e736202) | `b571cf8322ff321ad8a119b5734130293e736202` |
| [Betaflight App 2026.12.2](https://github.com/betaflight/betaflight-app/tree/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a) | `9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a` |

The controller script supplies the exact SimITL, Betaflight, fmt, libwebsockets and Zstandard commits and SHA-256 digests for MinGW-w64 GCC 16.2.0, CMake 3.31.10 and Ninja 1.13.2. Check `work\bootstrap.json` for actual input and output hashes and versions. Compare these with a trusted manifest. Local build products can vary with the toolchain. Keep the manifest with the build evidence.

## Reuse a trusted cache

Use `--cache $cache` on the bootstrap command to read from a previous build's absolute work directory. Add `--offline` to require local inputs. Use a different empty output directory. For example, with `$cache` pointing at a complete previous setup, substitute this for the first Python command.

```powershell
python -B "$src\tools\bootstrap.py" $work --cache $cache --offline
```

This still compiles the controller and App from source. The cache needs `engine\editor.zip`, `engine\templates.tpz`, `cpp\.git`, the wheel under `wheels` or a verified pip HTTP-cache copy, the three controller archives under `firmware`, Git objects under `firmware\libfpv` and its five `third_party` checkouts, `bf-app\upstream\.git` and `bf-app\npm-cache\_cacache`. Git fetches committed objects into independent checkouts. npm uses a fresh copy of the cache. Missing inputs or mismatched hashes stop setup.

To test the setup helper itself, run `python -B tests/BootstrapTests.py --scratch $newLocalDirectory` in a checkout. The 19 offline cases use small local repositories and synthetic inputs. They cover incomplete archives, missing objects, partial checkouts, bad digests and the distinction between cached and online setup.

To rebuild only the host and game, supply trusted SHA-256 values from the same verified build for the controller DLL, import library and App ZIP. The cache must contain `firmware\b\bf_flight.dll`, `firmware\b\bf_flight.lib` and `bf-app\Betaflight-App.zip` plus the engine, bindings and wheel inputs. Set the three variables to the expected values from the trusted manifest before running this variant.

```powershell
python -B "$src\tools\bootstrap.py" $work --cache $cache --offline --firmware cached --controller-hashes $dllHash $libHash --app cached --app-hash $appHash
```

For a fallback-only build, bootstrap with `--firmware skip --app skip`, omit `--firmware` from the host command and omit `--require-bf` from the smoke check. This variant cannot validate the real controller.

## Reproducing 0.4.1

On 26 December 2026 UTC, a signed-out clone of [the Northbank review commit](https://github.com/cjchaffin/fpv-sim/tree/aaa809be8d06e3c48a897865c89bdca7ee6073d8) built in a fresh work folder using the verified dependency cache, `--offline --jobs 3` and the normal export. The controller and site checks passed with a Windows-only search path. The Windows dependency and package audits passed. All four generated Northbank files were byte-identical to the original build. Both controller modes reproduced the flight readings. The checkout remained clean. This verifies the cached build on one PC. A new machine still needs the listed Windows tools.

## Reproducing 0.4.0

The [public 0.4.0 source](https://github.com/cjchaffin/fpv-sim/tree/1f2a5603c2cb62a180fc226214f2a45e3602c7cb) was cloned without an account on 26 December 2026 UTC. The working tree remained clean through the starter exercise and the full Windows build. The first test used the above offline cache with four controller build jobs. It compiled the firmware and App again, rebuilt the native host, baked the world, imported a clean game and exported with Godot 4.8. The packaged headless controller and site tests passed with a restricted runtime PATH. The inventory matched 101 inputs, 30 stage files, 186 packed resources and 412 companion ZIP members.

Ten records from the flight smoke test matched those from the delivered build, with wall time and temporary file paths excluded. All four generated site files matched byte for byte. The two native modules and the compressed pack can differ across rebuilds. The rebuilt companion ZIP had SHA-256 `f1cb6f039bc3f819d0f8b2c65fc11b2b277acb66c50688540bcbe4aa07d41289`. The game reads the specific digest built into its own export. Keep each staged set together.

A second run used a new empty work folder and fetched the pinned dependencies online. A restricted compiler process initially exited with Windows status `0xC0000005`. The same sources built successfully in a regular Windows development environment. The packaged checks, inventory, ten telemetry records and four site hashes matched the first exercise. The App ZIP matched too. The rebuilt firmware differed at the binary level. Reset took 39.9 ms in the online build's smoke test. Both tests used one PC. Network throughput, toolchain installation and long paths on another machine remain variables.

## Rebuild a recorded revision

Keep a separate copy of this helper if the target commit predates it. Use Git's archive command in the checkout to export that source without switching branches. For example, the following prepares the historical 0.3.0 test using a trusted offline cache. It requires a new directory and the same `$cache` and scratch variables as above.

```powershell
$helper = Join-Path (Get-Location).Path 'tools\bootstrap.py'
$trial = Join-Path $env:KILN_SCRATCH 'proof03'
New-Item -ItemType Directory -Path $trial -ErrorAction Stop | Out-Null
$src = Join-Path $trial 'source'
$work = Join-Path $trial 'work'
git archive --format=zip --output "$trial\source.zip" 268057c1e3cbb0be80945670cf707372d5858259
if ($LASTEXITCODE) { throw 'Archive failed' }
python -B -m zipfile -e "$trial\source.zip" $src
if ($LASTEXITCODE) { throw 'Extraction failed' }
python -B $helper $work --source $src --cache $cache --offline
if ($LASTEXITCODE) { throw 'Dependency setup failed' }
```

Continue with the host build and smoke check above, keeping the new `$src` and `$work`. For very long paths, shorten the trial directory name inside scratch. The helper accommodates long filenames in pip and npm caches. Some Git for Windows combinations still warn when looking for optional attributes in deep vendor example paths. Verify the dependency checkouts and build logs before relying on the result.

### Independent test on 26 December 2026 UTC

An offline rebuild used the archived revision above with Python 3.13.15, Git 2.55.0.windows.3, VS 2022 toolset 14.44.35207, 7-Zip 26.02 and Godot 4.8.stable.official.6b1d9928d. Windows verified the editor signature. The machine had Node 24.16.0 and npm 11.13.0, below the upstream engine requirements. The App built with that caveat. The toolchain used cached archives and committed dependency objects. No existing compiled controller, bindings, native host or App distribution went into this rebuild. The network download route remains untested in this exercise.

- The binding library, controller, offline App and host compiled. Northbank generated 487,480 faces, 266,130 collision triangles and 109 probes. All 173 archived files remained byte-identical and the source directory gained no files.
- One headless export passed `--checks --require-bf` from a clean profile and path. The controller reported Betaflight 2025.12.0 beta, SimITL and libfpv 1.13.3. Its launch sample reached 1.693932 m. The OSD check counted 2,401 pixels above its alpha threshold. Reset took 37,007 µs in that run.
- A second clean setup verified and reused the first build's controller DLL, import library and App ZIP. Recompiling the native host and running it against a copy of the exported game passed. An isolated copy of the existing 0.3.0 release also passed. All ten compared log records matched exactly across the three runs, including both controllers' settled, launch, roll and held-bank telemetry, the OSD pixel count and the pass result. Wall-clock reset duration was excluded.
- The Godot executable matched the 0.3.0 release hash. The two DLLs and game PCK differed in binary content. All 22 license files matched after normalizing newlines. The rebuilt App ZIP had SHA-256 `f1cb6f039bc3f819d0f8b2c65fc11b2b277acb66c50688540bcbe4aa07d41289`. Of 412 App members, 12 differed only in line endings and the generated `sw.js` differed as well. Kiln withholds that service worker. The game embedded the digest of the rebuilt ZIP.

This confirms functional reproduction for the named tests. Byte-for-byte reproducibility, interactive rendering, hardware input and the optional loopback App each require separate checks.
