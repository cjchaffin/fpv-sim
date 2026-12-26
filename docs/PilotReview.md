# Pilot visual review

## 0.4.3 map menus · 26 December 2026

In 0.4.2-maps, shortcut text crossed the instrument readout on all 12 added pads at 16:9, 16:10 and 4:3. The revised map reserves the measured readout width. Across 23 pads the minimum gap is 64 logical pixels at those ratios and 564 at 21:9. Both labels remain at size 15. The replay heading has at least 40 pixels between Fly here and the first replay button.

Northbank keeps keys 1–3. Elsewhere, 1 selects the approach and 2 selects Vesper loop at Tideway (pad 03), Window loop at Red Mesa (04) or Crown dive at Meridian (02). The [map checks](../tests/pilot/MapCheck.gd) cover clicks, shortcuts, missing recordings, blocked loads and save retries. The [HUD checks](../tests/pilot/MenuCheck.gd) cover each cue and return pad across all nine lines. These headless checks isolate pilot data and simulate site loads. Native loading, flight and graphics have separate packaged checks.

### 0.4.3 C staged screenshots

Visually checked 65 stills at 1440×1080, 1920×1080 and 2520×1080 and measured the footer in all 36 new pad views. High garden had the smallest gap between the visible “M Back” and “HEIGHT” characters, about 59, 80 and 680 screen pixels respectively. The selected pins, headings and scout views agreed at Vesper stern, Eagle Window and West crown. Northbank showed all 11 pins and three replay keys.

All 18 end screens for the six new routes showed the launch pad listed on the map. The replay guide sits below the picture at 4:3. At 21:9 the stick displays sit in the side bars. The timer, current and controls stayed distinct. These stills verify the displayed prompts only. The input checks are linked above.

- **Crown dive.** At all three widths, simulated HD breakup obscures portions of the rings at 14.65 s and the skybridges on the 21.2 s end screen. The reticle stays readable. Compare the clear gold frame at 6.40 s and Art walk’s ring at 5.80 s. Check the effect in motion before adjusting it.
- **Double arch.** The 17.3 s end screen faces sandstone at a displayed 83 km/h. Consider a braking cue after the second arch to help pilots who try the route themselves.
- **Ultrawide home.** In the Tideway and Mesa captures a propeller tip extends 16 pixels below the aircraft details divider. All text remains clear.

### 0.4.3 D staged screenshots

The default Crown dive replay now shows distinct ring edges at 14.65 s and clear skybridges at 21.2 s at 1440×1080, 1920×1080 and 2520×1080. The end prompt still names pad 02. The 1920×1080 Double arch ending still faces the rock wall at 83 km/h, so the braking cue remains a suggestion.

Pixel measurements across 105 active replay frames found six separate shortcut groups. “B Signal FX” was readable between “V Hide guide” and “Esc Map”, with at least 32 pixels on each side at 4:3 and 43 at the wider sizes. All 18 end frames showed the shorter three-group row. This screenshot review did not exercise the shortcut or assess paused playback and the alternate “B Clear feed” label.

The aircraft cleared the divider in all nine home views. At 2520×1080 the yellow propeller tip sat about 82 pixels above the divider at Tideway and 80 at Red Mesa. All 36 map footer measurements matched C.

## 0.4.1 menu checks · 26 December 2026

The [pilot fixture](../tests/pilot/check.py) passed 28,586 assertions on the candidate scripts at 16:9, 21:9, 16:10 and 4:3. The checks exposed two layout problems at every ratio. The draft warning covered the Flight Controller heading, and the top of ACRO crossed the frame-rate panel in independent mode. The revised warning clears the heading and App button. ACRO now has its own background with 12 logical pixels between the panels when FPS is on.

- **Map and replays.** On all eleven pad selections the demo rows identify pads 01, 09 and 11. The narrowest row measures 401.8 logical pixels, leaving about 68.8 between the title and pad details. Keys 1–3 and clicks pick the same lines. The [HUD checks](../tests/pilot/MenuCheck.gd) cover each cue, paused and finished instructions, and the fresh-flight pad at the end.
- **First flight and Workbench.** Keyboard prompts ask for neutral controls before F and wait for arming before suggesting Space for lift. A switch-bound radio gets a separate resume cue. “Radio model” leaves 86 logical pixels before either model name and at least 269 beyond the name before the next-part control.
- **Controller.** The hangar and editor identify Betaflight, Kiln Acro with its separate Actual Rates settings and the offline recovery state. An unsaved OSD edit and a pending import survive attempts to leave. Revert and Discard restore navigation. The App page distinguishes closed, listening and connected states. Stopping simulated playback twice preserves the skip count.

