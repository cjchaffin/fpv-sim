# Virtual controller ownership on Win64

[ControllerModule](../src/ControllerModule.hpp) gives a single simulation thread an explicit lifetime for one approved virtual controller. Its narrow purpose is to permit a cold restart when the particular controller build supports terminal cleanup. A clean unload only establishes that a new image can start. Rewind still needs to reconstruct and verify its own flight state.

## How Kiln uses it

In a firmware build the [native host](../src/Firmware.inc) calls `reset_practice` for a free-flight launch, a reset or an input replay. It requires a closed companion link and the saved display format. The [profile guard](Profile-Guard.md) checks the active tune and both display layouts before unloading. It checks them again after reopening. A failed reset leaves motor commands off. Reopen that aircraft before continuing. The pause menu alone does not reload the DLL.

Guides and the delay inspector keep a resident controller for ordinary resets. [Practice parity](Practice-Parity.md) compares the controller inputs and outputs for the same schedule. [Battery timing](Battery-Replay.md) explains why changing the order can change a warning during a short voltage dip.

## Host contract

In 1.6, [ControllerSession](../src/ControllerSession.hpp) owns thread checks, ABI validation, call dispatch and shutdown. The [Windows loader](../src/ControllerModule.hpp) owns the file pin, process claim and image handle. A load that fails before acquiring an image can be retried. A failure after loading, during shutdown or while releasing the image permanently blocks that session. The Windows loader retains its process claim on these failures.

The [static host](../src/StaticControllerModule.hpp) is limited to a single acquisition per process. Reset works inside the session. A cold restart requires another process. This limitation prevents the static path from claiming the DLL's clean reload behavior.

The [preview regression](../tests/flight/preview.py) runs two cold starts of each frozen K5 maneuver through both the Win64 loader and a test host with the eight Gate B functions. Both paths use the same approved Windows firmware. The limited host uses a test import library, so this verifies the interface on Windows only. Run the script with a fresh local work folder and the verified 1.6 preview directory.

```powershell
python -B tests/flight/preview.py $work $package
```

The [flight-only adapter](../tests/flight/FlightOnly.cpp) is exclusive to the process-per-case test. It rejects virtual mode switching, settings, editing, OSD, rendering and Configurator. Closing the memory-only controller disarms it. The probe then checks for a closed port and exits. Only link this adapter to the eight-symbol bridge. The [Apple runner](../tests/flight/apple-preview.sh) reuses each SDK's offline Gate B build and the original Gate C comparator. It does not sign an app or test a physical device.

Include `ControllerModule.hpp` for the terminal-capable build. Keep `kiln::ControllerModule bf;` as a non-copyable, non-movable member of the simulation core. Construct it on the calling thread, which must remain alive through release. Keep the profile lock through the final release.

1. Call `bf.acquire()` and check for `BF_OK` before opening a profile. `bf.ready()` is true only on the owner thread while the full interface is usable. Copy `bf.reason()` for host-side load and release errors.
2. Call the ordinary functions by their original names on the member, such as `bf.bf_open(...)`, `bf.bf_step(...)` and `bf.bf_get_settings(...)`. Copy returned text immediately into host storage. Do not retain borrowed pointers across another controller operation. `bf.bf_close()` is an ordinary profile close. It keeps the module available for switching aircraft or returning from a demo.
3. For a terminal release, finish outstanding callbacks, shut down Configurator and stop stepping or drawing from the controller. Call `bf.release()` from the owner thread in normal application code. It calls `bf_close`, checks `bf_shutdown`, clears the table and releases its own module reference only on success. A redundant release after a clean unload succeeds.
4. For a cold restart require `release() == BF_OK` **and** a new `acquire() == BF_OK`. Clear any host-side active flag during that gap and on failure. Reopen only the intended virtual profile. A failed terminal release disables this process's controller path. No code should retry an uncommitted profile with a fresh image.

The ordinary core destructor can perform a checked release when the main scene drops the core on that same thread before extension unload. Never invoke release from DLL entry points, loader callbacks, static teardown or a worker. The module member's own destructor does no loader or controller work. Forgetting the explicit release leaves a single unavailable claim and mapped image until process exit.

## Loading and failure behavior

- Supply `/DKILN_BF_SHA256=<64 lowercase hexadecimal digits>` from the already verified controller build. This is a bare token. Compile against that build's `bf_flight.h`. The owner requests `bcrypt.lib` itself. Leave `bf_flight.lib` out of this host link. Legacy static hosts keep their existing independent validation.
- The owner finds its containing image by address and uses its canonical local drive path. It opens the exact `bf_flight.dll` sibling for reading without sharing writes or deletion, rejects reparse points, checks file size and streams SHA-256 through Windows CNG. Only a matching file can reach `LoadLibraryExW`. The full path is supplied with system-directory dependency search. No search path, working directory or process DLL policy is changed.
- A process-specific named claim rejects a second core, including one in a separately mapped host. Basename checks are negative residency checks only. They never provide a module for calls or release. The host rechecks the canonical loaded path and verifies that each typed address belongs to that image. ABI 1, all 18 functions and `bf_can_reload() == 1` are required. Unapproved, legacy and default builds cannot serve as reloadable controllers.
- Before mapping, a missing or inaccessible file gives `BF_IO` and a mismatched file gives `BF_REJECTED`. A preexisting module, duplicate acquisition or operation from another thread is refused. Once mapped, an incomplete or unsupported interface is quarantined. A failed shutdown retains the image and claim. A successful shutdown followed by a failed unload or a remaining reference retains the claim, disables all calls and prevents another acquisition. No foreign reference is released.
- The claim coordinates cooperating hosts. The host controls its installation and build inputs. Code already executing in the same process and independent loaders racing the host are outside this contract.

