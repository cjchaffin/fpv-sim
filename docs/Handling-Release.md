# Handling checks for 1.0

**Native simulation, 26 December 2026 UTC.** The stock K5 arrested a descent in **179 ms** after throttle returned. Increasing flying mass by 80 g added 24 ms. Starting at half charge added 31 ms. Increasing whole-pack resistance from 24 to 50 mΩ added 17 ms and more than doubled the voltage drop under full throttle.

These synthetic tests use the [flight model](../src/flight/Flight.hpp) and the virtual controller from 0.9.0 A selected for 1.0. They cover the controller and solver directly. Final package, radio, rendering and physical aircraft validation are separate.

## What changed in flight

The [0.5 fixture and stick sequences](Matched-Flights.md) hold starting attitude, body rates and rotor speed fixed. Each trial starts level at 20 m in still air. The stock K5 weighs 670 g and starts with a full 6S 1300 mAh pack at 24 mΩ. At 750 g, the body moments of inertia scale with mass. Geometry stays fixed. Each table row lists changes from stock.

| Virtual Betaflight | Acceleration m/s² | Sag V | Minimum V | Coast m | Catch ms | Loss m | Roll ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock | 50.93 | 3.796 | 21.404 | 13.288 | 179 | 3.010 | 21 |
| 750 g | 45.10 | 3.813 | 21.387 | 13.396 | 203 | 3.172 | 22 |
| 50% charge | 42.90 | 4.309 | 18.371 | 13.293 | 210 | 3.147 | 22 |
| 50 mΩ | 42.44 | 8.341 | 16.859 | 13.288 | 196 | 3.060 | 21 |
| 750 g, 50% | 37.77 | 4.318 | 18.362 | 13.401 | 241 | 3.327 | 23 |
| 750 g, 50 mΩ | 37.34 | 8.357 | 16.843 | 13.396 | 223 | 3.234 | 22 |
| 50%, 50 mΩ | 34.31 | 8.412 | 14.268 | 13.293 | 234 | 3.223 | 22 |
| 750 g, 50%, 50 mΩ | 29.96 | 8.418 | 14.262 | 13.401 | 269 | 3.419 | 23 |

- **Punch.** The [driver](../tests/flight/match.cpp) checks zero vertical speed at tick zero. Mean net vertical acceleration is the change in upward speed over 200 ms of full throttle. Stock reached 10.185 m/s. Sag is initial open-circuit voltage minus the lowest loaded voltage over those 200 ms. The lowest voltages are simulated stress cases.
- **Coast and catch.** Start at 18 m/s sideways. Measure lateral travel during 800 ms at minimum armed throttle. Catch runs from the 70% throttle command to the first nonnegative vertical speed. Loss includes the cut and recovery. Changing sideways drag area alone by −25% or +25% gave 13.527 or 13.060 m of coast.
- **Reversal.** At 33% throttle change roll from +60% to −60%. The stock target crossed zero in 4 ms and the body rate in 21 ms. Timing resolves whole milliseconds.

The [earlier launch test](Validation.md) used forward flight, different entry speeds and a different throttle sequence. Its 213 ms catch measures a different maneuver.

## Regression evidence

The [runner](../tests/flight/match.py) passed 89 trials in each order, covering 61,080 paired ticks. Independent Acro took 170 ms to arrest stock and 258 ms with all three changes. A separate firmware-free run reproduced all 59 shared trials in both orders. The largest [voltage balance](Pack-Solver.md) error was 9.93 × 10⁻⁸ V against a 10⁻⁶ V limit.

All 60 published virtual flight values and 20 static stand values matched 0.5 at the printed precision. The 0.5 report recorded 2,053 tiny setpoint differences after reset. This run had zero. All 89 raw CSV pairs matched byte for byte, including setpoints. The release check requires this exact match. The two older controllers retain their original subnormal allowance. These CSVs omit warning flags and [OSD timing](Battery-Replay.md).

## Repeat

Use Python 3.10+ in an x64 MSVC developer prompt. Set `FPV` to the checkout, `WORK` to an external local scratch directory and `BF_DLL` to the verified virtual controller. Choose fresh directories for both runs.

```bat
python -B "%FPV%\tests\flight\match.py" --scratch "%WORK%\handling-native"
python -B "%FPV%\tests\flight\match.py" --scratch "%WORK%\handling-bf" --firmware "%BF_DLL%"
```

Verify `bf_flight.dll` SHA-256 `852049740fafd835b13843c73c119a1d51efedcb4f6fec20991b6573393199cf`. This run used `Flight.hpp` prefix `5bbc1c7ba7984996` and stock fixture `e50075127f97193c`. Check `results.json` for measured values and hashes. Compare `first` and `repeat` for raw samples. The [trace reader](Trace-Comparison.md) confirmed 60 normalized exports and all 40 catch and reversal crossings.