The headless fixture measures widths with the bundled fonts and estimates text heights. It uses synthetic replay, receiver, App and audio states. GPU image quality, motion and physical control response remain unverified.

### Packaged pilot review

Reviewed 98 stills from the first 0.4.1 export and three follow-ups. Radio setup explains the two-second hold, including centered throttle. The controller and Workbench stayed legible at 4:3, 16:9 and 21:9. In the 16:9 captures both draft warnings clear the heading. Each replay ends with the correct launch pad (01, 09 or 11). The tower stripes are clearer than in 0.4.0 at 9.5 s, and the pull-up cue appears before the recorded pull. At weak reception, analog snow obscures the timer while HD keeps the digits sharp over broken video.

Two issues surfaced in the first export. At 4:3 the stick panels obscured current and time. A completed copy still said “Preview”. In the revised captures both readings clear the panels at 1440 × 1080 and 1728 × 1080, and the copy shows “Import Report”.

The expanded [pilot fixture](../tests/pilot/MenuCheck.gd) passed 28,780 checks. Restoring both defects in isolation failed exactly eight checks, covering both readings at 4:3 and 16:10 and the import heading at all four ratios. The fixture uses a synthetic controller and the factory OSD layout. Motion and physical input remain untested here.

## Route presentation · 26 December 2026

Reviewed 26 flight and map stills from the 0.4.0 candidate (`q4a-limits`) and eight menu stills (`q4a-tour`), all at 1920 × 1080. Numeric frame suffixes give elapsed milliseconds. Timing comes from the [demo player](../game/FlightDemo.gd) and stick recordings. A still cannot show flicker, motion clarity or control response.

### First flight

1. **Verify the revised replay footer.** `hall-15200`, `tower-14750` and `dispatch-23200` freeze at 61, 77 and 0 km/h. All still say “LIVE STICKS” and “Space Pause”. Source now distinguishes playback, pause and completion, shows Space to replay and names the pad where Enter starts a fresh flight. Confirm these changes in the next captures.
2. **Give keyboard pilots an action they can use immediately.** In `take-over` the heading requests low throttle while the next line suggests Space. Holding Space raises throttle and prevents the 0.2 s neutral check from completing. Ask for released flight keys until “Press F to arm”. Reserve “Tap Space to lift off” for the existing armed prompt. Keep radio and fault messages separate. See [keyboard sampling](../game/Main.gd), [arming](../src/radio/Input.hpp) and [flight prompts](../game/Deck.gd).
3. **Identify each demo’s launch.** In `select-switchyard`, pad 10 is highlighted next to three lines that all begin elsewhere. Mark the rows with pads 01, 09 and 11 from each recording’s pad ID. This also distinguishes the map pins from the painted tower numbers 08 and 12 in `select-cooling` and `select-dispatch`. The [map](../game/Map.gd) supports arrow selection and Enter for flight. Add a keyboard path to the three play buttons.

### Following the line

- **Turbine loop.** In `hall-2900` and `hall-5400`, the floor stripes and daylight through both doors give a clear aim point. In `select` the map advises climbing over the pipes. The demo goes underneath first. Match the recording and the [practice line](Northbank.md) with “Stay low through both doors. Pass under the pipes before the loop.”
- **Tower dive.** In `tower-9500` the dark fill racks almost disappear against the central lane. Try worn ochre caps on their inner edges, visible from above. The wall stencils are hard to see looking down. At 112 km/h in `tower-12000`, “Look for the far opening” is on screen for only 0.60 s in total. The [pull starts](../game/lines/CoolingDive.gd) at 12.09 s. Cue the gap sooner and offer “Tab half speed”. In `tower-14000` the supports have already left the frame. Cue recovery over the clearing.
- **Dispatch roll.** `dispatch-2100` frames D02 and SORT / 1 well. In `dispatch-10400` the bright roof gap competes with the window below the beam. The block breakup here and in `dispatch-23200` looks consistent with [simulated HD reception](../game/video/Lens.gdshader). Compare with Signal effects off before changing the glass. In `dispatch-18100`, SORT / 2 is visible through the trailer. Finish with “Brake by the spiral chute”. The number 12 is out of sight in `dispatch-21500` and `dispatch-23200`.

