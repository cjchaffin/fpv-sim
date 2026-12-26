# Choosing a radio deadband

If the quad turns with the sticks released, open **Radio** after [calibration](Radio.md). Lower the throttle, move any assigned arm switch fully to OFF and let roll, pitch and yaw return to center. Choose **Check center** and keep the setup screen focused for two seconds. **Cancel test** discards the sample.

The check measures movement before Kiln applies your existing deadband. This lets it see small offsets even when a live output reads zero. **Apply** accepts the suggested percentage for all three angular axes. You can keep the old value or use the manual deadband controls instead. The saved radio setting applies across aircraft. Throttle, axis directions, rates and the arming sequence stay unchanged.

For example, a brief 1.2% peak rounds up to 1.5%. One extra half point gives a 2.0% suggestion. A larger deadband suppresses more small movements and requires more stick travel before the quad responds. If repeated checks flag movement with the sticks released, verify the channel mapping and recalibrate.

## What qualifies for a suggestion

The [native check](../src/radio/Input.hpp) uses each axis's calibrated center and the endpoint on the side of the deflection. An offset of 1% means one hundredth of that side's travel. The largest absolute roll, pitch or yaw offset determines the suggestion. It rounds up to a 0.5 percentage point step and adds one step of margin. Recommendations range from 0.5% to 5.0%.

| During the check | Reason to retry |
| --- | --- |
| Throttle and arm | Throttle exceeds 5% or the assigned switch leaves OFF, including the middle position. |
| Movement | Any offset exceeds 4.5%, or a stick stays beyond 2% on the same side for at least 250 ms. |
| Drift | The time-weighted mean absolute offset on any axis exceeds 2%. Averaging absolute offsets prevents opposite movements from canceling out. |
| Timing | The window contains fewer than 41 samples, receipt time stops or moves backward, or a gap exceeds 100 ms. |

These thresholds are simulator heuristics. Host receipt times cannot establish USB packet cadence, transmitter latency or the cause of an offset. An unchanged transmitter value can arrive in many successful polls.

## Integration and checks

After a fresh setup poll, `startCenterCheck()` takes the first sample. On subsequent focused setup frames call `advanceCenterCheck()` once after polling while `centerChecking()` is true. Read `centerSeconds()` for elapsed seconds and `centerHint()` for guidance. The peak getters and `centerSuggestion()` use fractions. Offer a value only when `centerComplete()` is true. The check itself never writes the profile. Apply a pilot-approved value through the existing `setDeadband()` and profile save path.

Use `cancelCenterCheck()` to clear the check alone or `cancel()` to cancel setup on focus loss or navigation. Device changes, failed reads, profile loads, calibration and edits to the deadband or arm binding clear the check. Flight polling and stick reads cannot advance it.

Run the [native tests](../tests/radio/RadioChecks.cpp) with an absolute scratch directory outside the checkout. Omit hardware probing.

```powershell
& .\tests\radio\Run.ps1 -WorkDir (Join-Path $work 'radio')
```

On 26 December 2026 UTC the MSVC suite passed 2,164,600 synthetic assertions. Center cases exercised 20, 30, 60, 144 and 240 Hz, all 16 reversal combinations on an asymmetric mapping, all ten suggestion steps, uneven sampling, sustained offsets, interrupted input, explicit apply and reload, disconnect and rearming. No physical transmitter, live profile or game window was used.
