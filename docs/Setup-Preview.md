# Aircraft orientation and motor order

Open **Controller → Setup** to inspect the selected virtual aircraft. The camera starts above and behind the level reference position. The amber pointer marks the nose. The four labels track the motors as the model turns.

1. **Follow sim** shows the simulated body attitude. The aircraft can be resting on a pad with a nonzero heading. The FPV lens angle and optional picture delay have no effect on this view.
2. **Level** resets the preview to zero roll, pitch and yaw. Press the right arrow beside **Roll** twice. The right side should drop by 30°. The **Preview only** label identifies an independent pose.
3. Try **Pitch** and **Yaw**. Each right arrow adds 15°. Positive pitch tips the nose down. Positive yaw turns it right. The left arrows reverse these changes.
4. **Top view** moves the camera above the model. **3D view** brings the camera back. Choose **Follow sim** to restore the current simulated attitude.

The controls change only the preview. They do not arm, move or calibrate the aircraft, command individual motors, or write a tune. Leaving Setup discards the preview pose. If the orientation is unavailable, the panel shows **No sim pose** and a level reference until a valid reading returns.

## Reading the mixer

The fixed **Quad X** diagram always looks down with the nose pointing up the page. Compare it to the model by pressing **Level** and **Top view**. CW means clockwise and CCW means counterclockwise as seen from above.

| Motor | Position on the aircraft | Props in | Props out |
| --- | --- | --- | --- |
| M1 | Rear right, RR | CW | CCW |
| M2 | Front right, FR | CCW | CW |
| M3 | Rear left, RL | CCW | CW |
| M4 | Front left, FL | CW | CCW |

The [virtual controller](../src/Firmware.inc) supplies the props direction for Betaflight. The arrows show the configured spin sense, even at rest. Unknown settings suppress the arrows. The order follows the simulator's [flight model](../src/flight/Flight.hpp) and [Quad geometry](../game/aircraft/Quad.gd).

## How the angles are calculated

The [viewer](../game/aircraft/SetupView.gd) reads the body-to-world quaternion from [simulation telemetry](../src/Kiln.cpp), falling back to the last body state when the telemetry has no orientation field. It rejects nonfinite or degenerate quaternions. A separate [Studio](../game/Studio.gd) viewport draws a copy of the selected model, including the frame, optics and accessories.

Body axes are +X right, +Y up and −Z forward. Positive yaw, pitch and roll rotate about −Y, −X and −Z respectively, composed in that order. Follow mode applies the quaternion directly. Near a vertical pitch, multiple sets of roll and yaw values describe the same pose. The angle readouts can therefore change abruptly while the model stays continuous.

## Check the math without a controller

Use the project's portable Godot 4.8 on Windows. From the checkout, set `$work` to the absolute local work folder outside the repository. This creates a new two-script project, redirects profile and log files, and runs the [synthetic check](../tests/pilot/SetupViewCheck.gd) with the headless display driver.

```powershell
& {
    $base = Join-Path $work ('setup-' + [Guid]::NewGuid().ToString('N').Substring(0, 8))
    $game = Join-Path $base 'game'
    $saved = @{}
    try {
        foreach ($name in 'APPDATA','LOCALAPPDATA','TEMP','TMP') {
            $saved[$name] = [Environment]::GetEnvironmentVariable($name)
            $dir = New-Item -ItemType Directory -Path (Join-Path $base $name) -Force
            [Environment]::SetEnvironmentVariable($name, $dir.FullName)
        }
        New-Item -ItemType Directory -Path (Join-Path $game 'aircraft') -Force | Out-Null
        Copy-Item game/aircraft/SetupView.gd (Join-Path $game 'aircraft')
        Copy-Item tests/pilot/SetupViewCheck.gd $game
        'config_version=5' | Set-Content (Join-Path $game 'project.godot') -Encoding ascii
        $engine = Join-Path $work 'engine/Godot_v4.8-stable_win64_console.exe'
        & $engine --headless --audio-driver Dummy --path $game --script res://SetupViewCheck.gd --log-file (Join-Path $base 'check.log') --quit-after 120
        if ($LASTEXITCODE -or -not (Select-String -Path (Join-Path $base 'check.log') -Pattern 'SETUP_VIEW PASS' -Quiet)) {
            throw 'Setup preview checks failed'
        }
    } finally {
        foreach ($name in $saved.Keys) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
    }
}
```

The minimal run prints `model=false`. It checks axis signs, 1,728 compound orientations, preview and follow behavior, motor order, both spin directions, hit targets and missing telemetry. To include the real viewport, run the same script in a disposable copy of an imported game project with its matching font resources. With `model=true`, the fixture also compares the projected motor labels against the camera in the angled view, during the transition and directly overhead. This test does not measure GPU appearance or interact with a physical device.

## Isolated results · 26 December 2026

Godot 4.8 passed 3,753 checks in the two-script project and 3,772 with Studio and Quad present. The geometry run staged the bundled Barlow font as a local font resource. The projected hubs matched the camera within 0.01 pixel in all three views. A separate headless drawing fixture used the deck's text and button routines and the bundled fonts. All 816 labels in 24 draws fit at 1600 × 900, 1600 × 1000, 1600 × 1200 and 2100 × 900 logical pixels. These checks cover layout and transforms. The integrated controller menu still needs a rendered inspection on each release candidate.
