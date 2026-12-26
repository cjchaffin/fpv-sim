# Crown dive

From **West crown** in Meridian Plaza, lift off the west roof facing east. Yaw right to face south, then bank right to check the sideways drift. Cut power and pitch past vertical. The gold frame should surround the street below. Mix left yaw into a right roll to keep the tilted lens aimed down the shaft.

Begin pulling back between the lowest bridges. Add power as the horizon returns. Fly under the south bridge and through the three sculpture rings. Beyond the last ring, turn right through 180° and brake facing the towers.

The [21.2-second line](../game/lines/CrownDive.gd) uses 31 timed stick entries through [StickTape](../game/lines/StickTape.gd) and virtual Betaflight. The stock K5 starts with a full pack, still air, a 25° camera and no added delay. The only assigned pose is the normal pad reset.

## Measured flight

The positions below are world coordinates of the center of mass in metres. Positive X points east and positive Z south. Heights are relative to street level. For a crossing, the time is the first 1 ms sample past that plane.

| Landmark | Time (s) | X | Y | Z | Speed (m/s) |
|---|---:|---:|---:|---:|---:|
| Gold frame | 6.554 | −1.08 | 106.99 | −31.61 | 16.71 |
| Upper bridge level | 7.399 | −1.11 | 90.70 | −32.62 | 21.48 |
| Middle bridge level | 8.972 | −1.38 | 52.70 | −34.30 | 26.87 |
| Lower bridge level | 10.251 | −1.78 | 16.69 | −39.40 | 29.75 |
| Descent arrested | 10.834 | −1.66 | 6.54 | −37.45 | 12.35 |
| Under the south bridge | 12.166 | −0.83 | 6.72 | −18.99 | 15.14 |
| First ring | 14.733 | −0.18 | 6.69 | 24.01 | 18.06 |
| Second ring | 15.390 | −0.10 | 6.82 | 36.01 | 18.44 |
| Third ring | 16.036 | −0.05 | 6.90 | 48.01 | 18.69 |
| Facing north again | 21.200 | −2.65 | 11.06 | 85.54 | 0.05 |

The launch rose from 112.077 m to 124.179 m. From 6.950 to 8.180 s the horizontal projection of the body’s up axis turned 359.2°. The optical axis stayed within 8.1° of straight down. Peak descent speed reached 29.47 m/s at 10.304 s. Each ring crossing was within 0.31 m of its center. The quad moved 2.2 cm over the last half second.

## Verification

Checked on 26 December 2026 UTC with the 0.4.2-maps Meridian geometry, seed 198604, 131,328 solid triangles. SHA-256 prefixes were `eaa184a17b2aafb3` for the site, `b89b60db239ef378` for the host and `20db87cb98a01b54` for the controller. The line was tested in a separate Godot 4.8 headless project. These checks measure simulated motion and repeatability. They do not measure rendered frame rates or real aircraft handling.

- A native replay used the [raw contact method](Route-Contacts.md) on this route and the packed Meridian mesh. It counted 477 support passes, the last at tick 421. No later contact or rotor strike occurred. A warm repeat reproduced the recorded native samples.
- Starting at 1.200 s, a sphere of radius 2.60 m centered on the vehicle swept clear between every adjacent millisecond. Raising its radius to 2.65 m first touched geometry at 10.360 s near the low bridge. This brackets the minimum distance from the center of mass to solid geometry during that part of the flight.
- A separate headless check compared all returned states with the original 1 kHz trace. It matched 30,357 repeated samples from simulated 30, 60, 120 and 144 Hz frames, 47 ms blocks, an irregular schedule and a second 1 kHz run. Another complete run passed after interruptions at 7.413 and 10.375 s and after the [Art walk](../game/lines/Approach.gd) flight. There were no dropped ticks.

For a regression check, use the [Meridian approach test](../tests/site/approaches.gd) setup in an isolated import. Instantiate `CrownDive.gd`, find `Meridian/crown` by ID and open `:demo:` in HD. Reset at the pad’s east-facing heading with the stock CG offset. Advance to 21,200 ms and check the table gates. Require a clear 2.4 m sphere for segments starting at or after tick 1200, zero native drops, no hard impacts and final speed below 0.1 m/s. Use these gates for the southbound flight because the original Art walk travels north.
