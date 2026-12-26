# Practice a line in Kiln

Press **J** in free flight to freeze the aircraft and look back over the last two minutes. In the hangar, **J** opens your library. The same controls are on the **Free flight** and **Paused** screens. Guided flights on the map have their [own playback controls](Locations.md).

## Try it at Northbank

1. Start at **Turbine apron**. Release the keys, wait for the prompt and press **F**. Once armed, hold **Space** briefly to climb, then tap **W** to pitch toward the factory. Tap **S** to ease the nose back up. Acro keeps the angle you leave it at.
2. Press **J** as you approach the opening. Choose **Save clip** if you want to keep the original attempt. Drag the graph back to the approach. Its height follows throttle.
3. Choose **Retry here**. Watch the time on the progress card. Kiln replays your inputs from launch and pauses at the last measured step at or before the playhead.
4. Press **Esc** to resume. If the aircraft was armed, it will wait in place. Centre the sticks, lower the throttle and put a bound arm switch fully off. Wait for the prompt. Use the switch or **F** to arm again, then pick up throttle. On the keyboard, release the flight keys before arming and tap **Space** as you take over. Your velocity and bank carry through.
5. Try a different entry. Open **J → Library → Last flight** to review your earlier attempt. **Current flight** returns to the active branch. **R** starts a fresh run from the launch.

The saved clip remains available after a restart. Last flight and the input history for retry live only in this session. A quick second reset retains the last armed attempt.

## Review controls

| Control | Action |
| --- | --- |
| Space | Play or pause. Play from the end starts again. |
| Tab | Cycle normal, half, quarter, double and reverse playback. |
| Drag the graph | Seek to a moment and hold. |
| Left / Right | Move one second. Hold Shift to move 50 ms. |
| Mouse wheel | Move 250 ms, or turn library pages. |
| Home / End | Go to the start or end of this recording. |
| I | Toggle the stick displays. |
| S | Save the recording shown. The playhead does not trim it. |
| B | Open the library. Tab switches between recordings and spots there. |
| J or Esc | Leave review. From a flight, this returns you to Pause. |

The time display shows the original flight clock and the final time. The first available frame can be later than zero. Position and attitude interpolate between observations. The view uses the recorded camera, field of view and video delay. You see the map under your current lighting with review instruments. The recording stores flight data, without video pixels, motor audio or a copy of the pilot's tune.

## Pick the right starting point

**Repeat a manoeuvre** with **Retry here**. Seek earlier on the current paused flight. The simulator reloads the controller, repeats the commands against the current map and checks the result before returning control. A saved recording or an earlier attempt can be viewed but cannot take over the live solver. The controller clears pending input so an old throttle command cannot fire on resume. A disarmed frame continues disarmed.

- Retry covers the current launch up to five simulated minutes or 150,000 advancing frames, whichever comes first. Time at rest counts. A pause stops the clock. The visible recording rolls independently.
- A camera change starts a fresh recording segment. Changing the tune or camera can disable retry until reset. Pick a frame with charge left.
- Cancel, loss of focus during reconstruction or a mismatch stops the attempt. Use **R** for a fresh launch. If a tune changed outside the game, reopen the aircraft before flying. Keep a backup of the whole hangar before editing any files.

**Start nearby** with **Mark spot**. Choose a clear surface below the playhead, then use **Library → Launch spots → Fly here**. Kiln checks support and clearance again. You start level and disarmed at the recorded heading with your current aircraft and starting pack settings. A roof is fine if it has room. Avoid edges, slopes, low ceilings and Estuary water. **R** returns to this spot until you leave free flight.

**Chase a previous pass** with **Use ghost**. Save a recording from a named pad that includes the beginning, the first arm and some flight. In the hangar, open the clip and choose **Use ghost** to select that pad. If you are already flying from the same pad, close review and use **R** to start together. The reference clock aligns to first arm. The cyan quad has no collision or control authority.

The distance readout measures straight-line separation. The reference hides behind an obstacle, within 65 cm of the camera or at 65 m and beyond. A recording from a saved spot, or one that lost its beginning, cannot establish a comparison. Disarming ends the pass. Choose **Library → Clear ghost** to remove the reference.

## Local storage and recovery

Each Windows user has a local library under `%APPDATA%\KilnFPV`. Up to 24 recordings share 128 MiB in `recordings-v1`. There are 24 separate slots in `practice-spots-v1`. When either store fills, choose a recording or spot to delete and confirm. Existing slots stay in place until you do. Selecting a different map from pause asks you to end the attempt. **Stay** or **Esc** cancels.

Close Kiln before backing up the entire folder. A **Recovered** label identifies a complete saved record found after an interrupted write. Unknown or inaccessible contents can leave a slot protected. Read-only mode blocks changes. Review the [recovery guide](Known-Issues.md) before modifying the folder.

## How it was checked

[Recording format](Recorder.md) · [Retry verification](Retry.md) · [Control handoff](Practice-Input.md) · [Camera and sensor return](Practice-Optics.md) · [Map changes](Practice-Maps.md) · [Launch surfaces](Spots.md) · [Ghost timing](Ghost.md) · [Profile protection](Profile-Guard.md) · [Controller comparison](Practice-Parity.md) · [Battery warning timing](Battery-Replay.md) · [Windows release checks](Practice-Release.md) · [Exit tests](Shutdown-Review.md)
