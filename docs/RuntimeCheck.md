# Checking the Win64 runtime

Run this from the checkout with `$stage` set to the folder containing `Kiln.exe`. [RuntimeCheck.py](../tests/RuntimeCheck.py) also works as a standalone file with Python 3.10 or later. It reads the package without starting the game, loading DLLs, contacting the network or opening a pilot profile.

```powershell
python -B tests/RuntimeCheck.py --stage "$stage" --strict-paths
```

For a dependency report on older builds, omit `--strict-paths`. Both modes check the same load declarations. Strict mode also rejects detected developer path text and named CodeView symbol records.

## What the check establishes

- The Win64 executable and both DLLs list only reviewed Windows DLLs and API contracts, plus the bundled firmware. The check examines ordinary and delay imports. A new module name fails even if installed on the build machine.
- The exported pack declares `kiln_init` and `res://bin/kiln.dll`. The desktop package carries `kiln.dll` and `bf_flight.dll` beside the executable. The host imports the 15 firmware functions by name, and the firmware exports that same set.
- The pack contains the main scene remap, key scripts and generated terrain resources. The optional App ZIP and compressed `BuildInfo.gdc` must match one complete pair recorded for the local releases or the [independent builds](Building.md#reproducing-040). A different pair needs review, including legitimate rebuilds. This is a byte comparison. The checker does not interpret the compiled script.
- [PackageAudit.py](../tests/PackageAudit.py) separately covers the full resource inventory, checksums, licenses and companion assets.

## Evidence and limits

Stage `kiln-041-a` passed the dependency check with 44 distinct Windows names and no delay imports. Neither a separate Godot editor nor compiler support DLLs appeared in the declared imports. The host uses the static C++ runtime. Windows runtime and Universal CRT contracts remain in the import lists.

That stage failed strict mode on four absolute godot-cpp header paths in `kiln.dll`. They were diagnostic strings, separate from the DLL names. [The build](../tools/build.py) now passes relative binding include directories. Both `kiln-041-b` and `kiln-041-c` passed strict mode with the same import counts and zero matching paths. The text check looks for drive-qualified, narrow source and symbol filenames in `.rdata` and named CodeView records. It cannot rule out every embedded path.

A clean Windows launch and flight still need separate verification. Static inspection cannot establish actual loader resolution, dynamically selected graphics or audio drivers, input device availability, or a writable save directory. The [App](Companion.md) uses an installed browser when explicitly opened. The game checks its ZIP beside the executable. The alternate scratch ZIP path in [Tuning.gd](../game/Tuning.gd) is gated on editor automation.
