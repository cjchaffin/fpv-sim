# Offshore endurance

**A 7.8 km crossing can work as an optional one-way route.** With 100 m of approach space at either edge of an 8 km square, the stock K5 takes about 9 min 36 s at 14 m/s and arrives with 20.35% charge. Five more seconds of hovering lower that to 19.79%. A 1800 mAh build leaves more room for manoeuvres. The existing 3.8 km crossing better suits a fast stock flight. Keep intermediate starts and a fresh pack at each end if the longer route is built.

This is a simulator map design test in still air. All inputs are synthetic. These results do not predict real flight range or battery safety. The 15%, 20% and 25% reserves are comparison points, independent of voltage warnings.

## How much is left after stopping?

Each trial starts in a primed airborne hover. The quad accelerates, brakes and holds the far end for three seconds. The same pack then powers a backwards return and another three-second hold. Each route length gets its own full pack. Values are percent charge remaining. A dash means the pack ran out before the required stop. Small positive values below the chosen reserve also miss the goal.

| Build | Cruise m/s | 3.8 km | Back after 7.6 km | 7.8 km | Back after 15.6 km |
|---|---:|---:|---:|---:|---:|
| K5 | 8 | 47.26 | — | — | — |
| K5 | 12 | 59.91 | 17.22 | 16.83 | — |
| K5 | 14 | 61.50 | 20.58 | 20.35 | — |
| K5 | 16 | 60.90 | 19.31 | 19.02 | — |
| K5 | 20 | 53.39 | 3.10 | 1.72 | — |
| K5 | 23 | 41.61 | — | — | — |
| K5 | 26 | 23.67 | — | — | — |
| K5_1800 | 15 | 68.85 | 35.95 | 35.87 | — |
| K5_1800 | 20 | 64.07 | 25.94 | 25.25 | — |
| Dash | 15 | 76.55 | 51.91 | 51.83 | — |
| Dash | 23 | 66.99 | 32.06 | 30.56 | — |
| Dash | 26 | 58.14 | 13.40 | 10.06 | — |
| Dash_bi | 15 | 74.32 | 47.30 | 47.27 | — |
| Dash_quad | 14 | 78.43 | 55.79 | 55.66 | 8.24 |
| Light | 15 | 76.03 | 50.85 | 50.73 | — |
| Light_fit | 15 | 81.78 | 62.66 | 62.58 | 22.87 |

The K5 used 1,035.47 mAh by the 7.8 km stop at 14 m/s. That leaves 4.53 mAh above 20%. A separate eight-second hold used 1,042.68 mAh. At 15 m/s, K5_1800 used 1,154.34 mAh and Dash used 867.04 mAh by the same stop. Dash fell short of finishing the return hold despite having over half a pack at the far end. A modelled 15.6 km round trip with a 15% reserve is a poor baseline for these builds.

## Steady level flight

The separate trim test starts at cruise speed. Distances in km are measured at the first 1 ms tick reaching each reserve. The last two columns give charge used in mAh on passing each plane at speed. An empty pack ends the run. Slowing below the economical band incurs more hover and electronics draw per kilometre. Faster flight increases the power needed to overcome drag.

| Build | m/s | 25% | 20% | 15% | 3.8 km | 7.8 km |
|---|---:|---:|---:|---:|---:|---:|
| K5 | 8 | 5.47 | 5.81 | 6.15 | 666 | — |
| K5 | 14 | 7.54 | 8.01 | 8.48 | 477 | 1,011 |
| K5 | 26 | 3.64 | 3.86 | 4.09 | 1,022 | — |
| K5_1800 | 15 | 9.27 | 9.86 | 10.44 | 533 | 1,126 |
| Dash | 15 | 12.19 | 12.96 | 13.73 | 402 | 846 |
| Dash_quad | 15 | 13.18 | 14.01 | 14.84 | 371 | 780 |
| Light | 15 | 11.92 | 12.67 | 13.42 | 411 | 866 |
| Light_fit | 15 | 15.55 | 16.53 | 17.50 | 312 | 658 |

At 14 m/s the K5 used 477.37 mAh for the first 3.8 km and 506.47 mAh for the next 3.8 km as voltage fell. Doubling first-leg consumption misses that increase. The stop and reverse test used 1,032.44 mAh over 7.6 km, 48.60 mAh above straight cruise. At high speeds a braking run can use less than steady cruise because it covers part of the distance at a more economical pace.

## Reference passages

The [North](../game/lines/SoundNorth.gd) and [South](../game/lines/SoundSouth.gd) virtual Betaflight tapes include lift-off, sustained fast sections, a climbing turn and a final hover. The [crossing checks](../tests/site/sound_crossing.py) use separate full stock packs. Pad spacing is 3.8 km. Tracking the whole path gives a slightly longer distance.

