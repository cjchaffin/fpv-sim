# Repeat a flight section

Retry repeats the command history of the **current live launch** through the native simulator. It is available only to a paused free flight with a valid in-memory journal. The displayed DVR can show interpolated moments, but retry always snaps backward to a real recorded command boundary. A saved or imported recording cannot drive the aircraft.

## Integration

Use one [Retry.gd](../game/practice/Retry.gd) object for the current flight. Skip guided lines, labs, saved playback and any controller session with a listener. Keep the active aircraft, map, setup, firmware and binding to the same KilnCore unchanged. Never start a retry while firmware changes are pending.

Live launch and retry both use `core.reset_practice(spawn, yaw)` once. Native code checks for pending changes, starts a fresh owned virtual controller and performs the same pad reset as a new flight. Independent Acro uses that pad reset without a controller. A false result leaves the core inhibited. Keep flight unavailable until a fresh launch succeeds. Never substitute a warm reset, retry with a different controller or tick the failed core.

1. After the host validates the launch pad and the live practice reset returns true, call `begin(core, identity, spawn, yaw)` with the exact launch vector and yaw in radians. It requires tick zero and an unarmed aircraft. Check the Boolean result. Then call `core.select_mode(mode)` and check its result too. Select 0 for explicit Acro when virtual level ranges are enabled, otherwise −1. Invalidate if mode selection fails.
2. After **every** live `core.tick(dt, channels, sampled.armed, false)` call `capture(state, channels, sampled.armed, requested_mode, aux_position)` with the resulting telemetry. Use the actual pre-delay channels passed to the solver, including neutral commands sent to disarmed firmware. Pass the interlock output, which can differ from the firmware's armed flag during startup. Supply the mode request as −1 for disabled, 0 for explicit Acro, 1 for Angle or 2 for Horizon and AUX2 as 1000, 1500 or 2000. Skip frames in which the solver does not run. Repeated tick numbers add no entry.
3. Call `interrupt()` beside each live `core.interrupt()`, including pause, focus loss, stick menu and interrupted arming. This retains the input delay flush even when no simulation tick advances. Do not tick the paused aircraft while waiting for fresh arming.
4. Call `invalidate(reason)` **before** rebuilding the world, changing the aircraft, tuning the controller, opening the App or changing setup. In live flight this releases retry memory without touching simulation. Start another journal only after the next full launch reset.
5. Offer retry only while paused and `valid` with `0 <= snap(cursor_ms) < end_tick`. Cursor values are absolute simulation milliseconds. The displayed moment and the offered command boundary may differ by a frame. `snap` returns −1 for an invalid, empty or out-of-range selection. Tick zero is a valid fallback before the first complete command.
6. Call `start(identity, cursor_ms)` once. While `working`, suppress normal input, audio and physics updates and call `step(identity, 2500)` once per frame. It returns true only while more work remains. Show `progress` and `target_tick`. The first update performs one indivisible native reset. The loop yields between full commands after the requested microsecond budget, clamped to 1–8000. A command can run up to 100 physics ticks, so the budget is a soft limit. Use `cancel()` on focus loss or cancellation.
7. On `ready`, read `state`, `mode` and `aux_position`. Stay paused. Discard queued arm edges, reset keyboard and audio state, and start a fresh DVR at the returned state. The native craft already holds the exact powered or disarmed pose. The retry object has called `core.interrupt()` and discarded future commands. Set `pending_hold` from `state.armed` and require the normal fresh low-throttle, centered hold and explicit arm edge before any further powered flight. Keep the existing journal for the new branch. Do not call `begin` at the restored tick.
8. A rejected restore or cancellation clears the journal and interrupts the gate. A failed cold reset, changed controller, unexpected reset pose or failed initial mode selection stops before any replay ticks. During ordinary cancellation or later replay divergence, an offline core receives eight neutral unarmed milliseconds with the override disabled, followed by a second interrupt. Display `error`, keep the flight paused and require a full reset. Never resume a partial replay. If the core disappears or a listener is active, keep the flight unavailable until that session is closed and a fresh launch succeeds.

## Identity and checks

Required identity fields are a nonnegative integer `location`, nonempty strings `pad_id` and `aircraft_id`, and the full nonempty `spec` dictionary passed to the simulator. Supply `mode_ranges` for virtual switch mappings. Optional `site_revision` and `controller_revision` should change on a rebake, reopen or any hidden settings edit. All supplied fields are copied deeply and compared at retry start and on each update. Use only values, with no live objects, pilot data or unrelated preferences. The host owns invalidation for any change it cannot represent in this identity.

The engine binds to the live core and checks stable values from `firmware_state()` before and after the reset, then on each replay update. These include connection, profiles, rates, PID settings and battery thresholds. The settings comparison excludes dynamic mode flags, battery state and arming messages. Missing active profiles or a reported native reset error block retry. The fresh launch must match the original tick-zero state before the explicit mode is selected.

Each advancing frame stores a SHA-256 digest over the applied channels, arm request, requested mode, AUX2 position, interrupt marker and numeric flight telemetry. This includes unrounded rate targets, actual mode flags, drive, motor, RPM, rates, camera and body pose, delay values, battery, contacts and drops. Even a subnormal binary32 rate change invalidates the replay. The original pre-delay input drives the controller again. No recorded pose, velocity, RPM or battery value is assigned to the solver.

A failed launch identity or incomplete command disables capture. During a restore any identity, settings, command, launch, endpoint or timing mismatch requires reset. The same applies to a depleted target, an external tick, a second retry request or interrupted replay. UI strings, audio and controller internals unavailable in telemetry cannot be compared. Strict endpoint checks detect the first observed difference.

