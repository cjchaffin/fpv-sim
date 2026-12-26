# Bringing Betaflight settings into Kiln

Use a local text copy. Kiln reads a supported subset of Betaflight CLI settings into a **duplicate virtual aircraft**. This is a merge. A value missing from a diff keeps the duplicate's existing setting, even if the export contains `defaults nosave`. That matters when your physical aircraft and Kiln start with different defaults.

## First import

1. Save the aircraft's current edits. Match its parts and camera in Kiln first. Choose analog for a 30 × 16 layout or HD for a 53 × 20 layout. Confirm that **Controller** shows Betaflight, disarm and close the App link.
2. Choose **Controller → Presets & CLI → Choose a file**, or drop a single text copy onto the controller page. Use nonempty UTF-8 or ASCII up to 256 KiB. The chooser accepts a text export with common extensions such as `.txt`, `.diff`, `.dump` or `.cli`. A binary Blackbox recording or controller image cannot supply these settings. To try the workflow without a file, choose one of the [three built-in presets](Presets.md).
3. Review every page. The report uses the copy's physical line numbers. **Apply** passes a supported command, **translate** rewrites a known alias, and **skipped** or **hardware** leaves that line out. The counts include profile selectors. A valid selector alone can change the active profile even if other settings were skipped. Check the final selectors and the actual rate family before applying.
4. Choose **Apply to copy**. Kiln opens a temporary duplicate and applies the accepted commands to its own controller. The duplicate joins the hangar only after the controller opens, the import succeeds and the hangar saves. Your original aircraft remains selectable and the source text stays unchanged.
5. On the duplicate, check **Rates**, **PID gains**, **Battery**, **OSD** and the active profile numbers. Compare the intended values in the **Betaflight App** using only this aircraft's virtual link. Pay particular attention to D and D Max, voltage thresholds, visible OSD profile and the saved axis limits. Close the link and make a short test flight before relying on the imported feel.

A short explicit tune is easier to verify than a full board dump. Include each intended axis, the family and final profile selections, even when a diff omits unchanged values. Keep the original file intact and edit another local copy to resolve unsupported lines.

### If the copy fails

If setup, import or saving fails, Kiln keeps the original aircraft selected, clears the pending import and refreshes the original settings. Read the reason on the controller page, resolve the storage or controller problem and choose the text file again. The final import report appears only after the new aircraft has been saved.

If a previously tuned controller is missing or damaged, preserve its files. **Create a clean copy** keeps the aircraft's parts and starts a separate virtual controller with Kiln's stock tune. That aircraft must also open and save successfully before it joins the hangar. This action does not recover the missing tune. The original can remain offline until its valid controller files are restored. A read-only hangar or a full hangar of 32 aircraft cannot accept a new copy.

## What the importer transfers

The target is Kiln's pinned Betaflight 2025.12.0 beta build. [The input filter](../firmware/bf_import.cpp) rebuilds commands from recognized names and validated numbers. It never sends the original text to the CLI. Case and the spaces around `=` are flexible, `#` starts a comment, and numbers below are CLI integers.

| Command or field | Meaning and limits |
| --- | --- |
| `profile N`, `rateprofile N` | Independent PID and rate indices 0–3. Kiln displays 01–04. A missing selector uses the active profile. The final valid selectors remain active. An invalid selector suspends its dependent fields until a valid one appears. |
| `rates_type` | ACTUAL or BETAFLIGHT. Numeric aliases 3 and 0 translate to those names. If omitted, the stored family of the addressed profile applies. An unsupported family suppresses dependent rate fields there until a supported family is explicitly selected. |
| `roll_rc_rate`, `roll_srate` | Also `pitch` and `yaw`. ACTUAL accepts 1–200 and 0–200 in tens of degrees per second. For example 14 and 70 represent a center sensitivity of 140 and a target maximum of 700. BETAFLIGHT accepts 1–255 and 0–100 in hundredths. For example 100 and 70 represent 1.00 and 0.70. |
| `roll_expo`, `roll_rate_limit` | Also `pitch` and `yaw`. Expo 0–100%, limit 200–1998 degrees per second. `roll_rc_expo` and its pitch and yaw equivalents translate to `*_expo`. |
| `p_roll`, `i_roll`, `d_roll`, `f_roll` | Also `pitch` and `yaw`. Base P/I/D gains 0–250, feedforward 0–1000. D-min and D-max commands are specifically reported and skipped. |
| `yaw_motors_reversed` | ON or OFF. Numeric 1 and 0 translate to ON and OFF. Changes virtual spin direction. |
| `vbat_warning_cell_voltage`, `vbat_min_cell_voltage` | Centivolts per cell, 100–500. For example, 350 means 3.50 V. Warning must be at least the minimum. The minimum must be below the controller's saved maximum, normally 430. The copied maximum is skipped. |
| `osd_<element>_pos` | Native 16-bit position word, 0–65535, subject to the current canvas and the voltage margins below. |