**Contrast spot check.** Median brightness on the tower racks almost matches the channel. The hall door has a stronger visual separation. Each sample uses encoded RGB weighted 0.2126, 0.7152 and 0.0722 on a 0–255 scale. Coordinates start at the upper left. These local samples leave out cues from texture and motion.

| Frame | Left edge | Opening | Right edge | Patch size | Starting x coordinates | Starting y |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| `tower-9500` | 52 | 52 | 51 | 40 × 65 | 872, 940, 1008 | 700 |
| `hall-5400` | 75 | 136 | 75 | 40 × 50 | 846, 940, 1033 | 421 |

### Lower priorities

- `tower-6200` shows a straight change of ground colour under the tree line on both sides of the rim. Blend the grass across that boundary. The squared clumps at lower right in `tower-14750` are most noticeable while the last frame is held.
- The Hangar shows Keyboard in `home`, while `bench` lists Tango 2 USB under Radio. “Radio model” would help distinguish the catalog part from the active input. In `fc-app`, “Start link only” would clarify the secondary action. [Open Betaflight App](../game/Afterglow.gd) already starts the link. The import preview, rate table, OSD editor and Settings switches remained legible.

## Earlier review

Reviewed 15 Northbank development stills and 13 earlier 0.3.0 signal, layout and workshop stills against the input, menu, camera and video code. A second review used 15 native 1920 × 1080 development captures. Movement, flicker, response time and physical transmitter behavior remain unverified.

## Changes under test

The Controls page now distinguishes keyboard, unbound radio, switch-bound radio and an unavailable selected radio. Calibration guidance distinguishes centered throttle from the low throttle needed for arming. The launch map labels its elevated scout view, reports the aircraft’s actual FPV angles and draws the horizontal field of view behind the pins. Camera keys work during flight and in Settings. The controller editor groups coincident response curves and samples pack voltage alongside the OSD preview. Signal and delay descriptions explain what is simulated. Camera changes show the restored angles without covering the comparison footer.

Run `python -B tests/pilot/check.py "$work" "$godot"` with a local scratch directory outside the checkout and a Godot 4.8 executable. The fixture copies the current scripts and fonts to a temporary project, isolates the test profile, substitutes an inert native core and draws the real menus headlessly. It never opens the game scene, USB devices, firmware or the pilot’s saves.

The December 26 run with the Workbench, Afterglow and copy transaction checks passed 24,491 assertions covering input, state and layout. Counts include a bounds check for each label and vary with the presentation. The four logical canvases were 1600 × 900, 2100 × 900, 1600 × 1000 and 1600 × 1200. The checks include both video formats, all eleven example pad locations, voltage placement at the last valid cell, shared response curves with and without a firmware limit, and estimated text bounds. A headless pass cannot establish image quality or physical input behavior.

The second capture set confirmed legible shared rates, the enlarged pack readout, the map cone and the keyboard start prompt. Five follow-up 1080p stills confirmed clearer scout header spacing, hidden deadband arrows and arm binding before calibration, and fine analog grain without the earlier strong-signal line bursts. The analog shader suppresses isolated bursts through 6% simulated loss and fades them in up to 15%, retaining scan and grain. The same transition preserves glyph opacity at strong reception. These thresholds refer to a game effect parameter. The change still needs moving-image review.

## Workbench

The audit reproduced a camera swap that lost the HD Compact selection when returning from analog goggles. It also found a confirmation covering the part selector, model rotation when dragging a button, and a 351-pixel gap below the parts list on the 4:3 canvas. The current changes preserve the previous HD lens and its saved angles, give notices their own space, restrict orbit drags to the preview, and use the available row height.

| Page | Keys | Action |
| --- | --- | --- |
| Hangar | B | Open Workbench |
| Workbench | Up and Down, Left and Right | Select a slot, then change its part |
| Workbench | Page Up and Page Down | Switch aircraft |
| Workbench | Shift and arrows, A | Orbit the model, change accent |
| Workbench | Ctrl+D, F2 | Duplicate the current build, rename |
| Workbench | C, Enter, Esc | Compare, fly, return to hangar |
| Rename | Enter, Esc, Tab | Save, cancel, keep focus on the name |
| Compare | Left and Right, Tab, Esc | Change reference, switch views, return to Workbench |

