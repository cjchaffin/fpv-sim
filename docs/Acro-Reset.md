# Stock Acro restart

The 0.8.1 virtual controller change addresses motion after restarting an Acro flight. It retains the 16 exports of ABI 1, the existing virtual boot time and the normal controller cadence. It adds no module reload, extra reset, flight-time change or tuning adjustment.

## Reproduce on the virtual controller

From the checkout root, use the absolute path of a trusted Win64 controller built in a private work directory. The test uses the in-memory `:demo:` stock aircraft controller and checks that its port stays zero. It opens no pilot profile, device or Configurator session. Run each DLL in its own process.

```powershell
python -B firmware/tests/acro_reset.py --dll "$work\b\bf_flight.dll"
```

[The regression](../firmware/tests/acro_reset.py) holds the virtual sensors at rest for startup, arms, raises throttle and runs three independent synthetic gyro ramps. It pins the SHA-256 of all 2,500 cold output records from the 0.8 controller. After each stick pulse it calls `bf_reset` once and repeats exactly the same inputs. Every byte of the 68-byte output must match, including the three targets.

On the original controller (`6d6a2959312e55c3`), a 200 ms yaw input of −0.75 alone made the first target differ at tick 1 and a motor differ at 2,341. The isolated candidate (`98c848f66e927094`) passed all four pulse histories with durations 200 through 203 ms. The stand uses imposed sensor readings. The separate route checks below feed the motor commands back into the aircraft model.

## Why the route drifted

With the stock K5 and a full pack in still air, interrupt [Harbour run](../game/lines/HarbourRun.gd) after 76,500 one-millisecond steps, reset once and fly from the start. At tick 1,888 all 120 input bytes still matched the cold run, yet rear-right duty fell from 0.288 to 0.287. The next step received different aircraft data. At 171,500 ms the endpoint was 14.26 m from the cold endpoint.

Two effects survived an in-process reboot.

* The two-sample yaw feedforward average had two signed zero samples but a running sum of −0.0002171185 after 4,000 ms at rest. Floating-point additions and subtractions had left a residual. More zero samples could not remove it. In a diagnostic build, clearing that sum alone restored the motor at tick 1,888. Clearing just the roll and pitch sums left the motor error in place.
* The stick setpoint PT3 filters retained values near 1.26 × 10⁻⁴⁴ degrees per second at tick 1. Clearing those histories alone restored the targets and left the motor error in place.

[The virtual bridge](../firmware/bf_flight.cpp) now calls [the simulator-only helper](../firmware/bf_access.c) 4,000 ms into the existing minimum 4,400 ms boot interval. Betaflight's own `initRcProcessing()` resets the feedforward averages for the active profile. The helper also initializes the roll, pitch and yaw setpoint and feedforward PT3 filters with their existing coefficients. At least 400 ms of ordinary neutral processing remains to prime them. Throttle retains its previous reset at 64 ms. The intervention runs on virtual boot, never on an ordinary arm switch.

## Scope of verification

An isolated MSVC harness used the K5 fixture and sensor boundary from [the route checks](../tests/flight/contacts.cpp), a level synthetic launch surface at each pad, and the original stick events. Each route's reference came from a fresh process using the 0.8 DLL. This was a controller and flight comparison, independent of rendered maps and exported collisions.

* All 14 previous lines and Harbour run matched the fresh references on first flight, covering 602,750 ticks. Across 154 runs including interrupted prefixes, all 2,935,947 candidate ticks matched their reference inputs, motors, targets and gyros. The single warning difference is described below.
* After the 76,500 ms interruption, all 32,242,000 bytes of the complete Harbour input and output trace matched the cold reference. The endpoint in metres was (199.999973, 6.500175, 900.000257).
* Separate synthetic profile checks covered arm interlocks, 24 armed mode changes in 1–4 ms, both OSD layouts, and retention of an 860 degrees per second roll setting. Four 1,400-tick trials covered Acro, Angle, Horizon and a switch from Acro to Angle at 547 ms and Horizon at 933 ms. Every cold record matched the old build. On repeat runs the two builds also gave identical motor bytes to each other.

## Remaining differences

**Battery warning timing.** On Mesa chimney, restart after 10,550 ms. Both old and new controllers sampled 20.87 V at tick 14,879 and 21.74 V at 15,079. A low warning was active for 200 ms. The cold controller sampled 22.30 V at 14,828 and 21.66 V at 15,028 and stayed clear. The 5 Hz alert task retains its phase against the continuing virtual clock. Aircraft inputs and motion were identical. The RC change preserves scheduling and warning thresholds.

**Assisted retries.** The separate Horizon and mixed-mode tests still differed from their own cold motor traces on a warm repeat, first at ticks 478 and 550 respectively. Both builds showed the same differences. Exact pilot Retry in 0.9 needs a separately verified controller lifetime. In an independent experiment a reload-capable prototype (`d9e6034b3df2c591`) matched all cold bytes on the Harbour and Mesa cases after checked shutdown and fresh load. The 0.8 and 0.8.1 controller DLLs do not support repeated unloads.
