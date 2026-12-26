# Kiln FPV 0.4.3 · nine guided flights

On the [map](Locations.md), choose **Meridian Plaza** and press **2** to watch Crown dive. At the first gold frame, pause with **Space** and press **Tab** for half speed. Resume and watch the stick positions on the way down. **B** previews signal breakup for this replay only. **Enter** places your own quad on West crown, disarmed.

This Windows build adds Vesper loop at Tideway, Window loop at Red Mesa and Crown dive at Meridian. The four locations remain separate. See the [pilot review](PilotReview.md) for the map, replay and hangar layout checks. Keep room to brake after Double arch. The recording ends facing rock at 83 km/h.

## Measured frame intervals

The complete run of `kiln-043-d` on 26 December 2026 used a Core i5-13600K, RTX 4070 Ti, 1920 × 1080 High, a 165 fps limit and WASAPI. Each stock guided flight averaged 165.0 fps after warmup. These are process-frame intervals in milliseconds. They exclude site loading and do not measure input-to-display latency.

| Flight | Intervals | Median | 95th | 99th | Longest |
| --- | ---: | ---: | ---: | ---: | ---: |
| Turbine loop | 2,401 | 6.060 | 6.095 | 6.268 | 6.889 |
| Tower dive | 2,327 | 6.061 | 6.125 | 6.247 | 10.773 |
| Dispatch roll | 3,721 | 6.061 | 6.150 | 6.338 | 7.419 |
| Crane alley | 2,418 | 6.059 | 6.136 | 6.211 | 7.028 |
| Vesper loop | 4,348 | 6.059 | 6.130 | 6.284 | 7.639 |
| Double arch | 2,748 | 6.060 | 6.144 | 6.279 | 10.857 |
| Window loop | 3,375 | 6.061 | 6.159 | 6.289 | 9.169 |
| Art walk | 1,857 | 6.059 | 6.134 | 6.391 | 9.241 |
| Crown dive | 3,391 | 6.060 | 6.137 | 6.285 | 8.315 |

Five of 26,586 intervals exceeded 8.33 ms. The full run reported zero simulation drops, zero clamped time and zero audio skips. The [solver replay](Route-Contacts.md) found no contact after lift-off in 166,950 simulated ticks. This tests agreement with the packaged virtual Betaflight run. Real aircraft and transmitter response remain unmeasured.

**A separate first Northbank pass failed the strict check.** Tower dive had one 99.202 ms interval, 29 audio buffer skips and a 163.9 fps mean. Dispatch roll reached 18.593 ms. There was no simulation time loss. The full pass above ran separately and did not reproduce the hitch. The cause remains open. See the [benchmark instructions](Locations.md) and [report reader](../tests/flight/bench_report.py) to repeat the measurements.

## Local package checks

The export manifest covered 113 inputs and 30 staged files. All 203 PCK entries, 412 companion archive members and 25 notices passed the package audit. The Windows dependency check was static. A clean-path launch of the installed copy loaded the virtual firmware and reset in 38.485 ms. The installed game passed 166 map checks and three checks after restart.

The same map checks ran on the stage at 1440 × 1080, 1920 × 1080 and 2520 × 1080 with Vulkan. The stage also passed 142 Northbank checks, 41 settings writes and 65 restart assertions, 12 video assertions and a scripted drive with audio. The [isolation test](../tests/TestIsolation.py) rejected 26 unintended starts, accepted the valid case and preserved all 135 sentinel files. Every run used disposable data.
