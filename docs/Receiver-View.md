# Receiver monitor

Open **Controller → Receiver** to check how the simulator interprets the sticks. Move one control at a time. **Raw USB axes** shows the Windows input slots X, Y, Z, R, U, V, S1 and S2 on a −1 to +1 scale. A dash means the slot is unavailable. **Mapped sticks** shows the calibrated channels in the virtual controller’s AETR order.

| Channel | Normalized input | Estimated RC equivalent |
| --- | --- | --- |
| Roll | −1 left, 0 centered, +1 right | 1000, 1500, 2000 |
| Pitch | −1 back, 0 centered, +1 forward | 1000, 1500, 2000 |
| Throttle | 0 low, 0.5 halfway, 1 high | 1000, 1500, 2000 |
| Yaw | −1 left, 0 centered, +1 right | 1000, 1500, 2000 |

The angular channels include the [radio deadband](Center-Check.md). Throttle uses the full calibrated range. The monitor samples before simulated input delay, rates and expo. It converts roll, pitch and yaw to the nearest integer at `1500 + 500 × input` and throttle at `1000 + 1000 × input`. The numbers approximate a conventional channel scale. Kiln supplies normalized input to its [virtual controller](../firmware/bf_flight.cpp). It does not measure transmitter pulse widths or read back filtered flight-controller channels.

The arm indicator shows the assigned switch position. **MID** means the switch is between OFF and ON. **F** means keyboard arming is assigned. Setup keeps the aircraft disarmed. With the keyboard selected, a calibrated radio can still be previewed. Flight continues to use the keyboard.

If the raw axes move but the mapped values stay blank, choose **Radio setup** and complete [calibration](Radio.md). A disconnect clears both sets of readings. Reconnect and rescan before switching back to radio input.

## Synthetic checks

The [view](../game/aircraft/ReceiverView.gd) draws the latest setup sample. Its only action opens Radio setup. It cannot poll a device, alter a binding or save settings.

The [headless test](../tests/radio/ReceiverViewCheck.gd) runs in a disposable Godot 4.8 project outside the checkout. Use an isolated user profile and a minimal `project.godot` with no main scene or native extensions. Copy the following files into that project. The test loads the fonts directly without an editor import.

| Source | Destination in the disposable project |
| --- | --- |
| `game/aircraft/ReceiverView.gd` | `aircraft/ReceiverView.gd` |
| `game/fonts/Barlow-Medium.ttf`, `Barlow-SemiBold.ttf`, `IBMPlexMono-Medium.ttf` | `fonts/` |
| `tests/radio/ReceiverViewCheck.gd` | `ReceiverViewCheck.gd` |

```powershell
& $godot --headless --audio-driver Dummy --path $fixture --script res://ReceiverViewCheck.gd
```

On 26 December 2026 UTC the fixture passed 6,267 checks. It covered 1,001 integer equivalents per scale, gauge motion, missing slots, calibration, keyboard preview, switch positions, disconnect and stale readings. The layout checks measured the three game fonts across eight states at four logical widths. The fixture checks drawing commands and text bounds. It does not capture rendered frames or exercise physical hardware.
