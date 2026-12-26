# Quay circuit

Choose **Quay circuit** on the Estuary map to fly one clockwise lap from **Foundry quay**. The stock K5 covers about 1.54 km in 90 seconds. It finishes airborne above the same launch, looking north toward Copper span.

## Fly the four crossings

Climb before pitching forward. Each lane has five overhead spans. At about 72 km/h the far opening should stay almost still in the centre of the view as the first frame grows around it. The third span marks the cut. Keep flying straight through the last two frames before banking right.

| Crossing | Heading | First frame | Over the cut | Fifth frame | Next turn |
| --- | --- | ---: | ---: | ---: | --- |
| Copper span | North | 6.307 s | 11.305 s | 16.305 s | Turn east toward Sail loft |
| Fan bridge | East | 26.802 s | 31.801 s | 36.801 s | Turn south toward Beacon steps |
| Beacon lock | South | 47.298 s | 52.297 s | 57.297 s | Turn west toward Sluice house |
| Tide lift | West | 67.794 s | 72.793 s | 77.793 s | Turn north to Foundry quay |

Look for copper cables on the first crossing, white ribs on the second and counterweights on the last. Beacon lock has two extra yellow hoops, one on each side of the cut. Fly through their lower halves at the same height as the rest of the straight. The replay crosses them at 51.097 and 53.497 seconds.

Each turn begins beyond the fifth frame. Ease off, bank right and feed in yaw until the next crossing comes into view. Roll level as the frames line up. If you miss the turn, follow the open lane beyond the last frame and slow down before circling back. On the last turn, start braking as you bank and level the quad over the quay.

## How the replay works

This is an original simulated flight. A virtual pilot used telemetry during offline rehearsals to tune a rounded square with 35 m turn radii, a 6.5 m crossing height and a gradual stop. The replay contains 997 timed holds of normalized roll, pitch, yaw and throttle, plus 32 guidance cues. The guide supplies stick inputs only. Betaflight and the flight model determine the motion. The tape requests arming at 300 ms and applies throttle at 400 ms. The stock K5 starts with a full pack, a 25° camera and still air.

## Verification

Set `$work` to the absolute local work directory containing the expanded firmware import. From the source tree, run `python -B tests/site/estuary_circuit.py "$work"`. The default project is `sim-bf`. Use `--project` for another expanded project under the same work directory and `--godot` to select the Godot 4.8 executable. The test uses a temporary profile, dummy audio and the volatile virtual controller.

The independent reference feeds the holds into the controller one millisecond at a time. It checks the 20 crossing planes, solid structure above each opening, both hoop rims, direction of travel, camera alignment, four right banks and the final hover. It sweeps each segment at a radius of 0.20 m from 800 ms, increasing to 4.80 m at 3 seconds. It compares the replay against the reference at 30, 60, 120 and 144 Hz, in 47 ms steps and with irregular 3–47 ms steps.

The [combined waterfront](Estuary.md) passed the same checks at 20 spans, two hoops and four bends. Both interrupted restarts and 38,569 frame comparisons passed on `15e621caaadecc05`. See [flight contacts](Estuary-Contacts.md) for the independent replay.

### Earlier isolated run

On 26 December 2026, the isolated headless run used Godot 4.8 and seed 198604. SHA-256 prefixes identify the Estuary map (`647135aabd1b4729`), host (`3ba1613c4da2f199`) and virtual Betaflight library (`6d6a2959312e55c3`). The scratch loader added the Estuary key and omitted rendering resources. The exercise covered simulation and collision only.

- All 93 site probes and four pad checks passed against 51,932 solid triangles. In a disposable copy with collision disabled on the first beam, those checks still passed. The route test caught the missing beam at 6.307 seconds.
- All 38,569 sampled frame poses and six final states matched the independent 90,000-tick reference. Two interrupted runs rejected stale playback clocks and reset successfully.
- The horizontal track measured 1,539.22 m. Maximum deviation from the nominal rounded square was 0.18 m. The finish was within 3 mm of the hover target, moving at 0.0021 m/s.
- A separate native contact audit raised the scratch route duration cap to 180 seconds. All 501 solver contacts were pad support, ending at 447 ms. There were no rotor contacts. From three seconds onward the smallest clear radius was about 5.31 m, at the first Beacon lock hoop.