| Passage | Time s | Track m | Mean m/s | Used mAh | mAh per km flown | Minimum V | Left |
|---|---:|---:|---:|---:|---:|---:|---:|
| North | 169.8 | 3,899.16 | 22.96 | 986.683 | 253.05 | 21.370 | 24.10% |
| South | 169.4 | 3,872.71 | 22.86 | 975.300 | 251.84 | 21.291 | 24.98% |

An independent synthetic launch-pad replay with virtual controller `98c848f66e92` reproduced both totals to 0.001 mAh. Between 15 and 140 seconds the tracks averaged 25.27 and 25.35 m/s. After first reaching the opposite pad plane, the turn and finish consumed another 25.55 and 21.33 mAh respectively. The 26 m/s stock stop test used 992.30 mAh in 173.36 s. Replaying a constant speed equal to the overall mean omits the expensive fast sections. These measurements share the same plant and cannot establish real-world accuracy.

## Builds and limitations

The [catalog export](../tests/flight/envelope.gd) supplies mass, inertia, centre of gravity, drag area, electrics and props for each compatible build. All use 6S with default resistance and full charge. [The runner](../tests/flight/endurance.py) gives exact part IDs.

- **K5** weighs 670 g with 1300 mAh. **K5_1800** changes only the pack selection and weighs 750 g.
- **Dash** weighs 627 g with the light Dash X 212, 1850 KV, 5 × 3.8 three-blade props, 52 A mini and 1800 mAh. **Dash_bi** uses 5 × 4 two-blade props at 625 g. **Dash_quad** uses 2020 KV, 5 × 3.8 four-blade props and a compact ESC at 611.4 g.
- **Light** uses the Light X 215 frame, 1850 KV, 5140 props, compact ESC and 1800 mAh at 633 g. **Light_fit** selects XING2 1855 KV and weighs 631.4 g. Both light frames use the export's F4, nano receiver, analog video and no accessory.

The optional sweep tested 72 compatible motor and prop combinations on the two light frames with a compact ESC and 1800 mAh at 15 m/s. Dash_quad led the 71 generic combinations at 14.84 km to 15%. Light_fit alone cleared 15.6 km with that reserve. Its 1,078.39 s return trial used 1,388.42 mAh. Peak motor command reached only 30.46% and peak speed 13,747 RPM. The [pairing-specific static fit](Flight.md#optional-matched-static-bench-fit) starts at 50% and an inferred 23,786 RPM. The entire flight depends on extrapolation below the fitted range. Neither this sweep nor the speed samples establish a global optimum.

## Reproduce

[Endurance.cpp](../tests/flight/Endurance.cpp) runs the [1 ms physics model](../src/flight/Flight.hpp) with internal Acro and synthetic feedback on pitch and throttle. A 60 s calibration holds charge full only while establishing trim. Timed cruise retains that mechanical, thermal and electrical history. The stop tests skip calibration and start in hover at 100 m. They require three consecutive seconds within 20 cm beyond each plane, speed below 0.1 m/s along the route and height within 25 cm. The return keeps heading fixed. These profiles omit takeoff, landing, a yaw turn, obstacles, wind and pilot error.

All measured ticks integrate charge with the live bus solver and check reported mAh against a separate sum of current. In the full run the largest steady errors stayed below 0.070 m in height and 0.054 m/s in speed. During changes of speed the height excursion stayed below 2.48 m. No mixer or motor saturation was accepted. The driver verifies crossings, reserve samples and completion independently of how much charge remains.

From an x64 Visual Studio developer prompt in fresh local scratch, set `FPV` to the checkout. Use `FIXTURES` for the absolute `fixtures.txt` path from a matching [envelope.py](../tests/flight/envelope.py) run, retaining its sibling files and game directory. The first Python command below produces that export if needed, using the Godot 4.8 console executable in `GODOT`.

```bat
set TEMP=%CD%
set TMP=%CD%
python -B "%FPV%\tests\flight\envelope.py" --scratch "%CD%" --godot "%GODOT%"
python -B "%FPV%\tests\flight\endurance.py" --scratch "%CD%" --fixtures "%FIXTURES%" --sweep
```

Without `--sweep` the runner covers seven builds at 8, 12, 14, 15, 16, 18, 20, 23, 26 and 29 m/s over three profiles plus the extra hold. With it, 283 trials measured 221,766,032 ticks excluding calibration. Input SHA-256 prefixes were `5bbc1c7ba798` for Flight.hpp and `2b7b4eb6a076` for the catalog export. Two independent x64 MSVC builds produced the same 1,293 data rows byte for byte, CSV SHA-256 prefix `aedd4f4e3d38`. The CSV records the first completed tick at each event. An `empty` row reports depletion, including runs already below reserve.
