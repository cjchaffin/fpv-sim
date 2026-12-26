# Limits and recovery

The [build ledger](../outputs/Build-Status.md) identifies the current Windows folder. The [flight card](../tools/Flight%20card.txt) in source follows development. Use the card in your own package for its exact controls.

## Pilot troubleshooting

| Symptom | What to check |
| --- | --- |
| Nothing happens when I press F. | Release flight keys, including Space. Hold roll, pitch and yaw centred and throttle low. Wait for the arm prompt. With an arm switch bound, cycle it fully off, then on. F still disarms. |
| The battery is empty. | Press **R** to restore the aircraft's saved starting charge. Lower throttle and center the sticks before rearming. Change the starting percentage under **Workbench → Match**. |
| A 4S build spins up but stays on the pad. | Check **Controller → Motors**. A low motor limit can leave the build short of thrust. Compare a copy at 100% in the simulator and try a lighter build or the 2550 KV winding. See the [flight margins](Component-Envelope.md). |
| The Workbench opened a preview while I was stepping through parts. | The change replaces other parts or clears a Match input. Review the list. Press **Ctrl+D** for a copy, **Enter** for the current aircraft or **Esc** to leave it unchanged. |
| 8 or 9 has no effect. | Use virtual Betaflight and save an assignment under **Controller → Modes**. Both assisted modes start off. A reset selects Acro. |
| My all-up weight reverted to an estimate. | Changing an onboard part clears the previous mass entry. Re-enter the weight for the new combination. Battery changes also clear resistance and starting charge. |
| Throttle won't centre during setup. | Centre both sticks, including throttle, for the first calibration hold. Keep throttle low for arming. Confirm the correct device in the live bars. See [radio setup](Radio.md). |
| I paused and can no longer fly. | Rescan the selected transmitter or choose keyboard. Re-entering radio setup resets the paused attempt. A bound switch must return to off. |
| The flight screen still says “Flight frozen.” | In 0.4.1 and 0.4.2-maps, a focus message can linger after a quick resume. Follow the current arm prompt and tap Space after arming to restore keyboard throttle. Version 0.4.3 clears stale pause and radio messages when leaving those pages. |
| A map will not open. | Keep the files from one build together. A failed selection stays on the earlier map. If the last saved location cannot load at startup, Kiln tries Northbank. If no usable site opens, start from a complete build folder. |
| The picture breaks up behind a building. | Turn off **Settings → Signal effects** to remove simulated video loss in free flight. Guided flights in 0.4.3 start clear. **B** toggles those effects for the current demonstration. |
| I only see one example or the wrong flight in the latency lab. | The lab follows the selected location. Select Violet City in Maps, then open Settings → Latency lab for the night flights. The earlier four-map build has no Violet City. |
| Daylight does not change the sky in Violet City. | The night district has a fixed sky. The selected light returns on the next daylight map. |
| The ship's reflection disappears near the edge of the picture. | High and Ultra reflect visible surfaces in Tideway. Objects outside the camera view can disappear from the reflection. Low keeps sky reflections only. |
| The image stays still after pressing L. | The delay inspector freezes the aircraft. Use **Tab** in an FPV view to compare the two moments. **L** or **Esc** leaves inspection and preserves the pause in free flight. |
| My launch pad did not stick after restarting. | The selected location can remain usable after a failed save. Check for a storage warning. Once the folder is writable, select a pad again. |
| A second copy cannot open the hangar. | Use the running copy or close it first. Older 0.2.0 and 0.3.0 versions lack the lock. All Windows versions share the pilot directory. |
| The controller is offline. | Leave the original files intact. Check the selected aircraft. **Create a clean copy** supplies a fresh tune on a different aircraft. Kiln Acro has a separate rate profile. |
| Retry here is dimmed. | Seek back on the current paused flight. A clip opened from disk is for review. Editing optics or a tune, losing the beginning of the command history or exhausting the battery at the selected point can prevent retry. [Practice limits](Practice.md) |
| A retry paused but nothing moves. | Resume with **Esc**. For a previously armed moment, centre the controls, keep throttle low and arm again. Be ready to add throttle. Cancelled or mismatched replays require **R**. If the tune changed or went missing, reopen the aircraft first. |
| I selected a ghost but cannot see it. | Use a named pad and a recording that starts before the first arm. Reset to line up the launches. The ghost disappears very close to the camera, at long range, behind obstacles or after disarming. |
| I saw a brief battery alert on a guide but cannot reproduce it. | [The 5 Hz warning clock](Acro-Reset.md) can sample a short sag differently after repeated guide resets. On Mesa the warning lasted 0.2 s in one order. Flight commands, pack values and motion match. |
| I see a save or read-only warning. | Keep the hangar, backup and controller files together. Avoid launching an older version against a newer save. A draft that did not commit needs a retry or Revert. |
| Kiln asks about changes when I quit. | **Esc** keeps the session open. Finish a rename or save a draft in Match or Controller. If a hangar write failed, clear the obstruction and choose **Retry save** to save and close. For a read-only session, keep a note of changes you want to repeat. **Ctrl+Q** or the quit confirmation discards uncommitted edits. |
| I jumped to a cue and the picture stopped. | Rewinding a long guide replays the stick inputs from launch. Check the progress bar, then press **Space** to resume. **R** starts over and **Esc** returns to the map even during the replay. |
| Windows blocked a save. | Close other copies and any application holding the hangar file open, then retry. If a rollback warning appears, preserve the entire folder including any `.bak`, `.rollback-` and `.recovery-` files. Avoid further edits until the two save generations are checked. |
| The App will not connect. | Use the bundled ZIP from this exact export. Close a previous session inside Kiln, then retry. Verify the loopback address and SimITL target in the [controller guide](Virtual-Controller.md). |
| My layout changed and then reverted. | In the Betaflight App, wait for **OSD settings saved** before disconnecting. The layout is transmitted in many individual writes. In Kiln's own editor use **Save settings**. |
| The image breaks into blocks or lines. | Turn off **Signal effects** and repeat the line. If the artifact remains, report the pad, viewpoint, graphics setting and video format. |
| I see a border or the view seems tilted. | Analog and HD preserve sensor aspect ratios. The scout view sits above the pad. In Acro the camera tilts upward relative to the frame, and the aircraft stays banked when the sticks centre. |

