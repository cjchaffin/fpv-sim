# Whoop Room · virtual FPV practice

From the hangar choose **Whoop Room** or press **Y**. Start in a stationary hover with the 65 mm craft. Press **2** for the faster 75 mm craft with more drift, or **1** to switch back. Changing size restarts the run. Neither selection changes the saved hangar.

Press **M** to switch between assisted movement and manual FPV. Manual mode rotates the camera around its own axes. Release the stick and the horizon stays tilted. The game carries your drift into the next turn. Drag the right pad for roll and pitch while using Q/E and Space/Ctrl, or drag the left pad for yaw and lift while using WASD. One mouse drag controls one pad. Release to center that pad. All four axes also work from the keyboard.

Follow the mint frames. Fly out through the first pair, turn around at the far wall, then come back through the other pair. Cross the opening in the indicated course direction. After a miss, loop back and try that gate again. The clock starts on movement. The fourth gate returns you to the start and keeps your best time for each size and mode until you exit. Switching modes restarts the run. Focus loss pauses the clock and releases both pads and keys.

| Keys | Action |
| --- | --- |
| M | Switch assisted / manual FPV |
| W / S, A / D | Assisted movement or manual pitch and roll |
| Q / E | Turn left / right |
| Space / Ctrl | Rise / descend |
| Hold Shift | Slow movement and turns |
| R | Restart after a bump or missed gate |
| P | Pause or resume, including after focus loss |
| Esc | Return to hangar or quit standalone practice |

Both views use a fictional game model with centered lift, capped drift and a spherical duct bumper. The manual view supports full rotations and uses Kiln’s normalized game channel order without sampling an external source. Speeds, response and rebound are fictional. There is no battery model, Acro controller, firmware profile, radio integration, DVR or saved record here. The default court uses generated geometry. The open-prop simulation and saved profiles are unchanged.

## Optional Hearth free flight

In a build that includes [Hearth #24](https://github.com/cjchaffin/fpv-sim/pull/24) and its baked assets, select Hearth and a launch pad in Maps. Return to the hangar, press **Y**, then **H**. The room starts above the selected pad. Use **M** for manual FPV, **R** to return to that pad, or **H** to return to gates. Free flight has an elapsed timer and no gate records. If Hearth is absent or another location is selected, the room only offers the gate court.

The room reuses the loaded mesh resources and builds separate Godot contacts from the map’s solid triangles. It never replaces the hangar collision tree. Visuals, lighting and clearances still need review in a combined Windows build.

## In-process virtual input

Keyboard and mouse pads are the default. A game fixture can call `room.use_virtual_input(read)` after the scene is ready. The callable returns one fresh dictionary per physics tick with `ok` true, a strictly increasing integer `frame` and `sticks` in Kiln’s normalized Vector4 order. Roll, pitch and yaw range from −1 to 1. Lift ranges from 0 to 1. This adapter has no device or network reader. **B** returns to keyboard and on-screen sticks with a fresh run.

1. Start with centered rotation axes and zero lift. The clock and pose stay still.
2. Move lift to the game’s midpoint of 0.5 with rotation centered. The room waits for a deliberate movement before starting the timer.
3. Once moving, 0 means descend, 0.5 means centered lift and 1 means rise. Manual drift and bank still apply.
4. A missing, repeated, malformed or failed sample pauses the run. A new nonnegative integer frame ID is consumed even when the sample fails. Older or reused IDs stay blocked across pauses and retries. Focus loss also pauses. Press **P** and repeat idle, center and movement with new frames. Neither the old sample nor centering alone resumes drift.

The rotation dead zone is radial. Roll, pitch and yaw count as centered when their combined vector length is at most 0.02. Two simultaneous 1.5% inputs exceed that radius and start the timer once the room is ready. Lift has a separate dead zone of ±0.01 around 0.5.

## Isolated source check

For just the room, copy `game/project.godot` and the `game/whoop` directory into an empty scratch project. Use a temporary OS user data directory and an absolute path to the test script. No native extension or map bake is needed for this scene.

```sh
godot --path "$scratch" res://whoop/Room.tscn
godot --headless --path "$scratch" --script "$repo/tests/whoop/RoomCheck.gd"
godot --headless --path "$scratch" --script "$repo/tests/whoop/VirtualCheck.gd"
```

For hangar routing, use a full imported game staging copy with KilnCore registered. Run `godot --headless --path "$stage" --script "$repo/tests/whoop/HangarCheck.gd"`. The fixture skips normal startup and sends synthetic keys through Main. Separately verify the staged Windows game from the actual hangar, including the button, key labels, focus loss, wall recovery, both laps and returning to the original aircraft. This candidate has no release package.

With #24 staged and `Hearth.site` baked, run `godot --headless --path "$stage" --script "$repo/tests/whoop/IndoorCheck.gd"`. This optional fixture reads the map geometry with placeholder materials and bypasses native probes. It checks Godot practice contacts and switching only.
