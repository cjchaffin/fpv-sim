# Controller profile guard

Practice resets reopen the same saved virtual Betaflight profile. The [host](../src/Firmware.inc) checks the saved files before and after replacing the controller. The [snapshot](../src/ControllerProfile.hpp) includes the bytes and presence of `controller.eeprom`, `hd.osd` and `analog.osd`. A normal in-place settings edit may update the EEPROM. A display change is a separate explicit open.

## What the fixture exercises

[ProfileCheck.gd](../tests/practice/ProfileCheck.gd) uses a fresh local profile with Unicode in its name. It runs the game extension and the approved virtual controller on one simulation thread. It uses no live pilot data, listener, radio, GPU or map. It checks the following sequences.

- Acquire the hangar lock and reject a second owner. Preview a tune without editing. Save PID profile 1, rate profile 2, roll P 62, roll expo 21, a 355 cV warning and an HD voltage position of 2084. Profile numbers here use the zero-based CLI.
- Fly 700 synthetic milliseconds, interrupt while powered and reject a live edit. Cold restart with 35 ms control delay, 55 ms camera delay and an 85% motor limit. Compare the entire telemetry dictionary at the repeated endpoint.
- Save a different analog voltage position of 2085. Reopen HD and verify both layouts, PID, rates, OSD grid size and battery settings across resets.
- Add a bank where none existed. Change one byte, remove or hold each controller file for writing. Move the entire aircraft directory aside. Reject stale edits both before and after a failed reset. Check zero motor commands, stopped simulation time and refused mode selection. Restore the original files and retry.
- Reject an incomplete capture, a damaged incoming or outgoing layout and an obstructed tuning save. Keep recoverable staging data intact.
- Obstruct the first save and an existing layout switch. A pending commit must stay with its original aircraft. A later close cannot replace a newly arrived initial file, a different valid EEPROM of the same length or a missing previously committed image. Restore the original destination and retry with an explicit close. Verify the actual files and a subsequent open. Closing the session alone does not prove a pending write succeeded.
- Switch to a second saved aircraft and then the read-only demo. Reopen the first and verify isolation. Destroy the active owner, verify the files and reacquire the hangar and controller in a new owner.

These checks compare file digests, filenames and Godot modification times at checkpoints. They cover changes between operations, with a writer held open in separate cases. They do not exercise concurrent races during a single native call, semantic validation of every same-size layout, real device I/O or the Configurator connection. See [Controller shutdown](Controller-Shutdown.md) for the separate native lifetime tests.

## Observed results

Two isolated runs on Win64 Godot 4.8 stable each passed **411 checks and 26 successful cold resets**. The host SHA-256 prefix was `972c4fe1688d` and the virtual firmware prefix was `852049740faf`. Both runs left the same files after shutdown.

| Synthetic data | Bytes | SHA-256 prefix |
|---|---:|---|
| Edited EEPROM | 32,768 | `40abaf71798b` |
| Fresh EEPROM | 32,768 | `93977fbfb8de` |
| HD layout | 172 | `159043a8a455` |
| Analog layout | 172 | `6b33933e08c8` |

A separate run with a pre-existing marker refused to start and left the marker intact. The earlier host allowed a stale edit to recreate a missing image. The earlier firmware could replace an unrelated file on retry, truncate a leftover staging file or update the outgoing layout before rejecting a damaged incoming bank. The final pair preserved the files in those cases.

Read the failure message as soon as `reset_practice` refuses. An ordinary `reset_pad` can clear that text while practice remains blocked. Only a successful practice reset or a deliberate controller recovery should permit another flight.

## Reproduce in isolation

Use a fresh PowerShell process in the session's local scratch directory. Set `$repo` to the checkout, `$stage` to an approved isolated game directory containing the paired DLLs, and `$engine` to a portable Godot 4.8 Windows directory. Use a host built for checked cold reload and its matching opt-in firmware. The script refuses a nonempty or mismatched user directory.

```powershell
$work = Join-Path (Get-Location).Path ("guard-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $work | Out-Null
Set-Location -LiteralPath $work
foreach ($key in "APPDATA","LOCALAPPDATA","USERPROFILE","HOME","TEMP","TMP") {
    $dir = New-Item -ItemType Directory -Path (Join-Path $work $key)
    [Environment]::SetEnvironmentVariable($key, $dir.FullName, "Process")
}
$env:KILN_PROFILE_ROOT = Join-Path $env:APPDATA "KilnProfileGuard"
New-Item -ItemType Directory -Path "engine","game\bin","game\.godot" | Out-Null
Copy-Item -LiteralPath "$engine\Godot_v4.8-stable_win64.exe","$engine\Godot_v4.8-stable_win64_console.exe" -Destination engine
New-Item -ItemType File -Path "engine\_sc_" | Out-Null
Copy-Item -LiteralPath "$stage\bin\kiln.dll","$stage\bin\bf_flight.dll" -Destination game\bin
Copy-Item -LiteralPath "$stage\kiln.gdextension" -Destination game
Copy-Item -LiteralPath "$stage\.godot\extension_list.cfg" -Destination game\.godot
Copy-Item -LiteralPath "$repo\tests\practice\ProfileCheck.gd" -Destination game
@(
    'config_version=5'
    '[application]'
    'config/name="KilnProfileGuard"'
    'config/use_custom_user_dir=true'
    'config/custom_user_dir_name="KilnProfileGuard"'
) | Set-Content -Encoding ascii -LiteralPath "game\project.godot"
Get-FileHash -Path "game\bin\*.dll"
& .\engine\Godot_v4.8-stable_win64_console.exe --headless --audio-driver Dummy `
    --path "$work\game" --log-file "$work\godot.log" --script res://ProfileCheck.gd
if ($LASTEXITCODE -ne 0) { throw "Controller profile test failed." }
```

Require exit code zero, a `PROFILE PASS` line and no engine or script errors. Use a new directory each time.
