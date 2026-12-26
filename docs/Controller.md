# Fly a second tune

From **Free flight**, press **B** to open the Workbench. Select the K5 and return to the hangar. Open **Controller → Presets & CLI** and preview **Cinematic**. The preview shows each setting the virtual controller can apply. Choose **Apply to copy**. You now have a slower aircraft for smooth passes and a separate original with its own tune.

Return to the hangar and try both aircraft from the same launch. Press **M**, choose **Violet City** and select **Prism Walk**. Press **Enter** and wait for the arm prompt. On the keyboard press **F**, then tap **Space** when prompted. Compare a short **A** or **D** input. For a clean comparison keep the pack, camera, wind and simulated delay the same. **R** resets. To change aircraft, press **Esc**, return to the hangar, then use **B** and **Page Up** or **Page Down**.

## Try leveling

On the copy open **Controller → Modes**. Set **Angle** to **Mid**, **Horizon** to **High** and choose **Save settings**. Make a small bank in an open area. Center the roll input and try each position. The upper-left label shows the virtual switch position and observed flight mode when armed.

| Key | With those assignments | What to watch |
| --- | --- | --- |
| **7** | Acro | The quad keeps its bank when you release roll. |
| **8** | Angle | The controller brings the aircraft back toward level. |
| **9** | Horizon | The controller blends leveling with a more direct response at larger stick movements. |

**7** selects Acro even when the other positions are assigned differently. A reset starts in Acro. The three keys work with keyboard or radio sticks. The virtual switch cannot arm the aircraft. These settings apply to virtual Betaflight in free flight. Guided flights keep their own stock settings.

## Choose a control

Save the current draft with **Save settings** or **Ctrl+S** before changing pages. **Revert** restores the saved settings. The rate and PID selectors take effect immediately. Each aircraft has its own virtual controller. Select the copy before experimenting.

| Screen | A useful first change | What it controls |
| --- | --- | --- |
| [Setup](Setup-Preview.md) | Tap a roll arrow, then **Follow sim**. | The preview rotates independently of the simulated aircraft. Its numbered corners identify the motors. |
| [Rates and PID gains](Gain-Editor.md) | Compare the middle and full-stick rates. Select a second PID profile. | Rates request a rotation speed. The gains affect how the controller follows the request. Profile numbers on screen start at 01. CLI indices start at 0. |
| [Receiver](Receiver-View.md) | Check the mapped channels with throttle low. | The raw axes show what Kiln receives. The calibrated channels show the input before simulated delay. [Radio setup](Radio.md) includes a two-second center check. |
| [Modes](Modes-View.md) | Preview Low, Mid and High before saving. | Angle and Horizon use separate positions on a virtual AUX2 switch. ARM stays independent. |
| [Motors & ESC](Motor-View.md) | Select one motor and preview half command. | The preview leaves the motors stopped. Saving a 75% limit scales the actual simulated mixer outputs in flight. Hardware operations are unavailable. |
| [OSD](Osd-Editor.md) | Drag the voltage field and warnings apart, then save. | HD and analog remember different layouts. Amber shows the space for warnings even when there is no warning. Check the other fields by eye. |
| [Battery](Power-View.md) | Lower the charge and compare the 30 A estimate with the open-circuit value. | Charge and resistance change the pack model. Warning and Critical change per-cell alerts. **R** restores the chosen starting charge, including after depletion. |
| [In-goggles tuning](Stick-Menu.md) | While disarmed, hold **Space + Q + W** for 0.8 s, then release. | Use **W/S** to move, **D** to open, **A/D** to edit and **Q** to return. Choose **Review and save** and hold **E** to confirm. **F** cancels. A fresh neutral hold and arm action are required before flight. |
| [Presets](Presets.md) and [CLI import](Import.md) | Try Freestyle or preview a local text diff. | Review every accepted, translated, skipped and hardware-specific line. Only **Apply to copy** commits the import. |

For transmitter sticks, enter the in-goggles menu with mid throttle, yaw left and pitch forward. Keep roll centered and arm off. Return to low throttle and center the other axes between actions. The menu is Kiln's own interface to the virtual controller.

## Keep the baseline

- **Workbench → Match** overrides weight, pack resistance and starting charge for one aircraft. [The matching guide](Aircraft-Matching.md) explains when changing parts clears those values. The figures are simulator inputs. They do not establish a match to a measured quad.
- **App link** opens the [official companion](Virtual-Controller.md). Use only the included simulator endpoint. Save, disconnect, then close the link in Kiln. Hardware flashing and motor tests are unavailable. Keep real flight controllers disconnected.
- If the hangar is read only, resolve the storage warning before making changes. Controller memory and hangar settings are separate files. If the game reports that only the controller saved, verify its values before retrying. **Create a clean copy** leaves a damaged tune intact. Keep the entire pilot folder together and closed when making a backup. Older builds can discard settings they do not understand.
- [The controller fixtures](Panel-Tests.md), [mixer and flight tests](Flight-Modes.md), [matched synthetic flights](Matched-Flights.md) and [calibration tests](Radio.md) document what was measured. No transmitter, pilot logs or real aircraft are needed to reproduce the tests.
