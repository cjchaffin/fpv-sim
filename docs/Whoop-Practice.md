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

Both views use a fictional game model with centered lift, capped drift and a spherical duct bumper. The manual view supports full rotations and uses Kiln’s normalized game channel order without sampling an external source. Speeds, response and rebound are fictional. There is no battery model, Acro controller, firmware profile, radio integration, DVR or saved record here. The room uses generated geometry and runs separately from the location list, including Hearth. It leaves the open-prop simulation unchanged.

## Isolated source check

For just the room, copy `game/project.godot` and the `game/whoop` directory into an empty scratch project. Use a temporary OS user data directory and an absolute path to the test script. No native extension or map bake is needed for this scene.

```sh
godot --path "$scratch" res://whoop/Room.tscn
godot --headless --path "$scratch" --script "$repo/tests/whoop/RoomCheck.gd"
```

For hangar routing, use a full imported game staging copy with KilnCore registered. Run `godot --headless --path "$stage" --script "$repo/tests/whoop/HangarCheck.gd"`. The fixture skips normal startup and sends synthetic keys through Main. Separately verify the staged Windows game from the actual hangar, including the button, key labels, focus loss, wall recovery, both laps and returning to the original aircraft. This candidate has no release package.
