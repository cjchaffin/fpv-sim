# Compare a descent catch or rate reversal

Run the [matched condition check](Match-Conditions.md) first to compare declared build, controls and timing. A match makes the traces candidates for comparison. It does not prove either recording came from a real aircraft.

[compare_trace.py](../tests/flight/compare_trace.py) reads two local CSV files and prints a JSON report. It uses Python 3.10+ and the standard library. The comparison works offline and leaves both files untouched. It handles only exported numeric channels. Keep raw Blackbox files, aircraft identifiers, profile settings, coordinates and other private metadata out of these inputs.

## Choose the maneuver before scoring

1. Reserve one maneuver for evaluation. Use separate data to choose the model, rates, axes, sensor filtering, clock offset and timing tolerances. Hold those choices fixed across the evaluation window.
2. Check the initial conditions and commands. A descent catch depends on entry velocity, attitude, mass, throttle and battery state. For a reversal, compare the actual setpoint traces first. A different requested turn can explain a different body response.
3. Align clocks with a known marker outside the maneuver. `--offset-ms` **adds to the measured timestamps**. A marker 18.375 ms later on the measured clock needs `-18.375`. Use zero for already aligned data. The tool never searches for a better offset or rescales the clock.
4. Set `--holdout-ms START END` on the simulation clock. Both endpoints count. Start with the last sample just before the step, while the craft is descending or still turning in the previous direction. Choose `--max-gap-ms` from the expected cadence of the slower stream, allowing for known timestamp jitter. A gap larger than this threshold is flagged.

