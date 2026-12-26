# Neon chute · Violet City

Choose **2 · Neon chute** on the Violet City map to watch the 22.2-second flight from **Spire roof**. Try half speed with **Tab** during the catch. Press **Enter** in the replay to fly from the same pad with your own build.

## Read the line

1. **Make room for the roll.** Lift east from the cyan roof. Yaw left to face north while drifting east. Bank left to stop over the street, then cut power and half-roll left.
2. **Find the south exit.** Pull back from inverted until the road fills the view. Follow the descending chevrons between the towers. After the open floors go by, the stock K5 starts its pull at about 19 m. Add power as the horizon comes back.
3. **Stay low.** Exit under the skybridge between the towers. The next crossing is the raised railway with cyan posts. Pass beneath it and hold the center stripe through the cyan, pink and amber fins.
4. **Look back.** Once clear of amber, pull through a climbing half-loop and roll right to upright. Brake facing the spires. The quad is still moving south as the towers come back into view.

## Measured flight

The [40 stick entries](../game/lines/VioletDive.gd) drive the stock K5 through [StickTape](../game/lines/StickTape.gd) and virtual Betaflight at 1 ms steps. The run starts at the normal pad reset with a full pack, still air and a 25° camera. The positions below are center-of-mass measurements in metres. X increases east, Y up and Z south. Each street crossing uses the first sample at or beyond the structure’s center plane.

| Landmark | Time (s) | X | Y | Z | Speed (m/s) |
|---|---:|---:|---:|---:|---:|
| Inverted over the slot | 5.100 | 87.85 | 121.80 | −63.99 | 4.74 |
| Between the spires | 7.900 | 87.79 | 77.02 | −64.73 | 24.36 |
| Pull begins | 10.020 | 87.71 | 18.88 | −65.70 | 29.50 |
| Lowest point | 11.292 | 87.88 | 6.53 | −51.08 | 16.90 |
| Cyan skybridge | 11.821 | 87.93 | 6.56 | −41.99 | 17.43 |
| Rail | 14.132 | 87.94 | 6.62 | 0.00 | 18.73 |
| Cyan fins | 14.875 | 87.95 | 6.62 | 14.01 | 18.97 |
| Pink fins | 15.818 | 87.96 | 6.68 | 32.02 | 19.20 |
| Amber fins | 16.752 | 87.97 | 6.73 | 50.01 | 19.32 |
| Inverted over the avenue | 17.778 | 88.00 | 11.06 | 68.27 | 14.29 |
| Braking while facing north | 19.600 | 87.74 | 12.24 | 86.17 | 4.87 |
| North-facing hover | 22.200 | 87.66 | 12.77 | 88.69 | 0.009 |

The camera stayed within 8° of straight down from 5.650 to 10.020 s. Peak descent was 29.65 m/s at 10.117 s. From 11 to 17 s the lens stayed within 1° of due south. The quad traveled 1.03 cm in the last second.

## First visual review

The 15 guided replay captures at 1920 × 1080 came **before candidate B’s visual adjustments**, on the original Violet geometry (site SHA-256 prefix `9230d0e8`). The spire and street views confirmed the roof markings, the two separate crossings and the direction of the exit.

- At 7.900 s the pink and cyan chevrons framed the road. At 14.132 s all three fin colors were visible in sequence. At 18.328 s the order reversed as the towers came back into view. The final frame showed both spires, 0 km/h and the prompt to start from pad 02. The guide and stick displays left the center clear.
- Five more pairs compared HD and SD at the same poses, with the overlays hidden and simulated signal loss set to zero. HD filled the frame. SD used a centered 1440 × 1080 picture with 240-pixel side bars. The street line remained visible in both. At 11.292 s the cyan edge of the near skybridge was visible at the top of the SD picture and outside the HD view. In HD the bright cyan posts ahead belonged to the railway.
- The original road streaks looked like dark rectangles at 10.020 and 17.778 s. These stills document the reasons for the revised road surface, bridge lighting and “Exit under the skybridge” cue. They do not verify those changes or motion smoothness.

## Reproduce the check

Use the expanded virtual firmware import in an external [build directory](Building.md). Set `$work` to its absolute work folder. The [test](../tests/site/violet_dive.py) defaults to `sim-bf` under that folder. Use `--project` for another expanded import there and `--godot` for an alternate Godot 4.8 executable.

```powershell
python -B tests/site/violet_dive.py "$work"
```

On 26 December 2026 UTC an isolated headless check used the 0.4.3 D host with the new Violet source and generated seed 198604. SHA-256 prefixes were `9230d0e8a83d1a5a` for the site, `1865781f06bcd5b5` for the host and `20db87cb98a01b54` for the controller. The scratch loader kept the collision and pad checks and omitted graphics preloads.

- The [freestyle reference](../tests/site/freestyle.gd) completed 22,200 ticks. All 8,332 sampled positions matched under simulated 30, 60, 120 and 144 Hz schedules and 47 ms blocks. The final state matched after two mid-flight restarts. The test checks all five overhead structures and a 5.30 m clearance radius from 1.600 s.
- In a separate sweep over the same interval, a 5.375 m sphere cleared every millisecond segment. A 5.376 m sphere touched the rail at 14.132 s. These radii measure distance from the simulated center of mass.
- A [native contact audit](Route-Contacts.md) with the Violet inputs and 55,048 solid triangles recorded 477 launch support passes through 421 ms. There were no further contacts or rotor strikes. These checks cover simulation and replay. Display performance and physical flight require separate evidence.