## Static package evidence

The host uses the same embedded name list for `GetProcAddress` and offline review. For the dynamic variant require no normal or delay firmware import, the exact 18 non-forwarded controller exports and one corresponding record in the host's `.rdata`. Its 290 bytes are the following concatenation, where `names` is the **independently reviewed** set of 16 existing symbols plus `bf_can_reload` and `bf_shutdown`.

```python
stamp = (b"KILN.BRIDGE.1\0bf_flight.dll\0" + sha256(controller_bytes).hexdigest().encode("ascii")
         + b"\0" + b"".join(n.encode("ascii") + b"\0" for n in sorted(names)) + b"\0")
```

Keep existing static 15- and 16-name host checks intact and reject mixed variants. The record binds the expected file and names without executing package code. The runtime capability and shutdown behavior require the independent native test.

## Reproduce the standalone test

Use an x64 Visual Studio developer PowerShell session. Set `$work` to a new local scratch directory outside the checkout, `$approved` to the previously verified candidate file and `$headers` to the matching header directory. The following example starts at the repository root and pins this candidate.

```powershell
$pin = 'd9e6034b3df2c5919e6b13d5a89dc1f7da87cda91ca008da5b33a226679c8c8c'
if ((Get-FileHash -LiteralPath $approved -Algorithm SHA256).Hash.ToLowerInvariant() -ne $pin) { throw 'Unexpected controller' }
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
$env:TEMP = $work
$env:TMP = $work
Copy-Item -LiteralPath $approved -Destination "$work\bf_flight.dll"
cl /nologo /std:c++17 /EHsc /permissive- /utf-8 /MT /O2 /W4 /WX "/I$headers" "/DKILN_BF_SHA256=$pin" tests\flight\ControllerModule.cpp "/Fo$work\owner.obj" "/Fe:$work\owner.exe" /link /INCREMENTAL:NO /OPT:REF /OPT:ICF
if ($LASTEXITCODE) { throw 'Compile failed' }
& "$work\owner.exe" "$work\cases"
if ($LASTEXITCODE) { throw 'Owner checks failed' }
```

The [probe](../tests/flight/ControllerModule.cpp) creates a new Unicode path and eight private child processes. It exercises a missing sibling with a valid working-directory decoy, altered bytes, the wrong binary, a locked file, a retained loader reference, an uncommitted synthetic EEPROM, abandoned ownership and repeated cold loads. It tests duplicate cores, wrong-thread calls, a demo, a private tune, OSD glyphs and CPU rasterization. It never starts a listener, loads the game or touches a physical device.

The repeat case compares all 68 bytes of each output against its mode's first trace. It runs the ordinary call and the three virtual modes for 520 ticks each, repeating each 16 times. Source profile bytes and timestamps must stay unchanged after seeding. Compare process handle count and private commit after cycles 8 and 64. The endpoint must have no additional handles and at most 2 MiB of additional private commit. This finite regression does not establish an unlimited lifetime.

## Isolated results

The eight child cases passed with x64 MSVC, the pinned controller above and header SHA-256 prefix `18C5A026485A9629`. The following rows come from separate processes. The checked-in test uses 64 cycles. Two additional scratch builds increased the cycle count, with 32-cycle sampling on the longest run. All traces repeated exactly and the synthetic profile stayed unchanged.

| Cold cycles | Ticks produced | Handles at 8 / peak after 8 / end | Private KiB at 8 / end |
| ---: | ---: | ---: | ---: |
| 64 | 33,280 | 68 / 68 / 68 | 1,368 / 1,624 |
| 256 | 133,120 | 68 / 68 / 68 | 1,340 / 1,892 |
| 512 | 266,240 | 68 / 68 / 68 | 1,332 / 2,136 |

The longest run's final six samples, cycles 352 through 512, each reported 2,136 KiB. These measurements describe the isolated probe process. An integrated simulation also allocates scene, history and presentation data.

A separate small DLL fixture exercised the containing-module lookup. With the approved controller only beside the executable and in the working directory, the fixture returned `BF_IO`. With the same controller beside the fixture in a different Unicode directory, acquisition and release succeeded. Static inspection of the probe EXE and that fixture DLL found one correct record per image, no controller import and no delay imports. This check did not load a production game.
