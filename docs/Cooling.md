# Northbank cooling district and flight demonstrations

## Flying the site

The **Cooling tower** pad faces north from the disused fire road. Follow the yellow approach markings. A line about 3.5 m above the apron passes through the intake directly below the CT / 08 sign. At the far side it exits under the matching sign. For a vertical entry, follow the open centre of the shell. The yellow and charcoal edges mark the steel on both sides of the gap in the fill. Keep the projecting beam ends outside your line as you pull out. The paired ochre markings on the shell identify the exits. The V-shaped openings narrow toward the top.

The cross route runs west to east under the return pipe, through two intake openings and across both empty settling cells. The smaller opening below the clarifier bridge lies between the rake supports. Farther south there is room to circle the overhead pipe at the lift house. Watch the railings and the surviving slats on the partial roof.

## What was built

[The district generator](../tools/site/cooling.py) creates a derelict natural-draft tower at X −44, Z −155. North is negative Z. The lower edge of the concrete shell spans 64.5 m at Y 9 m. The throat radius is 17.5 m at Y 71 m. The crown ends at 95.16 m and the highest lamp reaches 96.28 m. The concrete skins follow a single-sheet hyperboloid. Each is divided into 112 sectors and 32 vertical lifts, with continuous texture coordinates, smooth surface normals and a separate collision surface on each side.

The outside radius squared at height h is 17.5² + (32.25² − 17.5²) × ((h − 71) / 62)². The inside radius subtracts 0.18 + 0.33 × ((94.5 − h) / 85.5)³ metres. Thickness is radial in a horizontal plane. The ring beams, 64 inclined piers, crown walk, handrails, access ladder and internal fill grid have their own geometry. Missing fill bays and the wall cutouts across the settling cells are intentional. No collision cap spans the throat.

