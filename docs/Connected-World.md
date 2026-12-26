# Connected flight area · 1 km

**Estuary Quays** joins four waterfronts across two tidal channels. The flight area is one square kilometre. A single loading step installs the visible and collision geometry before launch. Crossing a bridge never triggers a site swap. This tests continuous flight within one loaded scene. Streaming and larger footprints require separate measurements.

## Try the three flights

In **Free flight**, press **M**, select **Estuary Quays** and choose a number. Tap **Tab** to slow a turn. **Esc** returns to the map. **Enter** starts an attempt with your own aircraft at that line's first pad, disarmed.

| Key | Starting pad | Distance | What to watch |
| --- | --- | ---: | --- |
| [1 · Quay circuit](EstuaryCircuit.md) | Foundry quay | 1,539 m | Four bridge crossings with a right turn at each bank. The final turn brings Copper span back into view. |
| [2 · Fan sprint](EstuarySprint.md) | Sail loft | 648 m | Ten openings across two fast passes. At 10.9 s the quad turns right while still sliding east. |
| [3 · Beacon reach](EstuaryReach.md) | Beacon steps | 2,457 m | Three outer turns and two continuous 860 m runs through Beacon lock. At 50.4 s look west over the south bank. |

The circuit distance is horizontal. The other two distances follow the simulated three-dimensional path. All three use recorded stick commands, a stock K5, a fresh virtual Betaflight instance, a full pack, still air and the normal contact solver. On the [combined mesh](Estuary.md) the three tests compared 119,255 scheduled replay poses against the one-millisecond references. The [contact audit](Estuary-Contacts.md) counts every support correction during takeoff.

The five earlier locations reset at ±255 m horizontally. Estuary resets beyond ±505 m, keeping the same 183 m ceiling. Beacon reach spends 57.561 s outside the old horizontal boundary. It turns near Z = −457.8, +464.1 and −456.6 m without an edge warning. The two timed crossings run from 20.435 to 49.413 s and from 55.604 to 85.752 s. Each passes under five spans and through two hoops.

## What counts as a line

There are **38 distinct lines per square kilometre**. Each has at least a 25 m approach, 20 m of constrained travel, 25 m of recovery and a 1 m clear radius. A separate probe must hit the overhead obstacle. The count excludes reverse passes, the return route and parallel duplicates. These are [geometric paths](Estuary.md), of which three guided sequences are flown with the controller.

- Nine seeds passed 2,216 sweeps each, plus 112 [waterfront equipment](Estuary-Port.md) checks each. Ground and water contact were probed at one-metre spacing across the central joins. A 4.8 m sphere cleared the four-corner circuit in both directions.
- The [coast](Estuary-Coast.md) begins beyond the reset boundary. Its decorative geometry leaves all 78,924 collision triangles unchanged. The six-site [lighting regression](Estuary-Light.md) matched each earlier bake byte for byte and repeated the new field.
- The [launch test](Pad-Review.md) covered 31 pads with four aircraft in the expanded import. Its 512 assertions included waiting a minute before lifting off on both controllers. All 14 guides restarted with no settling hold.

## Windows timing and process memory

On 26 December 2026 UTC, the Windows stage for 0.8.0 B used the packaged game, virtual controller, real WASAPI output and a new synthetic profile per location. The machine had an i5-13600K and an RTX 4070 Ti. Quality was High at 1920 × 1080 with a 165 fps limit. Daylight sites used Late sun. Violet was at night. The PCK SHA-256 begins `f65964f12e4a5bc9`. The native host begins `eb96cc6c3917dc84` and virtual firmware `6d6a2959312e55c3`. Survey SHA-256 begins `fff992b30eb74333`.

Load time includes scene preparation, settling and an initial drawable readback. Memory figures are independent process peaks in MiB. They do not measure graphics memory. The sampler retried a Northbank counter read when Windows initially reported a working set 4 KiB above its peak. The longest gap between retained samples was 100.314 ms on Violet, 71.204 ms on Estuary.

