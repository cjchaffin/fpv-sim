# Virtual Betaflight for Kiln 0.9

This directory builds `bf_flight.dll` for the Win64 simulator. It runs Betaflight through SimITL and libfpv against software sensors and motors. Use disposable profiles and loopback only. Leave physical flight controllers and radios disconnected.

## Build with the game

Follow [Build and check](../docs/Building.md#build-and-check). The default source bootstrap calls [Build-Firmware.ps1](Build-Firmware.ps1) with `-ExperimentalStaticCleanup` and creates two files under `$work\firmware\b`.

- `bf_flight.dll` provides ABI 1 and 18 named functions from [bf_flight.h](bf_flight.h).
- `bf_flight.lib` lets the standalone MSVC test link by name. Keep it in `$work` for the native build receipt. The game loads the DLL at runtime.

[The host](../src/ControllerModule.hpp) verifies the full SHA-256 of `bf_flight.dll` beside `kiln.dll`, checks its exports and requires `bf_can_reload() == 1`. Rebuild the host and make a new export whenever the DLL changes. A cached file can match its own digest and still lack the required capability.

**Keep the cleanup switch for 0.9.** It enables terminal cleanup for the pinned, statically linked GNU runtime inside the controller. A direct script invocation without the switch builds a resident controller. Its single-load tests can pass while the game rejects it.

## Check the staged controller

Use the PowerShell variables from the build guide after a full export. These checks load native code. Use only your own trusted build. Start with the packaged `--checks --require-bf` smoke test, then compare both modules to the build receipt before exercising the same controller directly.

```powershell
$stage = Split-Path -Parent $exe
$dll = Join-Path $stage 'bf_flight.dll'
$receipt = Get-Content -Raw -LiteralPath "$work\native-bf.json" | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $dll).Hash -ne $receipt.controller.'bf_flight.dll') { throw 'Controller mismatch' }
if ((Get-FileHash -LiteralPath "$stage\kiln.dll").Hash -ne $receipt.module) { throw 'Host mismatch' }
python -B "$src\firmware\tests\shutdown.py" --dll $dll --work $work --bounded
if ($LASTEXITCODE) { throw 'Controller shutdown failed' }
python -B "$src\firmware\tests\cold_restart.py" --dll $dll --work $work
if ($LASTEXITCODE) { throw 'Cold replay failed' }
```

[Shutdown](tests/shutdown.py) checks refusal paths, profile integrity and 64 load cycles. Expect `SHUTDOWN PASS 64 single-image cycles, 33280 ticks, bounded`. [Cold restart](tests/cold_restart.py) compares controller output and OSD across repeated loads for six seeds. Expect `Handle checks passed`. These finite tests exercise the DLL directly. Use the [packaged practice checks](../docs/Building.md#verify-practice-and-the-maps) to test the host and saved flights together.

## Independent source verification

Bootstrap builds the controller without running `-Verify`. For the full firmware suite, use the [Windows prerequisites](../docs/Building.md#prerequisites), including 64-bit Python with assertions and Node.js with built-in `WebSocket`. npm and the App are unnecessary for this suite. Start a separate PowerShell process and give it a new subdirectory beneath `work`. This online example creates an independent build and leaves the host's controller untouched.

```powershell
$proof = Join-Path $work 'firmware-proof'
if (Test-Path -LiteralPath $proof) { throw 'Choose a fresh proof directory' }
powershell.exe -NoProfile -NonInteractive -File "$src\firmware\Build-Firmware.ps1" -WorkDir $proof -Fetch -ExperimentalStaticCleanup -Verify -Jobs 4
if ($LASTEXITCODE) { throw 'Firmware verification failed' }
```

`-Fetch` prepares the pinned Git revisions and checks the portable MinGW-w64 GCC 16.2.0, CMake 3.31.10 and Ninja 1.13.2 archives. [BfTargets.cmake](BfTargets.cmake) adapts the scratch sources for virtual modes, reset behavior and a single IPv4 loopback UART. `-PrepareOnly` stops before configuration and compilation.

`-Verify` runs selected libfpv tests, checks the MSVC probe's named imports, then runs the native probe, MSP, mode, Acro reset, shutdown and cold restart checks. [The MSP test](tests/verify.py) briefly opens a listener on `127.0.0.1`, checks process ownership and uses [a local Node client](tests/msp.mjs) to test reconnect and save. Use a trusted local session. The listener accepts local clients without user authentication.

## Controller lifetime

`bf_reset` resets the open simulation in place. A cold restart requires the sole owner to stop callbacks, close Configurator, call `bf_close` and then `bf_shutdown` on the simulation thread. Only `BF_OK` permits releasing the owned module reference. On failure keep the mapping and profile lock, inhibit flight and report the error. Never reuse a function address after shutdown. See [host ownership](../docs/Controller-Module.md) and [failed save recovery](../docs/Controller-Shutdown.md#recovering-a-failed-save).
