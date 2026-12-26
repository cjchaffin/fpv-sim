# Window loop

From **Eagle Window** in Red Mesa, line up the two openings at the base of the tower. Fly through both. Once the west lip passes overhead, pull back and add power. Cut the throttle as you clear the rim and keep pulling until you can see down the chimney.

Let the quad fall through the centre of the shaft. Pull back before the lower window comes into view, then add power to turn the dive into a second westbound pass. Turn right in the open wash and brake facing the tower.

The [21.1-second recording](../game/lines/MesaRun.gd) contains 22 timed stick entries. [StickTape](../game/lines/StickTape.gd) arms at 300 ms. The stock K5 runs virtual Betaflight with the HD camera tilted up 25°, still air, a full pack and zero added input delay. The controller and physics determine the trajectory after the pad reset.

## Measured flight

Positions are the centre of mass in world metres. X increases eastward, Y upward and Z southward. Times use the first millisecond sample across each indicated plane, or the instant of the indicated peak, recovery or finish.

| Landmark | Time (s) | X | Y | Z | Speed (m/s) |
|---|---:|---:|---:|---:|---:|
| East window, X 110 | 5.124 | 109.99 | 5.58 | −136.01 | 17.27 |
| Below shaft, X 96 | 5.896 | 95.99 | 5.49 | −136.01 | 19.14 |
| West window, X 82 | 6.603 | 81.99 | 5.82 | −136.01 | 20.36 |
| Climbing past Y 42 | 8.656 | 67.53 | 42.02 | −135.90 | 32.69 |
| Apex | 10.891 | 85.54 | 76.27 | −135.73 | 5.55 |
| Diving past Y 42 | 13.611 | 94.43 | 41.98 | −135.60 | 22.56 |
| Mid-shaft, Y 24 | 14.357 | 95.22 | 23.98 | −135.58 | 25.52 |
| Fastest descent | 14.786 | 95.67 | 12.77 | −135.58 | 26.72 |
| Dive arrested | 15.322 | 91.49 | 5.60 | −135.56 | 15.57 |
| West window again, X 82 | 15.895 | 82.00 | 6.02 | −135.55 | 17.46 |
| Exit, X 72 | 16.451 | 71.98 | 6.85 | −135.53 | 18.59 |
| Facing the tower | 21.100 | 23.02 | 18.27 | −142.66 | 0.03 |

From 11.600 to 14.620 s the camera pointed within 1.82° of straight down. At the finish the tower centre was within 3° of the camera axis, with a clear sightline through the west window.

## Verification

Checked in an isolated headless Godot 4.8 project on 26 December 2026 UTC. The 0.4.2-maps geometry used seed 198604 and 166,937 solid triangles. SHA-256 prefixes were `e56630ff43a40856` for Mesa, `b89b60db239ef378` for the host and `20db87cb98a01b54` for the controller.

- A warm reset and a fresh run after [Double arch](../game/lines/Approach.gd) each matched all 21,100 recorded states. Frame boundaries matched at simulated 30, 60, 120 and 144 Hz, fixed 47 ms blocks and irregular intervals up to 238 ms. Interrupting runs at 9.800 and 14.786 s then restarting reproduced the same endpoint.
- A sphere centred on the quad swept clear between every pair of samples at a radius of 1 m from 1 s onward and 3.46 m from 2 s onward. With the latter start time, increasing the radius to 3.47 m touched the west opening at 15.371 s.
- Two native replays using the [raw contact method](Route-Contacts.md) each counted 479 launch support passes, the last at 427 ms. Neither registered a rotor strike or any contact after liftoff. No simulation steps were dropped. Display performance needs a separate test.

For a regression check, adapt the [approach test](../tests/site/approaches.gd) in a scratch project. Instantiate `MesaRun.gd`, select pad `Mesa/chimney` by ID, open the HD `:demo:` controller and reset at the pad with the stock centre-of-mass offset. Advance through 21,100 ms. Check the westbound X crossings and shaft heights above, zero contacts and drops, and final speed below 0.1 m/s. The introductory line's northbound Z check does not apply here.
