# Battery warning timing on guide replays

Mesa's Chimney guide briefly draws the stock K5 pack below 21 V. The virtual controller can catch or miss the dip depending on when the last guide ended. The warning and the on-screen display (OSD) vary. The aircraft follows the same line in this test.

## What changed

These are one-based 1 ms ticks in the final 21,100-tick replay on virtual controller `852049740fafd835`. Ranges include both endpoints.

| History in this process | `battery_state` warning | HD canvas contains `LOW BATTERY` |
| --- | --- | --- |
| Start with Chimney | None | None |
| Play the first six guides in order | 14,879–15,078 | 14,927–15,092 |
| Restart Chimney after 10,550 ticks | 14,879–15,078 | 14,944–15,110 |

Loaded voltage crossed below 21 V only at ticks 14,877–14,881. The warm warning started at 20.872 V and cleared at 21.742 V. The display refreshes independently. In the six-guide case the canvas already read 22.5 V when the warning first appeared. Voltage and current glyphs also refreshed at different times before the dip. These are firmware canvas measurements. [The game](../game/Main.gd) normally polls about every 33 ms when the OSD is enabled.

All 120 input bytes and the first 64 of 68 output bytes matched on every tick across all three runs. Only the low byte of `battery_state` differed from cold for 200 ticks. Both warm traces matched in full. All three finished at (23.021238, 18.266246, −142.657222) m with 103.200809 mAh used.

## Why timing survives reset

[The host wrapper](../firmware/bf_flight.cpp) reboots and settles the virtual controller. `bfb_battery_reset` calls `batteryInit`. The virtual clock keeps advancing. In the pinned SimITL scheduler, rebuilding the queue and resetting statistics preserve each task's `lastExecutedAtUs`. Betaflight's `TASK_BATTERY_ALERTS` checks voltage at 5 Hz. Its next check can land at a different point in the new guide.

SimITL truncates loaded pack voltage to centivolts. For stock 6S at 350 cV per cell with 1 cV pack hysteresis, `battery_fake.c` enters warning at or below 2,099 cV and clears above 2,100 cV. The stock warning delay is zero. One sample can therefore hold a warning through the next 200 ms.

## Reproduce

Use a private copy of the [native contact harness](../tests/flight/contacts.cpp) with the [stock tapes](../tests/flight/contacts.py) and synthetic flat launch pads. Start each table row in a fresh process. Keep one DLL loaded per row. Use `DemoSession` with `:demo:`, HD and port zero for each guide. The six predecessors are `apron`, `cooling`, `dispatch`, `tide_cranes`, `tide_ship` and `wash`. For the third row call `bf_reset` and recreate the aircraft in the same session. Save each `bf_input` and `bf_output` pair and read `bf_osd` just after `bf_step`, before physics advances.

For a shorter check, start disarmed at rest with 6S and 25.2 V. Run 149, 150 or 151 ticks before a warm reset. Feed 20.995, 21.005 and 21.015 V for 200 ticks each. Warning began at tick 79, 78 or 77 respectively, held through the middle block and cleared 400 ticks after entry. A 350-tick prefix also gave 78. A separate immediate second reset shifted one later transition by 1 ms on both attempts.

Keep guide order fixed for warning comparisons. For exact controller comparisons use a fresh process or the [checked cold restart](Cold-Restart.md) used by practice. Leave the shared clock, thresholds and warm flight scheduling intact. See also the [Acro reset checks](Acro-Reset.md).
