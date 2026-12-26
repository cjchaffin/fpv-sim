# The virtual controller link

Most adjustments are available on the [in-game Controller screens](Controller.md). The companion App remains available for detailed inspection and the supported virtual settings.

**Keep physical flight controllers disconnected.** Kiln runs Betaflight in a simulated aircraft. You can fly without opening the App. Use these settings only in the simulator.

## Editing a tune

1. Select the aircraft. Duplicate it first if you want to preserve its tune. **Save** in the App writes to the selected virtual controller. Kiln’s separate [text import](Import.md) filters supported settings and applies them to a copy.
2. Choose **Controller → Open Betaflight App**. Use only the prefilled `ws://127.0.0.1:5761` connection. Confirm **SIMULATOR** and **SimITL** before editing. Leave serial ports, USB access and firmware updates alone.
3. Save in the App. For an OSD change wait for the Save spinner to stop and **OSD settings saved**. A grey button alone does not tell you whether the write has completed. The new layout can appear in the running controller before its write to storage. Disconnecting then can lose that change.
4. Disconnect in the App, then select **Close link** in Kiln. Check for **Link closed**. Closing a browser tab alone leaves Kiln listening. If the browser fails to open, confirm that the link closed or select **Close link** if Kiln is still listening.

### Why the wait matters

The pinned [App layout writer](https://github.com/betaflight/betaflight-app/blob/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a/src/stores/osd.ts#L523-L546) sends the display items, timers and statistics one at a time. Only the last request writes the settings to the virtual controller image. The [OSD tab](https://github.com/betaflight/betaflight-app/blob/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a/src/components/tabs/OsdTab.vue#L1498-L1519) reports success after that request.

In a 0.4.1 test with rendering capped at 24 fps, disconnecting about three seconds into the write left only the live preview changed. A repeat with a complete write kept the third profile's voltage flag after disconnect and restart. A test time is not a reliable delay for another PC. Use the completion indication.

## What stays open

Ordinary flight starts with both services off. **Start link only** (**Start link** in 0.4.0) enables them without opening a browser. Both listen on IPv4 loopback on this PC.

- [The App host](../game/LocalApp.gd) serves files from the bundled ZIP at `http://127.0.0.1:53761`. Use a trusted package. The [exported game](../game/Tuning.gd) checks the ZIP against its build digest before serving it. Editor sessions skip this check. The browser receives instructions to block device access. Browser support varies and other pages opened through links have their own rules.
- [The virtual controller](../firmware/bf_flight.cpp) accepts live Betaflight commands (MSP) over WebSocket on port 5761. The text import filter does not apply here. **There is no client login.** The [origin filter](../firmware/BfTargets.cmake) permits local HTTP pages, the official Betaflight App, supported desktop App origins and clients with no origin. Other local software can change the tune. Use one trusted client at a time.

While linked, Kiln centers stick input, holds throttle low and blocks simulated motor drive. Switching to another **Kiln controller tab** or leaving Controller also stops both services. The browser window can remain open. Stock demos use a temporary controller with the link disabled.

## Radio input

Kiln scans Windows joystick devices at startup and on rescan. The [radio adapter](../src/radio/Radio.hpp) reads axes and buttons. Motor commands feed the [simulated flight model](../src/Kiln.cpp). Kiln has no control over a transmitter’s separate radio output. Use USB joystick mode and [check calibration](Radio.md). If Kiln detects loss of the selected radio in flight, it pauses for reconnection and a rescan.
