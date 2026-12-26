# Dispatch roll

The 23.20-second [stick recording](../game/lines/DispatchRun.gd) starts at the [Dispatch hall](Dispatch.md) pad, facing north. Fly low through D02, turn right under the sorting bridge and follow the cross aisle east. Climb while turning right again. The broken upper window above D05 leads back outside. Clear the awning, roll right and sweep west across the court. Turn north to thread the open trailer into D03. Brake beyond the sorter by the spiral chute at the base of tower 12.

## Measured line

The gate times below come from a 1 kHz run on 26 December 2026 UTC. Heights are centre-of-mass positions above the yard. The warehouse slab is 0.10 m higher than the yard. Speed is the magnitude of the world velocity.

| Landmark | Time | Height | Speed |
| --- | ---: | ---: | ---: |
| D02 threshold | 3.329 s | 2.43 m | 10.36 m/s |
| Beneath the sorter | 4.005 s | 2.41 m | 10.35 m/s |
| Eastbound across the aisle | 7.144 s | 2.42 m | 9.63 m/s |
| Above the sorter | 10.933 s | 8.24 m | 7.14 m/s |
| D05 upper window | 11.918 s | 8.22 m | 7.09 m/s |
| Clear of the awning | 13.187 s | 8.15 m | 7.12 m/s |
| Westbound across the court | 16.071 s | 2.41 m | 7.00 m/s |
| Trailer entrance | 18.234 s | 2.49 m | 9.73 m/s |
| Trailer exit | 19.478 s | 2.46 m | 9.76 m/s |
| Between the D03 chutes | 20.339 s | 2.45 m | 9.75 m/s |
| Recovery in the cross aisle | 23.200 s | 2.45 m | 0.07 m/s |

The roll starts at 13.200 s, just beyond the awning. For 600 ms the pilot input requests 94% right roll with 12% throttle. Measured roll rate peaks at 611°/s. The rate integral through the initial catch at 13.950 s is 363.7°. The body up axis reaches a vertical component of −0.995, confirming inversion. Peak height across the line is 8.28 m. The finish is near X 169.00, Y 2.45, Z 137.97.

## Authoring and playback

This is an original synthetic line. During development, an offline steering calculation used the simulated position, velocity and attitude to plan turns and throttle corrections at 50 ms intervals. The launch, bank timing and roll were tuned on the actual virtual controller and collision geometry. The result contains 437 changes to four normalized stick channels. Playback has no steering calculation, target poses, position assignments or velocity overrides.

[StickTape.gd](../game/lines/StickTape.gd) arms at 300 ms and splits playback at stick changes and intervals of at most 20 ms. The first powered climb command arrives at 400 ms. The host opens the volatile `:demo:` HD profile with stock catalog parts, a fresh pack, still air and zero simulated radio delay. Actual rates, motor signals, electrical load and contact response determine the path. A different profile, scene or physics revision can change the line.

## Regression evidence

The [headless test](../tests/flight/dispatch_run.gd) runs against the complete triangle scene. It checks the ten gates in order, inversion, roll rate, recovery, contact count and a 1.00 m swept sphere around the craft's centre on every millisecond segment from one second onward. This is a geometric margin along the tested line. It does not account for a real pilot's timing or hardware.

Host `DA807F66C1C45C86` and controller `4113CCDA4C46E277` passed on Northbank seeds 198604 and 42 with 425,336 and 425,012 solid triangles respectively. Each reference flight matched all 23,200 states after a reset, after the turbine loop and after the cooling tower dive. The test compares position, orientation, velocity, rates, RPM, motor commands, voltage, current, charge drawn and state of charge. Sampled frame boundaries also matched under simulated 30, 60, 120 and 144 Hz schedules and irregular intervals up to 238 ms. There were no reported contacts or dropped steps. Display performance and radio latency require separate measurements.

## Reproduce

From the checkout, set `$engine` to the portable Godot 4.8 Win64 console executable, `$bin` to a directory with a matching pair of DLLs and `$scratch` to an absolute directory inside the active local scratch area. The [runner](../tests/flight/dispatch_run.py) creates a fresh project, isolates the user folders and launches a windowless process. It never opens the Configurator listener.

```powershell
python -B tests/flight/dispatch_run.py --godot "$engine" --bin "$bin" --scratch "$scratch"
python -B tests/flight/dispatch_run.py --godot "$engine" --bin "$bin" --scratch "$scratch" --seed 42
```

For a previously generated full site, pass `--site` with its absolute path in place of `--seed`. The runner prints the site and DLL hashes, measured gates, replay checks and `DISPATCH PASS` on success.
