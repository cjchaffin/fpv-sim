# Match two flights before comparing traces

Use [match_conditions.py](../tests/flight/match_conditions.py) to check a planned pairing before running the [trace comparison](Trace-Comparison.md). It reads one local JSON file, prints a summary and leaves the file untouched. Python 3.10 or later is sufficient. Keep the file and any recordings in private scratch space outside the checkout.

A match means the **declared** setup, stick changes and time window agree under the supplied tolerances. The tool cannot authenticate a recording, verify the entries against CSV data, detect a renamed calibration run or establish real-world accuracy. It never fits a model or searches for a clock offset.

## Try a synthetic pair

This example uses fictional setup labels, a mock descent catch and an illustrative 18.375 ms clock difference. Save it as `pair.json` under your local work folder. The commands follow the stock [coast sequence](../tests/flight/sticks.csv). Tick 4750 still shows the cut. The first sample after throttle returns is tick 4751.

```json
{
  "reference_kind": "synthetic",
  "reference_capture": "holdout-b",
  "calibration": [{"capture": "fit-a", "maneuver": "roll-reversal"}],
  "offset_ms": -18.375,
  "max_gap_ms": 1,
  "max_skew_ms": 0,
  "tolerance": {"mass_g": 0.5, "entry_up_mps": 0.1},
  "sim": {
    "airframe": "x225", "motor": "2207-1850kv", "prop": "5.1x4.3x3",
    "pack": "6s-1300mah", "mass_g": 670, "pack_resistance_mohm": 24,
    "initial_charge_pct": 100, "controller": "bf-2025.12-tune-a",
    "rate_type": "actual", "rc_rate": [14,14,12], "srate": [70,70,56],
    "expo_pct": [25,25,20], "camera": "hd-a", "tilt_deg": 25, "hfov_deg": 118,
    "maneuver": "descent-catch", "entry_forward_mps": 9, "entry_up_mps": -8,
    "entry_roll_deg": 0, "entry_pitch_deg": 0,
    "window_ms": [4750,5500],
    "commands": [[4750,0,0,0,0], [4751,0,0,0,0.7]]
  },
  "reference": {
    "airframe": "x225", "motor": "2207-1850kv", "prop": "5.1x4.3x3",
    "pack": "6s-1300mah", "mass_g": 670.3, "pack_resistance_mohm": 24,
    "initial_charge_pct": 100, "controller": "bf-2025.12-tune-a",
    "rate_type": "actual", "rc_rate": [14,14,12], "srate": [70,70,56],
    "expo_pct": [25,25,20], "camera": "hd-a", "tilt_deg": 25, "hfov_deg": 118,
    "maneuver": "descent-catch", "entry_forward_mps": 9, "entry_up_mps": -8.05,
    "entry_roll_deg": 0, "entry_pitch_deg": 0,
    "window_ms": [4768.375,5518.375],
    "commands": [[4768.375,0,0,0,0], [4769.375,0,0,0,0.7]]
  }
}
```

From the checkout root, with `$work` set to the absolute local work folder, run the gate in PowerShell.

```powershell
$report = python -B tests/flight/match_conditions.py "$work\pair.json"
$result = $LASTEXITCODE
$pair = $report | ConvertFrom-Json
$pair | ConvertTo-Json -Depth 5
if ($result -ne 0) { throw 'Resolve the conditions before scoring.' }
```

The example should return `match` with a mass difference of −0.3 g and a vertical speed difference of +0.05 m/s. Both fall within the example tolerances. Changing the reference prop alone should return `mismatch` and list `prop` without exposing its label.

## What to record

- Choose `synthetic` or `recorded` for the reference. Enter every capture and maneuver used to select parameters or timing in `calibration`. Reserve a different maneuver on a separate recording. The gate checks for reuse of either label ignoring case. Use an empty list only if there was no calibration. The report then says `none_declared`.
- Use consistent short aliases for the frame and installed equipment, motor, exact prop, pack, camera, controller firmware and tune. Record labels with 1–80 ASCII letters, digits, dots, underscores or hyphens, starting with a letter or digit. Use the same spelling and case on both sides. Leave unknown values null. All-up `mass_g` includes the battery. Resistance is for the **whole pack** in milliohms. Charge is a percentage at the start of the run. Camera tilt is positive upward and FOV is horizontal.
- Record roll, pitch and yaw in that order. Use the raw Betaflight `rc_rate`, `srate` and expo values for the named rate type. For example, Actual `srate` 70 corresponds to 700°/s. Use the matching scale on both sides.
- Each `commands` row contains the timestamp in milliseconds, normalized roll, pitch, yaw (−1 to 1) and throttle (0 to 1). Supply the command at the first sample and every subsequent change, in order. This format assumes continuous armed flight. Require the same input sampling convention, with right roll, nose-down pitch and right yaw positive. Compare actual setpoints separately when available.
- Specify each inclusive window and its commands on that stream’s own clock. Add `offset_ms` to **reference** timestamps to align with the simulator. Use an independent sync marker. Times must resolve to whole microseconds. Window endpoints and command times must agree exactly after alignment. The gap and skew settings apply only to later CSV sampling.
- Entry speed and attitude are optional. Measure forward and upward speeds in m/s, roll and pitch in degrees, at the start of the window. The gate names omitted fields in `unreported_entry`. A value supplied on one side requires its counterpart. A catch with unknown entry speed still needs review.
- All quantities default to exact agreement. Set absolute tolerances before scoring, based on measurement uncertainty. Only mass, pack resistance, charge, tilt, FOV and the four entry fields accept tolerances, each in its field’s own units. A tolerance requires both values. The report includes all nonzero scalar deltas as simulator minus reference, even within tolerance.

## Continue to scoring

Exit 0 supplies `comparison_args` for the [existing scorer](../tests/flight/compare_trace.py). Exit 1 reports missing fields or differences. Exit 2 indicates malformed input, unknown fields, duplicate keys, an unreadable file or a file larger than 2 MiB. Only field names, fixed categories and numeric summaries appear. An invalid or unmatched pair supplies no scoring arguments.

After a match, select the corresponding local files as described in [Trace comparison](Trace-Comparison.md). For the stock catch example, use the coast replay and the matching normalized reference CSV. Check the trace coverage, actual requested rates and event brackets before attributing any error to the flight model.

```powershell
if ($result -ne 0 -or $pair.status -ne 'match') { throw 'A matched pair is required.' }
$timing = $pair.comparison_args
python -B tests/flight/compare_trace.py "$env:SIM_CSV" "$env:CATCH_CSV" --sim-trace coast --event catch @timing
if ($LASTEXITCODE) { throw 'Trace comparison failed.' }
```

Run `python -B tests/flight/test_match_conditions.py -v` for synthetic checks, including the JSON example and the handoff to the scorer.
