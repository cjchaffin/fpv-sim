# Returning to flight after rewind

Press **J** in flight to pause and open the current recording. Use **J** or **Esc** to close the recording. You return to Pause. Choose **Resume** or press **Esc** or **Enter** to return to the controls.

For an armed frame, release **Space**, centre roll, pitch and yaw, and lower the throttle. Put a bound arm switch fully OFF. Hold centre and low throttle for 200 ms of valid input. Wait for the ready prompt. If you bound a switch, move it to ON. Otherwise press **F** once. A key held across the pause, key repeat and an early press cannot release the held aircraft. Once flying, use **Space** again to pick up keyboard throttle. A fresh **F** press can disarm.

## What moves

- Scrubbing or playing the recording moves the review camera. The live aircraft, flight clock and motor audio remain stopped.
- Retry uses the current flight’s input history. It snaps to the last recorded command boundary at or before the selected time. The virtual controller reconstructs the flight up to that point. A successful retry returns to Pause with that pose, velocity and battery state.
- An armed frame retains its recorded telemetry during the hold. The live input gate starts disarmed. Physics and motor audio wait for a fresh arm command. The new recording starts on the restored frame with delayed inputs cleared.
- A disarmed frame stays unpowered. Once you choose Resume, gravity and momentum apply immediately. A disarmed aircraft in the air can fall before you arm.
- Focus loss or a live frame gap over 250 ms pauses flight. If the radio disconnects, reconnect and rescan before flying again. There is no automatic keyboard takeover.
- **Esc** during retry cancels it. Losing focus during reconstruction also cancels it. A canceled or failed retry cannot resume a partial reconstruction. Press **R** for a fresh launch, or return to the hangar. If the controller cannot be reopened, resolve that problem before flying.

## Isolated transfer check

The [transfer check](../tests/practice/TransferCheck.gd) uses the existing `--test-practice` entry point. It needs a disposable copy of an imported Godot project with Northbank and the matching virtual Betaflight host and library. Copy the check over `practice/PracticeTest.gd` **only inside that disposable copy**. Leave the original test and game intact.

Use a new local scratch directory named `work`. Set `$game` to the absolute path of the disposable imported copy, `$engine` to the matching Godot console executable and `$work` to that scratch directory. The example starts in the project checkout. Run it in a temporary PowerShell session.

```powershell
Copy-Item -LiteralPath tests/practice/TransferCheck.gd -Destination "$game\practice\PracticeTest.gd"
$run = Join-Path $work ("transfer-" + [guid]::NewGuid().ToString("N").Substring(0,8))
$env:TEMP = $env:TMP = $run
$env:APPDATA = Join-Path $run "roaming"
$env:LOCALAPPDATA = Join-Path $run "local"
$env:KILN_SHOTS = Join-Path $work "shots"
$env:KILN_TRANSFER_ROOT = Join-Path $env:APPDATA "KilnFPV"
New-Item -ItemType Directory -Path $env:APPDATA,$env:LOCALAPPDATA,$env:KILN_SHOTS -Force | Out-Null
Set-Location -LiteralPath $run
& $engine --headless --audio-driver Dummy --path $game --log-file "$run\engine.log" --quit-after 180 -- --test-practice
```

Require exit 0, a `KILN_TRANSFER` pass, a `KILN_SETUP` pass and no script or engine errors. A second invocation with the same profile should return 8 before loading the hangar. The fixture checks the expected isolated profile location and rejects an existing hangar. The nonempty `KILN_SHOTS` path keeps startup on the synthetic input path.

### Coverage and limits

The 0.9.0 headless test passed 286 checks per run on fresh Northbank profiles. It used Godot 4.8, host `095AF5ED` and virtual firmware `7AF87DDB`. It compared native telemetry, recording counts, flight time, audio state and the saved controller tune. It covered J, held inputs, early and repeated arm presses, focus changes, 251 ms gaps, powered and unpowered restores, a second branch, and cancellation under virtual Betaflight and Kiln Acro.

With 120 ms input and video delay, the positive control delivered the queued roll before rewind. Replaying to the earlier frame and rearming held the roll setpoint below 1 degree per second for the next 180 ms. Canceling a powered reconstruction or changing its identity ran eight neutral ticks without increasing powered flight time. An invalid launch position exercised native reset refusal with zero extra ticks. Each rejected retry cut motor commands and blocked Resume.

Synthetic key events use Main’s fixture path. The receiver adapter injects connection status and already-decoded bound-switch outcomes. Analog values and unbound F presses use the native interlock. This verifies how the game responds to those outcomes. It does not test USB, hardware timing, physical switch decoding, the native bound-switch edge detector or visual rendering.