The design uses real industrial proportions. The Hams Hall B dimensions of 310 ft by 209 ft, about 94.5 by 63.7 m, provide a scale check in [Concrete Quarterly, Autumn 2024, p. 12](https://www.concretecentre.com/TCC/media/TCCMediaLibrary/Concrete%20Quarterly%20Archive/2024/CQ286-Autumn-2024-Digital-v3.pdf?ext=.pdf#page=12). [Historic England’s Didcot A record](https://historicengland.org.uk/listing/the-list/list-entry/1414666) describes a concrete skin tapering from 53 to 18 cm and timber slats carried on precast concrete. The [Derbyshire record of Willington](https://her.derbyshire.gov.uk/Monument/MDR14200) describes the water distribution channels, screens and louvers in the lower tower.

The circular basin includes a sloped floor, collection channel, centre well and bridge-supported rakes. Each long rectangular bed has an abandoned traveling scraper. See the [US EPA primary clarification webinar, circular and rectangular arrangements](https://www.epa.gov/system/files/documents/2023-09/230824_primary-clarification-for-operators_slides.pdf#page=15). Three lift pumps, ribbed electric motors, valve wheels, curved headers and a west return culvert connect the structures visually. The basins are drained and the machinery is static. Structural strength, water flow and thermal performance are outside this simulation. The site layout and geometry are original. These engineering sources supplied background and dimensions only.

## Collision evidence

At seed 198604 the district contributes 69,512 triangles in 48 batches, including 64,548 collision triangles. Its bounds are X −90.69 to 86.99 and Z −200.48 to −97.79. The fire road at Z −82.5 stays open. Seeds change casting tint, runoff, paint wear and the angle of damaged slats. The structure and route openings stay in place.

The post-0.4.0 visibility pass adds 472 decorative triangles to the upper faces of the grid. The paint sits 4 mm above the existing 220 mm beams and the higher 410 mm cross members. It uses a separate seeded wear pattern. On the eight seeds below, all paint faces stayed within the steel footprints and the original district vertices, indices and metadata matched the unpainted geometry. In the combined seed 198604 site, total triangles rose from 760,254 to 760,726. All 425,480 collision triangles retained their exact coordinates and order. The 584 batches, 205 probes and 11 pads remained unchanged.

The [headless test](../tests/site/cooling_ccd.gd) uses the same binary site reader layout and native sweeper as the game. All 15 regional probes passed both ways on eight seeds and together with the rest of the site. Blocked probes target the crown, throat, pier, fill, wall, supply pipe, rake deck and culvert. The curved checks trace four independent 12 m radius quarter-circle catches with a 0.48 m sphere and one 4.8 m radius loop around the lift-house pipe with a 0.42 m sphere. That adds 388 segments per world.

The 26 December 2026 UTC run used host `DA807F66C1C45C86` and controller `4113CCDA4C46E277` (SHA-256 prefixes). The combined site at seed 198604 contained 736,222 triangles in 583 batches, including 415,128 collision triangles. All 203 combined probes, 11 pad ascents, 15 reverse checks and 388 curve segments passed. The independent north fixtures used seeds 198604, 0, 1, 2, 42, 777, 2026 and 98765. Repeating 198604 reproduced its site bytes.

| Straight sweep | Approximate maximum clear sphere radius |
|---|---:|
| Vertical tower dive | 3.310 m |
| North to south at Y 3.5 | 1.736 m |
| West to east through the cells at Y 3.38 | 0.740 m |
| Under the rake bridge at X 35.65 | 0.546 m |
| Lift house | 3.250 m |
| Along the return culvert | 1.295 m |
| Under the cooling manifold | 2.443 m |

These clearances apply along the exact segments in the generator. A larger sphere can intersect a side brace even when its centre stays in the opening.

## Recorded stick lines

Both scripts drive a fresh default virtual HD Betaflight profile with the stock five-inch catalog build, full pack, Actual rates, calm air and zero control delay. Only normalized Acro sticks, an arm edge and the starting pad are specified. The actual firmware, motors, model and contact solver determine motion. The test leaves the Configurator listener off.

- [CoolingDive.gd](../game/lines/CoolingDive.gd) lasts 14.75 s. It rises outside the south face to 134.38 m, crosses the crown and pitches down into the throat near X −44.02, Z −151.91. It reaches 31.25 m/s downward, catches at about 4.11 m above the apron and exits north near X −44.06 at 4.51 m. It finishes at 5.46 m.
- [TurbineRun.gd](../game/lines/TurbineRun.gd) lasts 15.20 s and peaks at 15.44 m. It crosses the south door, crane hook and north door at 3.20, 2.83 and 3.28 m. It passes below the north pipe rack at 3.03 m, returns above it at 14.11 m and completes a backward power loop below it at 4.02 m. It recovers over the fire road at 4.41 m.

[StickTape.gd](../game/lines/StickTape.gd) splits each playback interval at stick changes, the arm event and at most every 20 ms. The caller advances from the previous inclusive tick to the new exclusive tick. A paused frame advances zero ticks. Feeding a frame-held stick value instead can miss the intended catch. See [the replay study](Validation.md). The caller restores the pilot profile after playback.

The test flies each line three times at 1 kHz in both starting orders. From one second into playback, every movement segment cleared a 0.64 m sphere. Separate 30, 60, 120 and 144 Hz schedules and an irregular sequence including a 238 ms gap matched warm reference positions exactly at sampled frame boundaries. This exercise measures simulated timing, without a display or hardware radio.

Reducing [ground contact oscillation](Validation.md) changed the initial heading enough to affect the long dive. The previous line missed the clearance criterion at 13.916 s. A 3% right yaw pulse from 400 through 499 ms now centres the exit. In a second, stricter check, the revised tower line cleared a 1.20 m sphere from one second onward. Both starting orders passed. The recovery uses the same throttle and pitch sequence as before.

Earlier testing revealed a throttle smoothing state that survived virtual reboots. With host B58CFEB6 and controller D957ADEE the first turbine run diverged from subsequent runs at tick 3929 by 0.001 in one normalized motor output. Position differed by 28.15 cm at the end. The earlier B1B72D40 and 3D5DDD4F pair showed a 10.14 cm final difference on the tower line after divergence at tick 6805. Even a 5.1% throttle command with the controller disarmed could trigger the change. With controller candidate 51331DF6 and host B58CFEB6 the throttle filter reset removed both differences. The current test checks exact warm repetition. Every repeated tick matched in both cold-start orders on the pair listed above. These findings apply to the tested recordings and versions. The shorter [loadout comparisons](Validation.md) exercise other inputs.

## Reproduction

From the repository, pass the Godot 4.8 Win64 console path, the directory containing a matched kiln.dll and bf_flight.dll, and an absolute local directory under the current session’s scratch area. The [runner](../tests/site/cooling_check.py) creates a unique isolated project there. It checks finite mesh values, normals, index bounds, triangle budget, deterministic seed replay and collision before running the firmware demos.

```powershell
python -B tests/site/cooling_check.py --godot "$engine" --bin "$bin" --scratch "$scratch"
python -B tests/site/cooling_check.py --godot "$engine" --bin "$bin" --scratch "$scratch" --flight-only --hall-first
```

The second command starts the process with the turbine flight and skips individual seed bakes. Keep both cold-start orders when comparing a firmware or physics revision. A change to a stock motor, pack, rate curve or flight controller can change the line. Verify the actual traces again after any such change.