## Evidence boundaries

- **Flight.** Stock mass, inertia, drag, propwash, ground effect, wind, motor and battery behavior include estimates. A matched static test covers one motor and prop combination. The remaining builds need measured inputs. Neither handling nor catch timing has been validated against the owner's aircraft. See [flight evidence](Flight.md) and the [trace comparison procedure](Trace-Comparison.md).
- **Devices.** Automated input checks use simulated Windows joystick responses. Physical Tango 2 channel order, switch behavior, travel and latency still need a pilot. A transmitter that repeats stale values while its USB connection remains healthy may appear connected.
- **Firmware.** The pinned SimITL fork reports Betaflight 2025.12.0 beta. The importer supports selected text settings. Hardware commands, full controller backups, flashing and model transfer to real aircraft are outside scope. The local controller link has no client authentication. Close it when finished.
- **Replays.** A [stick filter reset](Acro-Reset.md) restores stock Acro motion after fast turns. The simulated battery warning may change one 200 ms sample earlier or later after a warm restart. A warm restart in Angle or Horizon can also change motor commands. The guided flights use stock Acro.
- **World.** The six locations load separately. Estuary Quays covers a 4 km square and resets beyond ±2,005 m on either horizontal axis. The five smaller areas reset beyond ±255 m. The height limit is 183 m above the map datum. Distant hills are scenery. Water is solid. Fine vegetation and decorative surfaces can be non-solid. Frame and rotor collisions use swept proxies. No deformable wreckage or permanent component damage is simulated.
- **Display and sound.** Delay values are model inputs. End-to-end controller, monitor, speaker and headset latency remain unmeasured. Full-size screenshot writes can stall the capture harness. Benchmark runs exclude capture. Motor audio is synthesized and wind sound uses ground-relative speed.
- **Performance.** The recorded results come from one Windows PC. Achieved frame times depend on resolution, quality, GPU load, frame cap and driver. Replaying a 30 Hz input schedule on a 1 kHz physics loop is a determinism test, separate from measuring an actual 30 fps render.

## Useful feedback

Report the version, pad number, aircraft, active controller, input method and shortest repeatable sequence. On a catch, note the throttle point, how much room remained and whether the aircraft kept too much or too little speed. For a visual issue, identify the landmark and direction. Keep configurations, raw traces and personal data out of public issues.
