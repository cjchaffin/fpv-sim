# Vesper loop

Launch from **Vesper stern** in Tideway Docks. Fly under the wheelhouse. As the first crane slips overhead, pop up and mix left yaw into a right roll to keep the deck aisle in view.

Stay low beneath the middle crane. Pull back and add power as the far truss passes overhead, then cut power and float back over both sets of cables. Look down the aisle and catch the dive between the container stacks. The second pass takes you under the same crane again.

Climb toward the bow, half-roll left above the mast and pull through a split-S over the water. On the way back, pass to the right of the mast and tuck inside the sloping cable on the ship’s port side. The line ends at speed, facing the wheelhouse.

The [27-second line](../game/lines/DockRun.gd) feeds 31 timed stick entries through [StickTape](../game/lines/StickTape.gd) and virtual Betaflight. The stock K5 starts with a full pack, still air, a 25° HD camera and no added delay. The normal pad reset sets the starting pose. The flight model computes all subsequent motion.

## Measured flight

Positions are the centre of mass in world metres. X increases eastward, Y upward and Z southward. The deck is at Y 10. Crossing times are the first 1 ms samples beyond the indicated planes.

| Landmark | Time (s) | X | Y | Z | Speed (m/s) |
|---|---:|---:|---:|---:|---:|
| Under the wheelhouse | 3.300 | 24.02 | 14.20 | 62.28 | 14.61 |
| Inverted during the roll | 4.810 | 24.02 | 15.78 | 33.90 | 22.04 |
| Under the far truss, Z −32 | 7.733 | 24.11 | 16.40 | −32.01 | 25.58 |
| Above the far truss, Z −32 | 9.728 | 24.11 | 57.86 | −31.99 | 21.43 |
| Power loop apex | 10.332 | 24.09 | 60.41 | −20.95 | 17.15 |
| Above the near truss, Z −16 | 10.630 | 24.08 | 59.87 | −15.99 | 16.53 |
| Dive arrested | 13.796 | 24.04 | 13.26 | 14.08 | 14.25 |
| Under the far truss again, Z −32 | 16.197 | 24.08 | 15.75 | −32.01 | 21.55 |
| Above the mast, Z −128 | 20.024 | 24.36 | 29.23 | −128.01 | 28.06 |
| Farthest beyond the bow | 21.659 | 24.51 | 20.43 | −154.63 | 9.96 |
| Inside the port stay, Z −128 | 23.580 | 21.75 | 16.02 | −127.98 | 18.96 |
| Under the bow crane, Z −104 | 24.759 | 23.13 | 15.73 | −103.99 | 21.29 |
| Heading aft | 27.000 | 23.94 | 15.83 | −55.33 | 21.98 |

Between 4.520 and 5.770 s, the camera rolled 359.9° around its initial viewing direction while the lens stayed within 6.4° of that direction. The loop reached 50.41 m above deck. The catch left 3.26 m below the centre of mass. The full flight covered 531.85 m.

## Verification

Checked on 26 December 2026 UTC in an isolated Godot 4.8 headless project. The 0.4.2-maps Tideway geometry used seed 198604 and 45,152 solid triangles. SHA-256 prefixes were `264a84c49123299f` for the site, `c4fd8750c651ff48` for the development host and `20db87cb98a01b54` for the controller.

- The [raw contact check](Route-Contacts.md) counted 477 solver hits, all launch support. The last hit was at 421 ms. The quad cleared launch height by 10 mm at 477 ms. No rotor struck the ship and no contact followed takeoff.
- Starting at 1 s, a sphere of radius 1.97 m centred on the quad swept clear between every adjacent pair of samples. A 1.98 m sphere first touched the mast on the segment ending at 23.585 s.
- Across 414,876 simulated ticks, position, attitude, velocity, rates, motor output and RPM matched the original 1 kHz trace at every observed frame. Checks included 30, 60, 90, 120, 144 and 165 Hz schedules, 47 ms blocks, irregular intervals, half speed, a restart at 9.876 s, reopening the controller and replaying after [Crane alley](../game/lines/Approach.gd). There were zero dropped ticks. A separate diagnostic target-rate readout varied by less than 1.3 × 10⁻⁴⁴ °/s near neutral. These are simulation checks. Display performance needs a separate test.

To repeat the check, use the [approach test](../tests/site/approaches.gd) setup in an isolated import. Instantiate `DockRun.gd`, open HD `:demo:` and reset at `Tideway/tide_ship` with the stock centre-of-mass offset. Advance to 27,000 ms. Check the directional crossings above, a clear 1.8 m sweep from 1 s onward, zero impacts and drops, and an aft exit at 21–23 m/s.
