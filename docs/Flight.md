# Kiln FPV flight model and evidence

The 0.5 work includes [aircraft inputs](Aircraft-Match.md), [controlled flight comparisons](Matched-Flights.md) and [pack solver checks](Pack-Solver.md). See the [ledger](../outputs/Build-Status.md) for the installed build.

Checked 26 December 2026 UTC. This is a simulated five-inch airframe. CJ's all-up weight, inertia, battery resistance, propeller curves, rates, radio latency and Blackbox logs are unknown. The results below measure software behavior. No aircraft was connected.

## Flight loop

The [original C++17 model](../src/flight/Flight.hpp) owns position, velocity, body angular velocity, local-to-world quaternion, motors, battery and filter history. One step advances exactly 1 ms. The host owns the frame accumulator, controller selection, relaunch, swept contacts and input interlocks. Contact corrections can be fed back as velocity impulses to the ideal body accelerometer. The host corrects velocity itself. Reset restores a fresh pack at the configured charge, room-temperature motors at rest, zero rates and empty filter history. A separate test-only hover prime removes the spool transient during a comparison.

- Units are metres, seconds, kg and radians. Body axes are right, up and aft. Pilot triples are right roll, nose-down pitch and right yaw. Their relation to body angular velocity is (−ωz, −ωx, −ωy) in radians per second. Bidirectional conversions happen at the controller boundary. Rear right, front right, rear left and front left is the motor order. Both spin conventions are covered by tests.
- With firmware active, each step returns the measured body rates, specific force, attitude, position, velocity, rotor RPM and electrical readings to the virtual controller. Its four normalized commands directly drive the simulated ESCs. The local PID is bypassed. Armed status and the firmware spin setting are honored.
- The independent Acro fallback uses a rate feedback controller, filtered derivative damping, bounded integration, approximate off-centre trim and a differential mixer that shifts collective to retain control at low throttle. The controller has no reference to a level attitude. The motor outputs, available current and thrust determine whether the requested rates can be attained.
- Each drive has a short command filter, back EMF, effective series resistance, current and braking limits, temperature-dependent losses, rotor moment and aerodynamic load. The electrical solver solves one common pack voltage across all four loads, with a slower polarization term and current integration in mAh. Airspeed affects drag and rotor loading. Stored spin, commanded torque and differential thrust affect body rotation. The pack model cuts drive at zero remaining capacity.
- Propeller speed n is in revolutions per second. Static thrust is CT ρ n² D⁴ and load torque is CP ρ n² D⁵ / (2π), using the [UIUC conventions](https://m-selig.ae.illinois.edu/props/propDB.html). The generic three-blade 5.1 × 4.3 estimate uses CT 0.147 and CP 0.082. Pitch, diameter and blade count change the loading. A separate matched test option is described below.
- Force includes body-axis drag, rotor lateral resistance, axial inflow, a bounded lift correction close to a level floor and a deterministic descent disturbance. The latter grows when descending through powered rotor wash and decays in lateral flight. Gusts depend on time and location. Euler's rigid-body equations include rotor momentum, with midpoint rotation integration and a normalized quaternion. Gravity is fixed at 9.80665 m/s².

### Pitch, blade count and lateral motion

For positive axial inflow, the simulator estimates how quickly each propeller unloads in a climb. A lower pitch-to-diameter ratio unloads earlier. The effective length in the advance term is D times `1 + 0.65 × ((P/D)/(4.3/5.1) − 1)`. The stock 5.1 × 4.3 response, static bench runs and the descent model are unchanged. The +1 m/s term in the denominator regularizes low rotor speed.

The factor 0.65 comes from a relative trend in the [UIUC Volume 1](https://m-selig.ae.illinois.edu/props/volume-1/propDB-volume-1.html) wind-tunnel data. [derive_pitch.py](../tests/flight/derive_pitch.py) finds where thrust changes sign by interpolating adjacent points in each run. The [APC Sport 8 × 5 at 6,012 RPM](https://m-selig.ae.illinois.edu/props/volume-1/data/apcsp_8x5_2694rd_6012.txt) and [8 × 7 at 6,011 RPM](https://m-selig.ae.illinois.edu/props/volume-1/data/apcsp_8x7_2709rd_6011.txt) cross at advance ratios 0.76557 and 0.94346. A line through those two points, normalized at the stock pitch ratio, gives a relative slope of 0.65154. For the held-out [8 × 6 at 6,012 RPM](https://m-selig.ae.illinois.edu/props/volume-1/data/apcsp_8x6_2701rd_6012.txt), the line predicts 0.85452 versus 0.89617 observed, an error of −4.65%.

These eight-inch data inform only the direction and relative size of the pitch effect. A smaller multirotor prop operates at different RPM, Reynolds number and blade geometry. The simulator retains a positive lift floor and extrapolates the trend to load torque. It does not reproduce negative thrust, free windmilling or the complete measured curves. The held-out error applies only to the APC comparison.

For transverse motion, a first-order estimate multiplies blade area, tip speed, air density and crossflow speed. The lateral coefficient at fixed RPM therefore scales with `(ρ/1.225) × (D/5.1 inches)³ × solidity`, where the solidity proxy is the same `1 + 0.21 × (blades − 3)` used in the static model. A two-blade 5-inch rotor contributes about 74% of the reference lateral resistance at the same speed and RPM. Blade planform and actual drag coefficients remain estimates.

### Rim strikes and pack cutoff

[Collision.hpp](../src/world/Collision.hpp) sweeps the main body and four conservative spherical propeller envelopes. A contact inside the central 7 mm band of a propeller sphere can slow that rotor. This band uses the thickest catalog propeller envelope. A quadratic weight fades the effect at its edges. A level floor touch on the bottom of a sphere leaves the rotor alone.

The normal impact sets one friction budget. The tangential slip at the blade tip determines how much of that budget the rotor can spend. The impulse is capped by the available friction, the impulse needed to stop slip and the impulse needed to stop spin. The hub transfers force and bending moment to the airframe while the rim torque about the spindle removes rotor momentum. Ordinary sliding friction can use only the remainder. A driven motor spools back up through the same electrical model when contact clears. This approximation omits blade azimuth, bending, breakage, persistent damage and entanglement. Its severity has no measured crash calibration.

The plant marks current saturation on both drive and active braking. The pack model records the exact mAh ceiling at partial starting charge, avoiding a tiny positive charge from floating-point rounding after depletion. Braking dissipates energy without crediting it to the pack. The [envelope tests](Validation.md) exercise contact release, spin recovery and load changes.

### Rate settings

The two supported static curves follow the documented controller behavior in [Betaflight rc.c](https://github.com/betaflight/betaflight/blob/master/src/main/fc/rc.c) and [QUADX mixer conventions](https://github.com/betaflight/betaflight/blob/master/src/main/flight/mixer_init.c). The independent model evaluates the mathematics in double precision. Values refer to stick input after radio normalization. Betaflight can introduce its own deadbands, sampling and filtering.

For signed stick x, u = |x|, expo e = CLI expo / 100. Each axis has its own rate cap, at most 1998°/s.

| Type | Parameters | Requested rate before cap |
|---|---|---|
| Actual | Centre C = 10 × rc_rate, maximum M = 10 × srate in °/s | x [C + max(0, M−C) u (1−e+e u⁴)] |
| Betaflight | R = rc_rate / 100, S = srate / 100, A = R + 14.54 max(0, R−2) | 200 A x (1−e+e u³) / clamp(1−S u, 0.01, 1) |

Default Actual roll and pitch are 140 centre, 700 maximum and 25% expo. Yaw is 120, 560 and 20%. A half roll command yields 177.1875°/s in the independent static curve. These are starting choices for the simulator.

## Evidence from the native model

[flight_tests.cpp](../tests/flight/flight_tests.cpp) passed 2,242 checks with MSVC 19.44.35227 x64, C++17, /O2 and /W4 /WX. This includes a no-drag gravity check, positive pilot axes, full inversion, held bank, external motor order and reversal, actuator delay, saturation, thermal behavior, pack depletion, powered descent, wind, floor effect, contact acceleration, reset and replay after a state snapshot. Rim impulse tests cover all four motors in both spin directions and check angular momentum, energy loss and friction limits. A primed 3 s hover at fixed throttle ended 1.97 cm low, with battery and thermal drift enabled.

The following controlled fixture uses the C++ defaults directly. Catalog-derived geometry has slightly different inertias. All comparisons use level starts with the same 18 m/s forward speed and the appropriate pre-spun hover RPM. The throttle goes to zero for 800 ms and then to 70% until vertical velocity changes sign. The climb test independently applies 82% for 250 ms, recording sag at that point. Reversal switches roll stick from +85% to −85% at 35% throttle and reports time to the first rate zero crossing.

| Fixture | Hover | Coast | Fall | Catch | Sag | Climb at 250 ms | Roll reversal |
|---|---:|---:|---:|---:|---:|---:|---:|
| 670 g, 6S 1300 mAh | 21.431% | 13.530 m | 2.405 m | 170 ms | 1.943 V | 10.752 m/s | 30 ms |
| Same pack, +50 g point ballast | 22.537% | 13.585 m | 2.440 m | 184 ms | 1.948 V | 9.993 m/s | 29 ms |
| 710 g, 6S 1550 mAh, 19.5 mΩ | 22.293% | 13.575 m | 2.434 m | 178 ms | 1.617 V | 10.414 m/s | 30 ms |
| 670 g, pitch reduced to 3.5 in | 22.554% | 13.529 m | 2.421 m | 179 ms | 1.761 V | 10.235 m/s | 31 ms |
| 670 g, diagnostic 18 A current cap | 21.431% | 13.525 m | 2.344 m | 289 ms | 1.093 V | 5.319 m/s | 43 ms |

The point mass mostly changed the catch and climb. Roll reversal stayed within one tick. The larger pack sagged less, while its additional mass still cost vertical speed. Lower current limiting affected braking during the chop as well as acceleration. Per-tick input replay grouped into nominal 30, 60, 120 and 144 Hz schedules produced identical final positions, attitudes, rates and electrical state over 10,000 ticks with no dropped ticks. These schedules measure numerical consistency. Actual GPU frame times and radio latency require separate tests.

### Closed-loop firmware test

[bf_loop.cpp](../tests/flight/bf_loop.cpp) links the separate Win64 bridge. It exercises fresh isolated virtual profiles with the network listener closed. The tested DLL identified itself as Betaflight 2025.12.0 beta / SimITL / libfpv 1.13.3, SHA-256 prefix 3D5DDD4F61765777. The [host replay tests](Validation.md) also cover warm controller resets and the effect of sampling sticks once per frame. No controller, display or editor was required.

| Axis | Full demand | Time to 50% | Peak | Tracking RMS | Peak 400–650 ms after release |
|---|---:|---:|---:|---:|---:|
| Roll | 700°/s | 24 ms | 716.0°/s | 1.36°/s | 0.61°/s |
| Pitch | 700°/s | 26 ms | 731.2°/s | 2.96°/s | 0.30°/s |
| Yaw | 560°/s | 21 ms | 636.1°/s | 11.68°/s | 1.62°/s |

Each axis held full positive and negative input for 350 ms each. RMS uses the last 160 ms on both sides. Yaw showed the largest overshoot. A separate 30 s combination of sinusoidal sticks, throttle cuts and 94% punches stayed armed. The peak measured rate was 546.9°/s and dynamic tracking RMS 10.81°/s. This includes command transitions. There were no real radio samples in these tests.

## Optional matched static bench fit

Only XING2 1855 KV plus the 5140 test prop activates this fit. [iFlight Europe](https://iflight-rc.eu/en-gb/products/xing2-2207-1855kv-fpv-motor) specifies the motor's KV, mass and 50 mΩ interphase resistance. The [Rotorama manual, section 3.1](https://www.rotorama.com/assets/docs/a7096414bfd47dcb0cecd5ae9a9d2967/46280-1/iflight-xing2-2207-1855kv-manual-en.pdf#page=8) reports manufacturer static test data. [Another published test table](https://www.thingbits.in/products/iflight-xing2-2207-unibell-fpv-brushless-motor?taxon_id=258) identifies 5140 as 5.1 × 4.0. The manual does not resolve the exact prop SKU, blade count, RPM, ESC mapping or dynamic response. The model assumes three blades. This is a pairing-specific surrogate.

At 24.0 V, 56 °C and no inflow, the generic model configured for that KV and prop pitch produced 483 gf at a 50% motor command, about 32% below the published 713 gf. At 100% it produced 1538 gf, about 7% above 1436 gf. The discrepancy justifies testing a separate fit. The default aircraft stays generic.

[derive_fit.py](../tests/flight/derive_fit.py) uses only 50%, 60%, 80% and 100% command points. The full command establishes a static CT by assuming the effective drive reaches bus voltage. The calculation infers RPM from thrust, then solves motor voltage from back EMF and input power. Phase torque minus estimated friction yields CP. The model interpolates effective drive against command and CP against RPM. It extrapolates an approximate quadratic duty offset towards idle, holding the low-speed CP constant. The assumed effective electrical loss of 0.16 Ω at 25 °C lumps motor and drive losses together. It has a different meaning from the manufacturer's interphase measurement.

| Held out | Simulated thrust | Error | Simulated current | Error |
|---|---:|---:|---:|---:|
| 70% | 1068.57 gf | −1.15% | 14.935 A | −2.76% |
| 90% | 1334.58 gf | +0.04% | 26.475 A | +1.32% |

These are interpolation checks within one published static sweep. Low throttle, different temperatures, in-flight response and other hardware remain unvalidated. Use a separate maneuver and previously unseen logs for real validation. Align gyro and setpoint timebases first, check rate overshoot and recovery, then compare RPM, loaded voltage and current. Use DVR with known scene dimensions for trajectory. A gyro trace alone cannot determine translation.

## Source survey

All reviewed trees were held in local research scratch. The independent plant and controller contain original code, with no copied third-party simulator source, assets or presets. The firmware bridge and any linked firmware have their own licensing record.

| Reviewed source | Findings and decision |
|---|---|
| [DroneSim ccf54ef](https://github.com/nefariousjosiah/drone-sim/tree/ccf54ef75fea9d7b3e44aaa340f2568beec6631f/src/core) · MIT | C++20, independent RK4 core, first-order thrust, stabilized outer loop, different motor order. The optional renderer uses raylib 5.5 and the tests use Catch2 3.7.1. Compiled its unmodified core in scratch. A primed 1 kg fixture held 20 m and 0 m/s for two seconds at collective 0.40875. Useful integration benchmark, different actuator and control assumptions. |
| [Air65 c039dc9](https://github.com/tpcameron-cc/air65-fpv-sim/blob/c039dc9c90c488f4fc33752a70bc6cde553f6898/sim.js) · MIT | Three.js, Actual curves, directional drag, combined thrust and filtered angular acceleration. The isolated JavaScript rate function evaluated to 177.1875°/s for our half-stick roll example. The whoop's dynamics are inappropriate for a five-inch build. |
| [GodotDrone 8aef427](https://github.com/Cykyrios/GodotDrone/tree/8aef42763137d61711b5b90a031fc145f533c4b6/drone) · GPLv3 | Inspected the Godot 3 master scripts for constrained RPM changes, prop forces, ground effect, calibration and configuration. The battery script is incomplete and the master's engine-specific APIs predate Godot 4.8. Source review only. |
| [SimITL 59ad41f](https://github.com/AJ92/SimITL/tree/59ad41fc0ed8eb94140209f43c01d09c26806213/src/sim) · GPLv3 | Inspected motor/thermal, inflow, contact impulse, sensor and simulation scheduling code. Current upstream uses a Betaflight bridge with both direct PWM and firmware paths. The reviewed master uses an 8 kHz scheduler, CMake and a Linux-hosted cross build. Its full physics loop would duplicate host motion. The separately pinned libfpv revision behind the tested controller can differ from this reference. |

## Reproduce

From an x64 Visual Studio developer prompt, set FPV to the absolute project path and change the working directory to a new folder below the session's local work directory. Set TEMP and TMP there. Copy the current matching bf_flight.lib and bf_flight.dll to that scratch folder before the firmware test. The loop refuses an existing profile path.

```bat
cl /std:c++17 /O2 /MT /W4 /WX /EHsc /utf-8 /permissive- "%FPV%\tests\flight\flight_tests.cpp"
flight_tests.exe
python -B "%FPV%\tests\flight\derive_fit.py"
python -B "%FPV%\tests\flight\derive_pitch.py"
cl /std:c++17 /O2 /MT /W4 /WX /EHsc /utf-8 /permissive- "%FPV%\tests\flight\bf_loop.cpp" bf_flight.lib
bf_loop.exe "%CD%\fresh-profile"
```
