# Virtual flight modes

On a supported virtual Betaflight aircraft, open **Controller → Modes**. Try assigning **Angle** to **Mid** and **Horizon** to **High**. Click each position under **Preview only** to check the result. Previewing leaves the quad disarmed and the saved aircraft unchanged. Choose **Save settings** to keep the assignments for this aircraft or **Revert** to discard the draft.

| Flight key | Virtual AUX2 position | Example result |
| --- | --- | --- |
| **7** | Low · 1000 | Acro. Centered sticks stop the rotation and preserve the bank. |
| **8** | Mid · 1500 | Angle. Centered sticks bring roll and pitch toward level. |
| **9** | High · 2000 | Horizon. Leveling fades with larger stick movements. |

Use the same keyboard keys when a radio supplies the sticks. Low always selects Acro. Both assisted modes default to **Off**. Any unassigned position selects Acro. Each position can select only one mode. To swap the assignments, turn one mode off first, move the other, then assign the free position.

## Arming stays separate

The protected AUX1 row shows the pilot's existing arm control. **Switch ON** describes the switch position. The quad stays disarmed in setup. Before rearming in flight, lower the throttle, center the other sticks and return a bound switch fully to OFF. MID does not count as OFF. With no switch assigned, use **F** when prompted. Open [Radio setup](Radio.md) to change a binding after saving or reverting pending edits.

## What the simulator stores

The [Modes view](../game/aircraft/ModesView.gd) uses an aircraft's `mode_ranges` with two fields, `angle` and `horizon`. Each stores 0 for Off, 1500 for Mid or 2000 for High. The virtual selector resolves integer positions 1300–1699 to Mid and 1700–2100 to High. Unsupported assignments are ignored. A conflicting pair disables both assignments. An invalid position resolves to Acro.

The position numbers belong to Kiln’s virtual selector. They do not change a transmitter, write Betaflight CLI ranges or send an AUX2 radio channel. During supported simulated flight, the host can request a level mode for one [virtual controller step](../firmware/bf_flight.h). Actual firmware mode flags can update after the request. The preview shows the draft’s requested mode. The firmware and arming interlock govern flight.

## Isolated view checks

The [synthetic test](../tests/flight/ModesViewCheck.gd) runs with Godot 4.8 in a disposable profile and minimal scratch project. Copy `game/aircraft/ModesView.gd` to `aircraft/ModesView.gd`, the test to the project root and the Barlow Medium, Barlow SemiBold and IBM Plex Mono Medium files from `game/fonts` to `fonts`. Use a minimal `project.godot` with no main scene or native extension. No editor import is needed.

```powershell
& $godot --headless --audio-driver Dummy --path $fixture --script res://ModesViewCheck.gd
```

On 26 December 2026 UTC the view passed 17,842 checks. The test evaluated all seven valid assignment pairs at every integer position from 0 through 2200. It also checked stale switch readings, disabled firmware, draft isolation, JSON round trips, occupied ranges, preview behavior and 32 layouts measured with the game fonts. This test covers the editor and selector logic. Firmware response, in-flight transitions, disk persistence and rearming require separate integration checks.
