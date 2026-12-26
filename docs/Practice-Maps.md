# Practice across maps

Open a recording or [launch spot](Spots.md) from Practice. **Stay** and **Esc** cancel the switch. During a flight, **Switch map** ends the current attempt. A recording opens for review. A saved spot starts a new disarmed attempt on the validated surface. Reset repeats that spot until you return to the hangar.

A ghost follows its original stock pad. From the hangar, selecting the ghost also selects that pad. During a paused flight you can review a recording made at a different pad without losing your current ghost. To compare with the other recording, return to the hangar first.

If the destination map cannot load, the previous map remains available. After confirming a switch from pause, you can review the previous attempt under **Last flight**. The confirmation already ended that run. After two quick resets, **Last flight** retains the last armed attempt, including one from a saved spot. **Current flight** shows the fresh attempt. The [recorder](Recorder.md) tracks whether a flight ever armed independently of whether its start qualifies for a ghost.

## Repeat the integration check

Use the [navigation fixture](../tests/practice/NavigationCheck.gd) in two disposable copies of the same staged Windows QA project. Keep both copies, profiles, logs and temporary files under a local scratch directory named `work`. Use an approved virtual-only host and the staged test dependencies, including `SetupTest.gd`, `PilotTest.gd`, the practice scripts, the native extension and real site data. Never modify a pilot installation or an existing profile.

1. In each disposable copy, put the fixture at `practice/PracticeTest.gd`. This uses the existing practice test entry point. Include all sites in the first copy. Omit only `Estuary.site` when creating the second copy.
2. In a temporary PowerShell session set `$work` to the absolute scratch directory, `$godot` to the Godot 4.8 console executable, and `$full` and `$missing` to the two project directories. Keep one process running at a time.
3. Run the pair below with a new profile name. Keep the same profile between launches. The second process checks the build and SHA-256 receipt for all three recordings and both spots before starting, then verifies the virtual controller settings.

```powershell
$id = "nav90-" + [guid]::NewGuid().ToString("N")
$env:APPDATA = Join-Path $work "$id\roaming"
$env:LOCALAPPDATA = Join-Path $work "$id\local"
$env:TEMP = $work
$env:TMP = $work
$env:KILN_SHOTS = Join-Path $work "$id-full"
New-Item -ItemType Directory -Path $env:APPDATA,$env:LOCALAPPDATA,$env:KILN_SHOTS | Out-Null
& $godot --headless --audio-driver Dummy --path $full --log-file "$env:KILN_SHOTS\session.log" -- --test-practice
if ($LASTEXITCODE -ne 0) { throw "Fresh navigation failed" }
$env:KILN_SHOTS = Join-Path $work "$id-missing"
New-Item -ItemType Directory -Path $env:KILN_SHOTS | Out-Null
& $godot --headless --audio-driver Dummy --path $missing --log-file "$env:KILN_SHOTS\session.log" -- --test-practice --restore-practice
if ($LASTEXITCODE -ne 0) { throw "Map recovery failed" }
```

Require `KILN_NAVIGATION fresh` and `KILN_NAVIGATION missing` with `PASS` in the respective logs, plus zero exit codes and no script errors. An ineligible profile returns code 8 before the hangar opens.

## Observed in the 0.9.0 QA candidate

The headless run used the stock K5 with synthetic keyboard and menu input. The native host and virtual controller SHA-256 prefixes were `095AF5ED` and `7AF87DDB`. The fresh process passed 275 checks. The second passed 145 with Estuary absent.

| Saved start | Origin in metres (X, Y, Z) | Heading | Where verified |
| --- | --- | --- | --- |
| Northbank, Apron | 0.0013, 0.072, 66.0262 | 19.17° | From a paused Estuary flight and after the missing-map test |
| Estuary, Terminus | −1900.026, 0.072, 200.0013 | 109.17° | On Estuary and from Northbank |

The fixture checks the actual collision tree at each launch with a support ray, a body sweep and 20 motor sweeps over five wheelbases. It verifies the rotated centre of mass, heading, disarmed reset and a 1.45 m clear climb. The three recordings each contained 133 samples spanning 1,320 simulated milliseconds. The Terminus ghost matched the live clock at 1,000 ms.

Both cancellation paths preserved the paused pose and ghost. A second click at Delete after the confirmation appeared selected Keep for both file types. Failed map loads from the hangar and pause preserved the hangar file, controller settings, recordings and spots. With two resets, the stock and custom Last flight buttons both returned the 1,000 ms armed attempt while Current flight returned the 120 ms idle segment.

These tests cover two maps and specific clear launch points. They do not assess rendered appearance, physical controls, performance, or all possible damaged map files.
