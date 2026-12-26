# Shutting down a virtual controller

ABI 1 retains the existing flight API and adds two named exports. Link all 18 functions by name because their sorted ordinal numbers can change. [The public header](../firmware/bf_flight.h) defines `BF_HAS_SHUTDOWN`.

- `bf_can_reload()` reports the build capability without creating a controller. Only the opt-in Win64 build returns 1. A missing export or 0 requires a resident controller.
- `bf_shutdown()` is the last call before the sole owner releases its module reference. It performs no file I/O, joins no threads and never unloads a DLL itself.

Use `bf_reset()` for an ordinary resident restart and `bf_close()` for profile changes. See [Cold restart](Cold-Restart.md) for exact replay and [Acro reset](Acro-Reset.md) for flight behavior on an ordinary reset.

## Ownership

1. Check the trusted image identity, ABI, complete export set and capability before attempting a reload. The first call using controller state records the owner thread. Serialize calls and keep the original profile locked.
2. Pause flight and input. Finish any callback, step, setting preview or display access. Stop Configurator normally and verify that the port is zero. Nothing may borrow a controller string, address or state reference across unloading.
3. Call `bf_close()` on the simulation owner. This disarms, stops services and attempts the final save. Call `bf_shutdown()` on that same thread outside the loader lock.
4. On `BF_OK`, discard every callable address and never invoke that mapping again. Release only the owned reference, then confirm the module is absent. Refuse the retry if another reference keeps it resident.
5. On refusal keep the controller mapped, retain the lock and inhibit flight. `BF_BUSY` indicates an active controller, a remaining service or a different owner. `BF_IO` indicates a pending image and requires the recovery procedure below.

Successful terminal shutdown releases the controller, its in-memory settings and both glyph atlases. No DLL-static destructor performs controller cleanup. Windows paths use strict UTF-8 conversion and wide filenames. Fixed reads require the expected length and byte count. The import parser splits on LF while preserving blank rows, CRLF and the unterminated last line. These choices avoid leaving per-thread resources behind after unloading.

## Recovering a failed save

An unsuccessful EEPROM write leaves its validated image and original directory in memory. An offline controller with pending state refuses every `bf_open`, including a demo and the same profile. A failed shutdown probe never commits or discards it.

- Keep the same owner and profile lock. Restore write access at the **original destination**. Resolve external changes before continuing. A first save refuses to replace an EEPROM that appeared while the write was blocked.
- Call `bf_close()` again on the owner to retry only a previously attempted, failed write. Calling close after an unrelated setup error cannot commit partial initialization. A rejected settings import keeps its existing rollback behavior.
- Call `bf_shutdown()` and inspect its status. Only `BF_OK` permits release. If writing is still blocked, retain the mapping and show the failure. Never switch to another profile to bypass a refused save.

The retry depends on exclusive profile ownership. A separately modified, deleted or replaced profile invalidates any recorded replay. Validate both the file fingerprint and the selected layout when restoring a flight.

## Builds and checks

The default build keeps compiler-specific cleanup off. Use a previously prepared, trusted local work directory for the opt-in target.

```powershell
& .\firmware\Build-Firmware.ps1 -WorkDir $work -Jobs 2 -ExperimentalStaticCleanup
python -B firmware\tests\acro_reset.py --dll "$work\b\bf_flight.dll"
python -B firmware\tests\shutdown.py --dll "$work\b\bf_flight.dll" --work $work --bounded --cycles 256
```

For the resident build, omit `-ExperimentalStaticCleanup` and run [shutdown.py](../firmware/tests/shutdown.py) without `--bounded`. The resident test expects capability 0 and never cycles that image in the same process. The build script also runs the Acro and shutdown checks under `-Verify` and adds the cold replay check only for the opt-in build.

The private Win64 MinGW runtime allocates a C++ exception reserve at mapping time. The approved static configuration calls the private GNU symbol `__gnu_cxx::__freeres` exactly once on successful terminal shutdown, after controller destruction. Even a mapping used only for capability checks needs shutdown before intentional release. The target checks architecture, compiler, headers and runtime versions. The build script rejects shared GNU runtime imports. Changes to the compiler or linkage require separate qualification. Never use this cleanup with a shared runtime or an outstanding call, exception or callback.

## Isolated 0.9 evidence

Both builds used the verified 0.8.1 virtual firmware dependencies and preserved its Acro reset. The measurements used 64-bit Windows, synthetic local profiles and a closed listener. The firmware target was compiled offline with CMake and the pinned toolchain. The live Configurator, host and final game package have separate checks.

| Build SHA-256 prefix | Capability | Result |
| --- | ---: | --- |
| `7b08773d563511d9` | 0 | Resident guards, Acro and storage recovery passed. |
| `7af87ddb8869b093` | 1 | 256 checked profile cycles and 133,120 steps passed. Handles stayed at 134. Private commit fell 424 KiB and working set rose 8 KiB from cycle 8 to 256. |

Each build passed 483 MSVC assertions and 52,674 one-millisecond steps, all 18 named imports and the four Acro reset probes. The isolated fault tests blocked a first save and a subsequent change to the analog layout. Repeated shutdown probes, wrong-owner close and attempts to open other profiles preserved the pending image. The original owner recovered both writes, retained an 860 degrees/s roll setting and left an intervening file untouched. The tests also covered malformed UTF-8, damaged images, Unicode paths and import line endings.

The checked soak requires no handle growth and permits at most 2 MiB of private commit growth after cycle 8. A finite soak cannot establish indefinite stability.
