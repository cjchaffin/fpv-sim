# Workbench

Press **B** from Free flight. The top left shows which aircraft you are editing. Each aircraft owns its parts, Match inputs, cameras and virtual controller tune. The factory K5 starts at 670 g with a 6S pack and a 25° HD camera. The [catalog](Catalog.md) covers 16 slots.

## A first build in two minutes

1. Select **Frame**. Choose **Browse** or press **P**.
2. Highlight **Dash X 212**. Tap **Tab** to swap between the fitted and preview models. Try dragging the model or holding **Shift** with the arrow keys to see the electronics. Check the weight, wheelbase and gap between propeller discs. On a factory K5, the 212 mm frame also needs a mini controller, a mini ESC and 5-inch props.
3. Press **Ctrl+D** to put all four changes on a new aircraft. The copy opens with the same tune. **C** compares it with the original. Use **Tab** on Compare to see the part lists. **Esc** takes you back.
4. On the copy, select **Motors**, press **P** and choose **2207 · 2550 KV · 4S**. The preview lists a 4S 1500 mAh battery. **Enter** accepts the preview. With virtual Betaflight, check **Controller → Motors**. A low output limit can prevent a 4S build from climbing.
5. In Workbench, **Enter** now starts a flight. After a reset the aircraft waits on the pad with a fresh pack at your selected charge. Release the sticks, wait for the prompt, then press **F**. Tap **Space** to lift on the keyboard.

For a different feel, start with the original and try **Relay X 242**, **1680 KV** motors, **5.2 × 4.0** two-blade props and a **6S 1800 mAh** pack. Use the same line in still air and pay attention to braking and recovery. See the [component table](Component-Expansion.md) for four repeatable builds.

## Stay in the fitted class

In Workbench, press **P** and click **All classes** or press **F**. The list keeps compatible choices that retain the fitted hangar badge after linked changes and Match adjustments. For example, a K5 can still preview a 2550 KV motor with a linked 4S pack. Switching on the filter while previewing a different class returns to the fitted part. Press **F** again to see every choice.

The filter lasts until you leave Browse. If the fitted build has a conflict, all choices stay visible so you can repair it. Check the warning and linked edits before applying. These are simulator estimates only. Changing the badge does not retune the aircraft.

## Which edits are saved?

| Control | Result |
| --- | --- |
| Up/down on the bench | Select a component slot. |
| Left/right on the bench | Fit a single change immediately. Kiln shows a preview first if other parts or matched inputs would change. |
| P, then arrows or mouse wheel | Browse a slot without changing your aircraft. Page Up/Down browses other slots. |
| Tab in a preview | Show your current aircraft or the proposed build. The smaller comparison values follow the other build. |
| Enter or Ctrl+D in a preview | Apply the proposed selection to this aircraft or to a copy. Check the **Also changes** list first. |
| Esc in a preview | Discard the proposed edit. |
| Page Up/Down on the bench | Switch aircraft. F2 renames, A changes the accent and Ctrl+D duplicates. |

A copy needs a free slot in the 32-aircraft hangar. If storage or the controller rejects a part change, Kiln returns to the prior selection. Back up your complete KilnFPV data directory with the game closed before trying an older build. Older versions can drop new IDs or options.

**Match.** Any onboard change clears an entered all-up weight. A battery swap also clears starting charge and resistance, even when a motor change prompted the swap. A compatible goggle swap leaves the aircraft measurements alone. Press **M** on the bench to review the [flight inputs](Aircraft-Matching.md).

**Camera kits.** Choose the camera, transmitter and goggles for each format. Settings can switch between the two [remembered kits](Video-Kits.md). Tilt and field of view follow each lens. To try a part's delay, open **Settings → Latency lab → Use parts**. Off leaves the queues at zero. Custom keeps your selected delays.

**Model limits.** The dimensions in the preview describe the boxes used for mass distribution. A motor or propeller row shows four units. Offboard devices add no aircraft mass. The [source list](Catalog.md) identifies the few manufacturer fields. Most parts, drag, electrical constants, delays and handling are estimates. The simulator cannot certify physical fit or flight performance. See the [flight envelope](Component-Envelope.md), [launch behavior](Pad-Rest.md) and [save upgrade checks](Parts-Upgrade.md).
