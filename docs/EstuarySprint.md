# Fan sprint · Estuary

From **Sail loft**, follow the white ribs of **Fan bridge** out and back. The [27.6-second stock flight](../game/lines/EstuarySprint.gd) starts facing east and returns to an east-facing hover over the same pad. The K5 uses a 25° camera, HD virtual Betaflight, a full pack and still air.

## Fly the return

1. **Build speed early.** Pitch forward over the quay. Ease back before the first beam, then keep the stripe centred. Cross under the deck and keep going until the final beam clears the camera.
2. **Turn while still moving east.** Level the quad and yaw right through half a turn. At 10.900 s the camera looks south while the aircraft slides east. The previous 35 ms cover 0.924 m and 10.71° of rotation.
3. **Brake facing the bridge.** Pitch forward on the new heading. The quad reaches its eastern limit near X = 163 m at 12.961 s. Build power as the westward run starts. Ease the pitch again before entering the first opening.
4. **Come back over the pad.** After the fifth opening, level off and yaw left. Face the bridge while braking the westward slide. The line finishes 6.54 m above street level and 3.6 cm horizontally from the start.

## Crossing measurements

The values use the first 1 ms sample at or beyond each plane. X increases eastward. Heights refer to the centre of mass. Speed is the component along the bridge, shown as a positive magnitude in each direction.

| X (m) | East time (s) | Height (m) | East speed (m/s) | West time (s) | Height (m) | West speed (m/s) |
| --- | --- | --- | --- | --- | --- | --- |
| −100 | 3.499 | 6.28 | 30.78 | 22.416 | 6.82 | 31.23 |
| −55 | 4.949 | 6.51 | 31.10 | 20.974 | 6.68 | 31.06 |
| 0 | 6.710 | 6.74 | 31.27 | 19.204 | 6.54 | 31.01 |
| 55 | 8.471 | 6.80 | 31.33 | 17.418 | 6.29 | 30.55 |
| 100 | 9.907 | 6.98 | 31.32 | 15.891 | 6.44 | 28.59 |

The simulated path covered 648.2 m and peaked at 31.37 m/s. After 2.5 s the quad stayed within 0.35 m of Z = −200 m. It travelled about 1.3 cm in the last second and finished at 0.0064 m/s. Count this as one out-and-back line through the same five openings when assessing route density.

## Verification

The [combined waterfront](Estuary.md) retained all ten passages. The integrated check on `15e621caaadecc05` matched 16,280 scheduled samples and passed two interrupted runs. See [flight contacts](Estuary-Contacts.md) for the independent replay.

### Earlier isolated run

On 26 December 2026 UTC, Godot 4.8 ran the virtual host headlessly on Windows. SHA-256 prefixes identify the inputs.

| Input | SHA-256 prefix |
| --- | --- |
| Estuary.site | 647135aabd1b4729 |
| Ordered collision vertices | 6761a836635a6570 |
| Native host | 3ba1613c4da2f199 |
| Virtual Betaflight | 6d6a2959312e55c3 |
| EstuarySprint.gd with LF line endings | 5dd8ab25c101c49d |

- The [replay check](../tests/site/estuary_sprint.py) sampled the 35 stick holds directly through the host at 1 kHz. It swept every millisecond with a 0.20 m radius from 0.6 s and 5.7 m from 2.5 s through the finish. Separate upward and downward probes checked the overhead beams and road at all five planes. The camera faced along the crossing direction on each passage.
- Playback matched the reference positions at all **16,280** samples and the final physical state on all seven simulated schedules. They covered 30, 60, 120, 144 and 165 Hz, fixed 47 ms frames and irregular intervals. Resets interrupted two additional runs at 10.900 s and 19.204 s. The 165 Hz schedule requested 312 HD overlay updates and reused 517 unchanged frames. No ticks dropped or impacts registered.
- A separate MSVC run used the [native contact observer](../tests/flight/contacts.cpp) with the draft tape and 51,932 solid triangles. All 481 solver contacts across 386 ticks occurred on the launch surface. The final contact occurred at 427 ms, the quad cleared the pad at 493 ms and no rotor lost speed to contact. A 0.7 m/s panel control triggered five contacts and two rotor reductions.
- Negative fixtures rejected a missing site, an outdated tape, a missing launch ID and an empty mesh. These tests cover one static collision mesh and synthetic inputs. Rendered visibility, GPU frame times, map switching and memory use still need an integrated check.

## Repeat the headless test

Use an expanded virtual firmware project with the tape and Estuary site under the external [build directory](Building.md). Set `$work` to its absolute path. The default import is `sim-bf`. Pass `--project` for another import under the same folder or `--godot` to select the Godot 4.8 console executable.

~~~powershell
python -B tests/site/estuary_sprint.py $work
if ($LASTEXITCODE) { throw 'Fan sprint failed' }
~~~

The runner copies the required files into a disposable project under the work directory. It loads the stock catalogue, virtual controller and collision geometry directly. The game scene, saved hangar and physical input remain outside this check. Look for `ESTUARY_SPRINT PASS`.
