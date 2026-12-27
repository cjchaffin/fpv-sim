# Kiln FPV 1.5.1 pilot check

This local Win64 build is ready for pilot feedback. The hangar should show **1.5.1**. The flight tracer is outside this build.

## Before flying

Close other copies of Kiln and back up the entire `%APPDATA%\KilnFPV` folder. All versions share it. Open `Kiln.exe` from the 1.5.1 folder and keep the companion files beside it.

## Five-minute flight

1. In the hangar, press **B** twice. Pick a preset, check its pack and tune, then open **M** from the hangar to try a crosswind at Northbank.
2. Turn on **Infinite battery** in Settings and launch free flight. With the keyboard, press **F** when prompted, then tap **Space** to lift off. Punch the throttle and release it. Voltage should dip under load and recover without losing charge. Press **R** to reset.
3. Return to the hangar and press **K** for the Apron Circuit. Check whether the next turn is clear at speed. Try clipping a gate post, restart, then fly a clean lap. Races still drain the pack.
4. Export the stock course twice. Expect one custom copy alongside the original. Reopen it after restarting Kiln. If you edit that copy, exporting the original again should preserve your edits.
5. Restore your preferred wind and battery settings. For any problem, note the aircraft, pad, input method and last action. Mention whether a reset or restart clears it.

## Returning to an older build

If you bind a USB flight mode switch, clear that binding in Radio Setup before returning to 1.5.0 or an RC older than RC4. Those versions cannot read FPVR2 calibration. Alternatively, close Kiln and restore your earlier pilot backup.