## Lifetime and cost

The journal closes after **300,000 executed ticks or 150,000 advancing frames**, whichever comes first. The limit includes time spent idle and disarmed, since the physics and firmware continue to run. A paused flight consumes no history. Once over the cap, the buffers are released, live flight continues and a new launch reset is needed for retry. A prefix cannot be dropped safely because replay reconstructs the entire flight from launch. The DVR can retain a shorter window independently.

Each row uses 64 bytes in pages of 512. The maximum row buffer allocation is 9,601,024 bytes, plus small object and dictionary overhead. Two minutes at 165 advancing frames per second use 1,277,952 bytes. Branching trims later pages and clears unused rows in the last retained page.

## Headless check

Use a new private directory outside the checkout. Copy the release console engine and sibling executable into `engine`. Use the following files at the same relative paths for the script-only and full checks.

- `game/catalog/Catalog.gd`, `game/catalog/PartsData.gd`
- `game/practice/Recording.gd`, `game/practice/Retry.gd`, `tests/practice/RetryCheck.gd`

For the full check, add the matching native host and virtual firmware DLLs in `game/bin`, copy `game/kiln.gdextension` and create `game/.godot/extension_list.cfg` containing `res://kiln.gdextension`. For the script-only check, omit these native files and use `--journal-only` instead of `--long --limits` below. Both checks need a minimal `game/project.godot`.

```ini
config_version=5
[application]
config/name="KilnRetry"
config/use_custom_user_dir=true
config/custom_user_dir_name="KilnRetry"
```

Run in a new PowerShell process with its working directory set to the private root. The runner refuses a non-headless engine, reused user directory or redirected profile outside the expected temporary root.

```powershell
$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$run = Join-Path $root ([guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run | Out-Null
foreach ($name in 'APPDATA','LOCALAPPDATA','HOME','USERPROFILE','TEMP','TMP','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME') {
    $path = Join-Path $run $name
    New-Item -ItemType Directory -Path $path | Out-Null
    [Environment]::SetEnvironmentVariable($name,$path,'Process')
}
$env:KILN_RETRY_ROOT = Join-Path $env:APPDATA KilnRetry
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
& "$root\engine\Godot_v4.8-stable_win64_console.exe" --headless --audio-driver Dummy --path "$root\game" --log-file "$run\engine.log" --quit-after 120 --script "$root\tests\practice\RetryCheck.gd" -- --long --limits
if ($LASTEXITCODE) { throw "Retry fixture failed with $LASTEXITCODE" }
$log = Join-Path $run 'engine.log'
if (Select-String -LiteralPath $log -Pattern '^(SCRIPT ERROR|ERROR|WARNING|EXCEPTION|RETRY FAIL|RETRY failure)') {
    throw 'Check the engine log'
}
if (-not (Select-String -LiteralPath $log -Pattern '^RETRY (script )?PASS \d+ checks 0 failures$')) {
    throw 'Missing retry result'
}
```

The script-only probe injects a refused reset, changed settings, wrong origin, reported error, failed mode selection, early cancellation, invalid telemetry and output drift. It checks that one reset suffices, failed launches issue no replay ticks and a second retry keeps the original launch.

The full fixture builds its own level decks and uses an isolated virtual controller. It covers fixed and irregular timing, dropped ticks, interrupted queues, fresh low-throttle arming, cancellation while powered, identity changes and Independent Acro. Banked Angle and Horizon must match, including the mixed-mode branch. The 37.5 m deck adds a calm settling period and 120 ms of both control and camera delay. After restoring in the air, the test pauses, rearms, starts a new branch, retries that branch and restores the original pad hold. A snapshot taken before branching keeps its own samples, first arm and cursor. A powered branch cannot supply a new first arm for a ghost.

Two rejection tests queue a retry, then either start an uncommitted site build or hold the synthetic controller file open for writing without changing its contents. Both must inhibit the native core. The fixture challenges that interlock directly and verifies that a fresh launch can recover. It checks the controller image and modification time at the end. It never uses a pilot profile or physical receiver. The optional `--long` run tests a nearly five-minute launch. `--limits` exercises the two journal capacity limits.

### Isolated results on 2026-12-26 UTC

The Godot 4.8 script probe passed 136 checks, including rejection of a `1e-40` change in a single raw target axis. The occupied-profile and missing-native-host checks each exited with code 2.

With Windows host `095af5ed822b93bb` and virtual firmware `7af87ddb8869b093` (SHA-256 prefixes), a full `--long --limits` run passed 267,321 checks and exited with code 0. The count varies with replay slice scheduling. The banked Horizon branch reached Angle at tick 4,579, then restored tick 750. The raised deck restored ticks 3,200, 3,440 and 2,000. Both native rejection cases left the aircraft disarmed with zero drive and no tick advancement. An intentionally wrong command produced the expected divergence at tick 470. Both capacity tests accepted the final allowed row and discarded the journal on the next advancing frame.

The long restore reached tick 298,599 with 49,164 recorded rows and 3,178,496 bytes of command pages before branching. The first retained DVR sample was already tick 178,612. This run used 1,244 unpaced calls in 3.27 seconds. Across the suite, capture averaged 17.85 µs, the longest reset took 74.69 ms and the longest replay slice took 12.68 ms with a 2.5 ms budget. These are headless timings on one machine. A UI calling `step` once per frame needs that many frames to finish, and a single reset or command can exceed the budget.