The fixture goes through all 47 catalog choices at each size. It checks the name field, a 23-character wide name, cancellation and confirmation, copied builds and persistence, the 32-aircraft limit, blocked duplicates in read-only mode, the factory comparison, camera restoration through goggles and transmitter changes, and orbit gestures. Keys sent during renaming and import cannot launch the aircraft. The fixture substitutes the launch action and native estimator. Flight and firmware acceptance remain separate.

The copy checks use the actual hangar and controller transaction code with a synthetic 32,768-byte EEPROM file in the scratch profile. One test fails the candidate controller open. A second deliberately points the final save at a missing directory. Both leave the source aircraft selected and its bytes unchanged. A subsequent normal Ctrl+D creates one independent, selected copy.

Sixteen pre-Afterglow captures covered Workbench, Rename, Compare and Map at 1920 × 1080, 1440 × 1080, 2520 × 1080 and 1920 × 1200. Controls and text stayed in view. The 4:3 comparison table leaves extra vertical space above the footer. The later Afterglow pass used headless layout checks.

## Original findings

1. **Show instructions for the active controls.** The flight banner follows the arm binding. Controls always says to press F and tap Space. With a bound switch, the receiver requires an off-to-on edge and F can still disarm. Use the same binding logic in both places. For radio, show “Throttle low, other sticks centered. Switch arm on, then raise throttle slowly.” Substitute “Press F to arm” for an unbound radio. Group keyboard-only controls together. In Acro, “Raise or lower throttle” describes Space and Ctrl more accurately than “Climb or descend” when tilted or inverted. See `Deck.help`, `Deck.flight` and `src/radio/Input.hpp`.
2. **Separate calibration from arming.** Radio setup shows a low-throttle reminder beside instructions to center the sticks. The first wizard step correctly includes throttle. Say “Center all four axes, including throttle” before starting and reserve the arming reminder for after calibration. Explain the disabled Use radio action with “Calibrate to enable radio.” Show the Tango 2 text as an example when device identity is unknown.
3. **Explain camera perspective before launch.** The Turbine apron preview shows plenty of road. On the ground the target door sits near the lower quarter and sky fills nearly half the frame. Map uses a 1.66 m lift and 8° pitch with overrides for roof and tower. Label it “Scout view” and show actual launch tilt and horizontal FOV alongside it. In the Controls page, explain “The camera looks up. Pitch forward to bring the horizon toward center.” Show the minus and equals keys as bound in Main. Restrict optics shortcuts to flight and settings so they cannot silently edit the aircraft on unrelated pages.

## Readability and signal cues

- The 11 pins, pad list, compass, launch action and numeric flight telemetry read well at the estimated 1080p scale. The two offset turbine pins have short leaders. The selected view cone disappears into the roofs. Give the cone two thin contrasting edges and draw it before all pins. Retain the separate list for crowded targets.
- The HD controller grid has roughly 14 display pixels per column at 1080p. The voltage digits fit but the unit is tiny. Keep the grid for placement and repeat the selected value beside the row and column. In Rates the equal pitch and roll curves coincide. Label the shared curve when identical. In the 0.3.0 comparison captures a transient camera notification covers the hover explanation. Reserve a message area or clear the notification when changing pages.
- HD breakup and analog snow are visually distinct. The strong analog feed still shows thin noise lines. Near failure the analog timer and doorway become difficult to separate from snow while HD digits stay sharp over displaced blocks. Keep a clear image at good reception. Explain under Signal effects that distance and obstructions affect picture quality independently of control. The loss proxy in `video/LiveFeed.gd` does not measure RF strength. Avoid implying measured signal or adding permanent bars.
- The settings footer shows a delay estimate even with simulated delay off. Prefer “Delay off · Enable to add an estimated 28 ms video + 0 ms input” with the configured values. Changing the video system also swaps components and can restore a different tilt and FOV. Include the resulting angles in the confirmation.

For follow-up, compare the pad preview to the disarmed feed in both formats, verify the help text once per arm binding and fly a continuous doorway pass into and out of obstruction. Check whether the pilot can still judge the threshold and recover orientation when reception returns.
