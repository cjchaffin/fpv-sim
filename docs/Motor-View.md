# Motors & ESC

The **Motors & ESC** panel separates two saved settings from a temporary calculation. Use **Spin direction** to choose props in or props out for the virtual Betaflight controller. Use **Motor output cap** to scale each of its four commands by 50–100%. The cap belongs to the selected aircraft. The arrows adjust it by one percentage point and stop at each limit.

The default cap is 100%. When loading an aircraft, the panel and the [profile reader](../game/Profiles.gd) both use this default for missing, fractional or out-of-range caps. For example, a stored value of 49 opens at 100% with no pending edit or controller command. An ordinary copy inherits the cap. A copy with a fresh controller starts at 100%.

## Try a single channel

1. Choose **75%** for the cap, then **Half** under **Arithmetic preview**.
2. Press **M2** on the diagram. The front-right row should read **37.50%**. The three other rows should read zero.
3. Press **All four**. Each row should now read **37.50%**. Try **Full** to see all four bars reach the amber cap marks.
4. Choose **Revert** to discard the cap change or **Save settings** to keep it. Changing the test command or inspecting a motor alone leaves the aircraft unchanged. The preview resets to zero on exit.

The calculation is `command percentage × cap percentage ÷ 100`. Scaling affects the whole range. For example, a 75% cap turns a 40% command into 30%. The result represents a normalized drive command. RPM, current and thrust depend on the selected motor, propeller, battery and flight conditions. The preview runs only arithmetic. It never arms or spins a motor. Physical ESC protocols, hardware setup and hardware commands are unavailable.

## Motor order

Look down with the nose pointing up the page. CW means clockwise and CCW means counterclockwise. Compare the diagram with the [3D setup preview](Setup-Preview.md).

| Label | Native index | Position | Body X, Z signs | Props in | Props out |
| --- | ---: | --- | --- | --- | --- |
| M1 | 0 | Rear right | +, + | CW | CCW |
| M2 | 1 | Front right | +, − | CCW | CW |
| M3 | 2 | Rear left | −, + | CCW | CW |
| M4 | 3 | Front left | −, − | CW | CCW |

The [virtual firmware adapter](../firmware/bf_flight.cpp) passes motor indices through to the [host](../src/Firmware.inc) in the same order. The [flight model](../src/flight/Flight.hpp) defines the positions in `motorLocation` and the spin senses in `spin`. Reversing direction changes all four spins while preserving the slot order.

The [panel](../game/aircraft/MotorView.gd) generates one [supported virtual setting](../firmware/bf_import.cpp) when direction changes. Props out uses `set yaw_motors_reversed = ON`. Props in uses `set yaw_motors_reversed = OFF`. The panel checks the returned `props_out` flag. The separate `motor_limit` is a percentage saved with the aircraft. The host must scale the normalized Betaflight commands once, before passing them to the simulated motors. Check cap persistence separately from controller readback.

## Verify the preview

The [isolated fixture](../tests/flight/MotorViewCheck.gd) uses a synthetic settings snapshot. From the checkout, run the [two-script procedure](Setup-Preview.md#check-the-math-without-a-controller) in a fresh local work directory with these substitutions.

| Setup procedure | Motors procedure |
| --- | --- |
| `game/aircraft/SetupView.gd` | `game/aircraft/MotorView.gd` |
| `tests/pilot/SetupViewCheck.gd` | `tests/flight/MotorViewCheck.gd` |
| `res://SetupViewCheck.gd` | `res://MotorViewCheck.gd` |
| `SETUP_VIEW PASS` | `MOTOR_VIEW PASS` |

On 26 December 2026, Godot 4.8 passed 54,447 checks, including 42,840 channel calculations across 51 caps, 21 command levels, five channel selections and two spin conventions. A separate headless fixture used the deck's text and button routines with the bundled fonts. All 2,240 labels fit in 48 draws at 1600 × 900, 1600 × 1000, 1600 × 1200 and 2100 × 900 logical pixels.

These checks cover the display, draft isolation, arithmetic and controller setting text. The release check must also verify direction after a virtual controller restart, the cap after aircraft switching, zero output during disarm and failsafe, and unchanged stock flight at 100%.