**A few fields do not reproduce a complete tune.** Differences in rate family, feedforward smoothing, filters, D boost, throttle curve or limits and the simulated parts can change the result. Older D-min settings cannot be substituted for current D-max by name. Even when a base D gain transfers exactly, [the firmware clears an existing D Max below that D gain](https://github.com/AJ92/betaflight/blob/7bd98d801061575fa24cdb1fb1e468a0294eceda/src/main/config/config.c#L269-L275). Review them together.

The importer skips hardware setup, serial ports, resources and timers, AUX modes, mixer selection, receiver mapping, motor protocols, orientation, sensor alignment, filters, VTX tables and arbitrary commands. It also omits `defaults`, `save`, the OSD profile selector, video-system choice and names. The simulator supplies its own save operation. Hardware omissions are separated where recognized. Other out-of-subset lines may appear under **skipped**.

### Merges, duplicate lines and errors

- Accepted commands run in file order. Repeating a field in the same profile means the last **accepted** value wins. A later invalid value does not cancel an earlier valid one.
- A malformed or out-of-range line normally skips just that line. Mixed imports can succeed partially. Nothing is applied when there are no supported commands. The report can shorten skipped lines on very large files and says when it does. If all accepted commands cannot fit in the 64 KiB report, the import is refused.
- Switching families can put an untouched axis outside [the chosen family's bounds](https://github.com/AJ92/betaflight/blob/7bd98d801061575fa24cdb1fb1e468a0294eceda/src/main/fc/controlrate_profile.c#L70-L76). The entire import is blocked if the final plan would clamp a rate. Explicitly set all affected axes.
- An inconsistent battery pair also blocks the whole import. [Betaflight otherwise resets the voltage endpoints](https://github.com/AJ92/betaflight/blob/7bd98d801061575fa24cdb1fb1e468a0294eceda/src/main/config/config.c#L527-L533) when the minimum reaches the saved maximum. Kiln checks the actual maximum before applying, including when the text lists a different maximum.

### OSD positions

The 29 supported element names use the prefix `osd_` and suffix `_pos`.

| Group | Names |
| --- | --- |
| Battery | `vbat`, `avg_cell_voltage`, `current`, `mah_drawn`, `wh_drawn`, `battery_usage` |
| Attitude and flight | `crosshairs`, `ah`, `ah_sbar`, `flymode`, `throttle`, `g_force`, `flip_arrow` |
| Navigation | `gps_speed`, `gps_sats`, `home_dir`, `home_dist`, `flight_dist`, `compass_bar`, `altitude` |
| Status and tuning | `warnings`, `disarmed`, `craft_name`, `tim_1`, `tim_2`, `pid_roll`, `pid_pitch`, `pid_yaw`, `motor_diag` |

Only the active layout bank changes. The other bank survives a camera switch. Position import does not configure the underlying timer, sensor or GPS fix. Overlapping elements can obscure one another.

[Betaflight's packed layout](https://github.com/AJ92/betaflight/blob/7bd98d801061575fa24cdb1fb1e468a0294eceda/src/main/osd/osd.h#L56-L83) uses bits 0–4 for X, 5–9 for Y, bit 10 for the extra HD X bit, bits 11–13 for visibility in OSD profiles 1, 2 and 3, and bits 14–15 for element type. X and Y start at zero. Profile 1 adds 2048. For example, 3301 puts a profile-1 item at HD column 37, row 7. The importer preserves the source word. It does not move or scale items across layouts.

Positions outside the canvas are skipped. Visible pack and average-cell voltage labels need six cells, including the battery icon and unit. Their leftmost X can be at most 24 on analog and 47 on HD. A visible word that would clip is skipped and reported. A hidden item may retain a valid in-bounds anchor closer to the edge. The in-game voltage visibility toggle operates on profile 1. The Betaflight App can change the active OSD profile separately.

## Synthetic regression examples

These examples exercise the virtual controller only. They contain invented hardware lines for skip tests. Keep them off physical aircraft.

| Example | Expected result on the stock controller |
| --- | --- |
| [4.x-style diff](../firmware/tests/imports/legacy-4x.diff.txt) on analog | PID 02, rate 01, BETAFLIGHT. Full roll about 666.7°/s. Pack voltage at (3, 4). 40 accepted, 12 skipped and 15 hardware lines. |
| [Current-style dump](../firmware/tests/imports/current.dump.txt) on HD | PID 03, rate 04, ACTUAL. Full roll 810°/s. Pack voltage at (37, 7). 123 accepted, 42 skipped and 12 hardware lines. |

The [offline regression](../firmware/tests/imports/check.py) expects a Win64 Python process, a built DLL and an absolute scratch path outside the checkout. It creates synthetic controller folders under scratch, reads no personal settings and opens no listener.

```powershell
python -B firmware/tests/imports/check.py --dll "$env:KILN_BF_DLL" --scratch "$env:KILN_IMPORT_SCRATCH"
```

The development DLL with SHA-256 `20DB87CB98A01B542A92A85F00ADB362FD6C4D6D41898956ADDAADF33E283CB5` passed both examples, four-profile readback, 29 position keys, mixed visibility flags, rate and voltage limits, duplicate and malformed lines, hardware omission, rejected corrupt images and rollback after a forced write failure. Preview and import into a separate copy preserved the source controller files. This verifies the documented subset on synthetic data. Compatibility with a particular aircraft still needs comparison against that aircraft's own settings and flight response.
