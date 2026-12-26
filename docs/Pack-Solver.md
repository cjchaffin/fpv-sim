# Battery voltage during a throttle step

Changing the pack resistance or starting charge can put an ESC on its current limit during a punch. In the 0.4.3 [flight model](Flight.md), the solver sometimes stopped while the reported voltage and current still disagreed by several volts. The 0.5 correction keeps the existing motor, battery, load and controller parameters.

## What the test measures

Every millisecond, [the solver](../src/flight/Flight.hpp) finds one voltage for all four drives. The test reads the charge fraction and polarization **before** the step. It checks the terminal voltage and current **after** the step against that same supply.

```text
source V   = open circuit V − polarization V
R in ohms  = pack resistance × (0.82 + 0.30 × (1 − charge fraction)²)
error in V = |terminal V + R × pack A − source V|
```

The tolerance is 0.0000001 V. This is a numerical consistency check. It says nothing about the precision of a real battery estimate. Pack resistance covers the whole pack and leads. The UI accepts milliohms, which the model divides by 1,000 to get ohms.

On an ordinary step Newton iteration converges within eight voltage trials. Once an ESC limits phase current, its delivered power at a given rotor speed is constant. Its pack current then falls as voltage rises. This can reverse the slope used for the next trial. In the 40% case below the seventh trial hit that reversal. The eighth trial used the midpoint of a wide interval and the old solver accepted it with 10.44 V of error.

When the first eight trials miss tolerance, the solver now halves the remaining interval up to 32 times. Each midpoint gets a fresh evaluation of the four drives. The low and high ends initially span zero to the effective source voltage. The residual has opposite signs at those ends under the host limits, or an end is already a solution. No arbitrary minimum voltage is imposed. When charge is exhausted, both the motors and the accessory current switch off for the next step.

For the supported host settings, the initial span is at most 25.2 V. The magnitude of the slope of each drive's pack current is at most `1 / (0.04 Ω × 0.965)` A/V for a winding starting at 25 °C or warmer. The same bound holds during current limiting because the delivered voltage cannot exceed the bus voltage. With four drives and at most 0.112 Ω effective pack resistance, the voltage residual changes by less than 13 V per volt. After 32 halvings the bound is `13 × 25.2 / 2³²` V, below tolerance. This bounds the residual at a root in the bracket. It does not assert that every operating point has a unique root.

## Native regression, 26 December 2026

These are synthetic MSVC results without firmware, collisions, live radio input or hardware measurements. The two Acro rows use the simulator's independent controller. The first starts with 180 ms armed at zero throttle. The second starts at hover RPM and duty with an 800 ms cut. Both then command full throttle.

| K5 command | Initial charge | Pack | Tick | Old error | Corrected error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Four full motor commands from rest | 40% | 79 mΩ | 2 | 10.43657 V | 4.38 × 10⁻⁸ V |
| Four full motor commands from rest | 18% | 66 mΩ | 3 | 9.24054 V | 2.46 × 10⁻⁸ V |
| Acro after idle | 95% | 85 mΩ | 186 | 12.35288 V | 3.34 × 10⁻⁸ V |
| Acro after cut | 43% | 62 mΩ | 807 | 12.67636 V | 4.00 × 10⁻⁹ V |

The [standalone test](../tests/flight/bus_tests.cpp) exercises every integer starting charge from 10 through 100% and every whole pack resistance from 3 through 100 mΩ. It runs 50 cold ticks for each of 8,918 combinations. Twelve combinations exceeded 1 µV before the correction. All 445,900 ticks now satisfy the tighter 0.1 µV tolerance. The Acro runs and additional 4S and 6S limits, motor temperature, mixed braking, disarm and empty pack checks bring the total to 447,472 ticks. The test also reconstructs phase and pack currents independently from the delivered motor power.

The existing flight suite passed 2,242 checks. A separate comparison against the pre-change header ran one million non-depleted ticks in four configurations with direct motor commands and independent Acro. The recorded pose, motion, motor and electrical values matched exactly at every tick.

## Reproduce

Open an x64 Visual Studio developer prompt. Set `FPV` to the repository root and `POWER` to a new directory under the absolute local work folder. Run from that directory so the compiler leaves the checkout clean.

```bat
cd /d "%POWER%"
set "TEMP=%POWER%"
set "TMP=%POWER%"
cl /std:c++17 /O2 /MT /W4 /WX /EHsc /utf-8 /permissive- "%FPV%\tests\flight\bus_tests.cpp" && bus_tests.exe
cl /std:c++17 /O2 /MT /W4 /WX /EHsc /utf-8 /permissive- "%FPV%\tests\flight\flight_tests.cpp" && flight_tests.exe
```