| Location | Load (s) | Working set | Private bytes | Warm intervals | p99 (ms) | Max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 5.883 | 1,720.5 | 2,930.2 | 8,449 | 6.189 | 7.019 |
| Tideway | 4.984 | 1,575.9 | 2,793.1 | 6,766 | 6.193 | 7.721 |
| Mesa | 4.604 | 1,437.1 | 2,410.3 | 6,121 | 6.229 | 6.723 |
| Meridian | 5.028 | 1,526.6 | 2,497.0 | 5,248 | 6.189 | 7.538 |
| Violet | 4.605 | 1,467.5 | 2,433.7 | 5,974 | 6.200 | 6.934 |
| Estuary | 4.873 | 1,601.0 | 2,823.5 | 37,103 | 6.194 | 7.293 |

All 14 flights reported 165.0 fps at the cap with no dropped steps, clamped replay time, impacts or sampled audio skips. Across the 69,661 warm frame intervals the median was 6.060 ms, the 95th percentile was 6.084 ms, the 99th percentile was 6.195 ms and the longest was 7.721 ms on Tideway. These intervals exclude the initial warm-up of each line. They describe one ordered run on this machine.

### Estuary crossings

Each interval belongs to the section containing its recorded end tick. The 14 sections account for all 37,103 measured Estuary intervals. The longest frame came at 58.141 seconds on the circuit.

| Flight | Section | Ends at (s) | Intervals | p99 (ms) | Max (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| Circuit | Copper span | 23.300 | 3,736 | 6.233 | 6.699 |
| Circuit | Fan bridge | 43.800 | 3,383 | 6.207 | 6.675 |
| Circuit | Beacon lock | 64.300 | 3,383 | 6.169 | 7.293 |
| Circuit | Tide lift | 84.800 | 3,383 | 6.206 | 6.544 |
| Circuit | Return | 90.000 | 859 | 6.195 | 6.593 |
| Sprint | Outbound | 9.600 | 1,476 | 6.170 | 6.524 |
| Sprint | Reversal | 15.600 | 990 | 6.244 | 6.652 |
| Sprint | Inbound | 22.100 | 1,072 | 6.165 | 6.574 |
| Sprint | Return | 27.600 | 909 | 6.176 | 6.399 |
| Reach | North turn | 20.435 | 3,264 | 6.220 | 6.983 |
| Reach | Southbound | 49.413 | 4,781 | 6.189 | 6.860 |
| Reach | South turn | 55.604 | 1,022 | 6.158 | 6.362 |
| Reach | Northbound | 85.752 | 4,975 | 6.194 | 6.708 |
| Reach | Return | 109.200 | 3,870 | 6.152 | 6.626 |

### Decision

**Proceed to a 2 × 2 km trial.** The fixed lap, both long runs and the return passed with continuous geometry and no interval above 8.33 ms. The Estuary working set and private peak stayed below Northbank. The bridge views, road markings and underlying contact faces matched at the selected crossing frames. Pilot testing is still valuable for assessing the feel of the turns and the readability of the signs.

The comparison with 0.7.0 C matched only the five common areas. Their load differences ranged from −28 ms on Violet to +185 ms on Northbank. The largest increase in sampled private memory was 52.2 MiB on Violet. Cache and process variability matter in a single comparison. Keep the original circuit, heading, lights and clock for the next scale. Measure fresh crossings, returns and obstacle density in the new area before deciding on a 4 km square.

## Reproduce

Use the [build instructions](Building.md) and a fresh isolated working directory. Keep both the expanded import and the Windows stage. Name the stage folder in `$candidate`. Run these from an x64 MSVC environment with Python 3.10 or later.

```powershell
$project = Join-Path $work "out\$candidate"
$exe = Join-Path $work "stage\$candidate\Kiln.exe"
python -B tests/site/estuary_check.py --packed "$project\Estuary.site"
python -B tests/site/estuary_port_check.py
python -B tests/site/estuary_coast_check.py
python -B tests/site/estuary_light.py --baked $project
python -B tests/site/estuary_circuit.py $work --project $project
python -B tests/site/estuary_sprint.py $work --project $project
python -B tests/site/estuary_reach.py $work --project $project
python -B tests/flight/contacts.py --location all --project $project --scratch "$work\fresh-contacts"
python -B tools/survey.py run $work freshsurvey --exe $exe
python -B tests/flight/bench_report.py "$work\freshsurvey\work\Estuary" --strict
```

Follow the [survey guide](Survey.md) to compare the five matching locations with the previous version. Use a new tag for every run.
