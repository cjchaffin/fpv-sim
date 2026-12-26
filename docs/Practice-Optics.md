# Practice camera and video return

A [recording](Recorder.md) stores the camera mount, tilt, horizontal field of view, sensor format and delayed camera poses. Playing a clip uses that camera, even when a different aircraft is selected. The pilot's lens setting still applies. The player suppresses live signal effects and the virtual controller's on-screen display (OSD).

Closing the player restores the hangar preview or the paused aircraft's camera. A [saved launch spot](Spots.md) supplies a position and heading. The new attempt uses the current aircraft and its video settings. Changing tilt or field of view in flight starts another recording segment. The earlier segment keeps its own view. Reset to enable retry with the new camera.

A retry keeps the receiver at the original pilot position. The video clock returns to the selected simulation tick and the signal filter starts clean. This discards interference from the abandoned future. The link model estimates signal loss from distance and obstruction.

## Reproduce the headless check

Use the Windows [practice test runner](../tests/practice/check.py) with a verified, expanded Godot 4.8 QA import. Set `$work` to an absolute local scratch directory named `work` outside the checkout, `$project` to the import directory and `$godot` to the matching console executable.

```powershell
python -B tests/practice/check.py "$work" --project "$project" --godot "$godot"
```

The [optics fixture](../tests/practice/OpticsCheck.gd) uses the existing `--test-practice` entry point. In the disposable copy, the runner installs it at `practice/PracticeTest.gd` and passes the following arguments to its normal isolated process launcher.

```python
shutil.copyfile(HERE / "OpticsCheck.gd", self.test)
self.run("optics", "optics90-pilot", r"KILN_OPTICS \d+ checks PASS",
         key="OPTICS", args=("--test-practice",))
```

Run this case with a fresh identity. The runner sets `KILN_OPTICS_ROOT` to the isolated user directory and uses headless display and dummy audio. The fixture refuses a missing or mismatched root, additional application arguments, or a populated hangar. Require the optics success marker, exit code zero and no script errors.

## Results for the 0.9.0 candidate

Two fresh synthetic runs passed **851 checks each** on Northbank. Both produced byte-identical pairs of recordings and spots. The native host and virtual controller SHA-256 prefixes were `96A38A0A` and `85204974`. The checked practice and video scripts were `2F890F21` and `9862B5C7`.

| Recorded sensor | Horizontal FOV | Tilt | Parts delay | Camera lag distance at 1,300 ms | Active sensor during review |
| --- | --- | --- | --- | --- | --- |
| HD 16∶9 | 128° | 31° | 28 ms | 13.4 cm | Analog |
| Analog 4∶3 | 100° | 15° | 8 ms | 3.9 cm | HD |

The distance is between simulated body and delayed body positions at the last captured endpoint, before applying the camera mount. The fixture checks the mounted transform separately. It also checks sensor crop, projection, firmware canvas dimensions, OSD anchor positions and texture sizes, live settings and both virtual controller file hashes.

Both spot flights returned from 2,000 ms to 1,000 ms. While held for rearming, analog reported frame 50 and HD frame 60. One case deliberately offset the virtual receiver to create signal loss. Both restored the receiver position and cleared interference immediately. With lens effects, signal effects and OSD disabled, a live analog adjustment to 16° and 102° survived review of both the previous segment and a saved HD clip. The OSD also returned independently with effects still off.

Headless checks inspect transforms, shader parameters and textures. They do not evaluate rendered pixels, display performance, or physical camera latency.