For the [stock replay](Validation.md#reproduction), use the 1 kHz `stock-1000-exact/APPDATA/Replay/samples.csv` as `SIM_CSV`. Set `CATCH_CSV` and `REVERSAL_CSV` to the corresponding normalized local CSV paths. These PowerShell examples assume the illustrative offset above and two 1 kHz streams.

```powershell
python -B tests/flight/compare_trace.py "$env:SIM_CSV" "$env:CATCH_CSV" --sim-trace coast --holdout-ms 4750 5500 --offset-ms -18.375 --max-gap-ms 1 --event catch
python -B tests/flight/compare_trace.py "$env:SIM_CSV" "$env:REVERSAL_CSV" --sim-trace power --holdout-ms 2200 2500 --offset-ms -18.375 --max-gap-ms 1 --event roll
```

The [stick script](../tests/flight/sticks.csv) restores throttle after tick 4750 of `coast` and switches right roll to left after tick 2200 of `power`. Each flight has its own clock. The [replay exporter](../tests/flight/replay.gd) records one tick per millisecond. The tool accepts both the original and extended headers. It reads body rates, `V`, `A`, `vy` and `y_m`, plus setpoints and motor RPM when present. Earlier files leave the latter channels unavailable. Stick positions never substitute for setpoints. A nonzero dropped-tick counter in the window stops the comparison.

## Normalized CSV

Use this schema for the second file, and for the first file when omitting `--sim-trace`. Use UTF-8 CSV, one header and one row per sample, with decimal points. Column order is free. Each timestamp must resolve to a whole microsecond and strictly increase. Leave unobserved cells empty. Duplicate channels, unknown headers, invalid numbers and negative RPM are rejected.

| Channel | Accepted headers | Meaning |
|---|---|---|
| Required clock | `time_ms`, `time_us` or `time_s` | One elapsed clock, using the stated unit |
| Required body rates | `roll_dps`, `pitch_dps`, `yaw_dps` | Degrees per second. The suffix `_rad_s` selects radians per second |
| Required pack voltage | `pack_v` or `pack_mv` | Whole pack, volts or millivolts |
| Command | `setpoint_roll_dps`, `setpoint_pitch_dps`, `setpoint_yaw_dps` | Supply all three or omit all three. Also accepts `_rad_s` |
| Current | `current_a` or `current_ma` | Pack discharge positive, amperes or milliamperes |
| Rotor speeds | `rpm_rr`, `rpm_fr`, `rpm_rl`, `rpm_fl` | Mechanical revolutions per minute, any available motors |
| Catch | `up_mps`, `height_m` | Positive up in m/s and metres. Catch timing requires vertical speed. Height enables drop measurement |

**Coordinate conventions.** Positive roll banks right, positive pitch tips the nose down and positive yaw turns right. [Flight.hpp](../src/flight/Flight.hpp) maps body angular velocity to these rates as `(-ωz, -ωx, -ωy)`. [Firmware.inc](../src/Firmware.inc) sends the pre-step rates to the virtual controller and exposes its requested rates. [bf_access.c](../firmware/bf_access.c) reverses the native Betaflight yaw sign on output. Check the converted export's signs and negate both yaw fields only if they are left-positive. Simulator body rates are post-step physical rates. Record the measurement's gyro filter and sample phase when interpreting a delay.

Map motors by physical position, looking forward from the pilot seat. The order from `motorLocation` is rear right, front right, rear left, front left. Convert electrical RPM to mechanical RPM using the correct pole-pair count before export. Motor commands cannot establish actual RPM. For catch timing use a reliable vertical-speed estimate. Throttle and raw accelerometer samples alone do not supply this channel. Use a shared vertical datum for absolute height errors.

## Read the report

- **Coverage first.** Default matching requires identical adjusted timestamps. For known jitter, `--max-skew-ms` allows a tolerance up to the gap threshold. Both observations must be each other's unique nearest timestamp within their common support. Ties and unmatched rows remain unused. No interpolation, extrapolation or sample reuse occurs. The run requires at least two time pairs.
- **Check blanks and gaps.** Compare each stream's `samples`, `paired_fraction`, `unavailable` and `max_gap_ms` with the channel's pair count, `blank_samples` and `missing_in_pairs`. Gap counts include uncovered time at either end. Even two streams missing the same interval can report a paired fraction of one.
- **Errors use simulation minus measurement** on pairs with both values present. Each pair has equal weight. `bias`, `mae`, `rmse` and `max_abs` use degrees/s, V, A, mechanical RPM, m/s or metres. Fewer than two usable pairs marks a channel `insufficient`. A `gapped` score describes observed pairs only. `tracking_rmse_dps` compares each stream's own body rate to its own command over the same valid pairs.
- **Peaks use paired observations.** `peak` preserves the sign of the first largest absolute excursion. Pack voltage uses the minimum, with `drop_from_first_v` measured from the first valid pair. `peak_delta_ms` is positive when the simulated peak comes later. A gap over the limit suppresses this delta. Sampling can miss the true extremum.
- **Events use each stream's original observations.** `--event roll`, `pitch` or `yaw` finds the first zero or opposite sign for body rate and setpoint independently. `command_to_rate_ms` measures the time between those observations. `--event catch` finds the first nonnegative vertical speed after an initial descent. `drop_m` measures height loss from the first sample to that observation, excluding the earlier throttle cut.
- **Check the bracket.** `bracket_ms` gives the adjacent observations around each crossing. `from_start_ms` uses the later observation, and `delta_ms` subtracts the measured event time from the simulated one. Incompatible starting signs, missing events or missing data before a crossing suppress the delta. A noisy zero can trigger a crossing. Inspect both brackets before interpreting a difference near one sample interval.

## Verification

Run `python -B tests/flight/test_compare_trace.py -v` for the [in-memory tests](../tests/flight/test_compare_trace.py). They exercise known errors, missing data, cadence changes, units, signs, both replay headers and privacy of diagnostics.

On 26 December 2026 UTC the extended stock simulator trace was compared with a normalized copy of itself shifted forward 18.375 ms. Applying the inverse offset recovered all 14 channels with zero residuals and zero peak-time differences. The catch had 751 matched rows, a 4962–4963 ms bracket and 0.927 m of additional drop over 213 ms. The reversal had 301 matched rows. Its roll setpoint crossed at 2203–2204 ms and body rate at 2226–2227 ms, 23 ms later.

Delaying the copy's roll samples by 5 ms and adding 0.25 V produced a −5 ms event difference and −0.25 V bias. Removing rows 2227–2232 ms left 295 pairs and suppressed the event difference. These checks verify file conversion, timing and gap detection. **Physical handling remains unverified.** No aircraft log was used.
