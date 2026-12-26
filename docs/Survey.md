# Windows route memory survey

Use [survey.py](../tools/survey.py) to compare two packaged builds on the same PC. It runs the [standard benchmark](Locations.md) once per location through [run.py](../tools/run.py). Each launch uses a fresh synthetic profile, stock aircraft, hidden window, real audio driver, restricted path and scripted controls. The tool works offline and requires no editor or additional Python packages.

## Record the baseline and candidate

Use 64-bit Python 3.10 or later on Windows. From the repository root, set `$work` to the absolute external local directory named `work`. Set `$baselineExe` and `$candidateExe` to the full paths of the staged or installed `Kiln.exe` files. Leave each executable with its own package files. Pick unused tags. Existing survey directories are never reused.

```powershell
python -B tools/survey.py run $work baseline01 --exe $baselineExe
if ($LASTEXITCODE) { throw 'Baseline survey failed' }
python -B tools/survey.py run $work candidate01 --exe $candidateExe
if ($LASTEXITCODE) { throw 'Candidate survey failed' }
python -B tools/survey.py compare (Join-Path $work baseline01) (Join-Path $work candidate01)
if ($LASTEXITCODE) { throw 'Surveys cannot be compared' }
```

The default runs every [audited location](../tests/flight/bench_report.py) sequentially at 1920 × 1080 High with a 165 fps cap. Northbank's reported version determines the rest of the sweep. Versions 0.4.2 and 0.4.3 cover four locations. Violet brings the count to five from 0.4.4 through 0.7.

| Release | Estuary span | Locations | Estuary guides | Total flights |
| --- | ---: | ---: | ---: | ---: |
| 0.8.0 | 1 km | 6 | 3 | 14 |
| 0.8.1 | 2 km | 6 | 4 | 15 |
| 0.8.2 | 4 km | 6 | 6 | 17 |

The six Estuary flights run for 737.5 simulated seconds before setup, warmup and transitions. The default timeout is 1,020 seconds per location. Use `--seconds` to set a limit from 1 to 3,600 seconds. For a shorter investigation, add `--location Mesa` to both runs. Other options include `--size 1440x1080`, `--quality low`, `--quality ultra` and `--uncapped`. Keep other graphics workloads idle. The runner requests a hidden window and uses the same off-screen placement as the standard benchmark. Rendering and audio work still run.

Starting in 0.6, `--sky sun`, `--sky cloud` and `--sky blue` select Late sun, High cloud and Blue hour. Estuary supports all three presets. Violet stays at night. A preset mismatch on a daylight map stops a matched comparison. The default `sun` includes the original daylight in earlier builds, so a comparison with 0.5 measures the full change to the default lighting. The setting is local to the benchmark.

Both the raw benchmark and the saved survey must identify the sky from 0.6 onward. A missing value is inferred only for earlier releases with a fixed lighting setup. A daylight preset cannot stand in for Violet's night setting.

Record the package identity, driver version and test order separately. Repeat with new tags in reverse order to check the effect of file and shader caches. Preserve first-pass hitches even when later passes are faster. A fresh process and profile do not ensure a cold OS or graphics cache.

## Read the results

The command prints a load time in milliseconds, sampled peak working set and private bytes in MiB, then the warmed frame p99 and maximum for each route. A pair such as `320.000/270.000` means 320 MiB working set and 270 MiB private memory. The two peaks can occur at different times. Each MiB is 1,048,576 bytes.

If Windows returns a working set greater than its peak in one query, the sampler prints both values and the timestamp and requests a fresh set of counters. It retries at most twice. The CSV keeps the final reading, with its own timestamp. A persistent inconsistency still fails validation. This does not repair old traces. Rerun with a new tag when acquisition fails.

| Measurement | Definition |
| --- | --- |
| Load | Engine elapsed time through `bench_us`, immediately before the benchmark header. Includes scene setup, eight settling frames and the initial drawable readback. Excludes Python startup and any time before the engine clock starts. |
| Process | All observations of the selected game process, including setup, route transitions and teardown while the process is still running. |
| Startup | Samples before the engine's benchmark header. |
| Steady | Samples within the union of all measured route windows. The initial route warmup, restart and transitions are excluded. |
| Route memory | Samples from `sample_begin_us` up to, but excluding, that time plus the sum of `frame_us`. |
| Route frame p99 and max | Existing process-frame intervals after 65 warmup frames, restart and the first 650 simulated milliseconds. The p99 uses the nearest-rank rule. `max_at_ms` is the end of the first maximum interval relative to the start of that measured window. |

The [game timestamps](../game/FlightReview.gd) avoid relying on delayed console output. Windows sample times start at process creation. The engine starts its clock during initialization, so assignment to phase boundaries is approximate. A missing timestamp on an older build leaves the corresponding phase unavailable (`n/a` or JSON `null`). It does not become zero. The standard benchmark excludes cold frame intervals. Startup memory and load time cannot establish cold frame p99, GPU time or input latency.

The Windows sampler attaches an anonymous Job Object to its own gated runner and checks the child executable identity. It reads process counters in memory at a nominal 50 ms interval, then writes the CSV after the runner exits. The working set measures resident pages, including shared pages. Private bytes measure private committed memory. Neither measures VRAM or total system memory. Check `process.max_gap_ms` and the sample count before interpreting a short spike. The OS high-water working set observed during the run is stored separately as `os_peak_working_set_bytes`. Sampled peaks can miss brief events. A frame-time outlier coinciding with memory growth does not establish a cause.

## Find a spike on a connected route

From 0.8 onward each route supplies one integer `frame_end_ticks` entry per measured `frame_us` interval. These are 1 kHz simulation ticks. They may repeat within a millisecond. They cannot move backward or advance by more than 100 ticks in one update, and the last must equal `ticks`. The survey requires the load and route timestamps.

Both the raw audit and saved survey comparison check the three-dimensional distance from the recorded `final_m` position to the expected endpoint. The four earlier Estuary flights keep their original vector format and 1 mm tolerance. North and South passage require exactly seven digits after each decimal point and a distance of at most 0.1 mm. Near 1,900 m the default vector string can round away more than that tolerance.

From 0.8.2 the strict audit requires a 165 fps cap or uncapped rendering, a positive integer `bench_us`, and positive integer `sample_begin_us` readings. Each measured window must follow setup and the preceding measured window. When comparing saved surveys, the checker also verifies the timing of memory peaks against their assigned route and segment windows.

| Estuary flight | Route ID | End tick | Position in metres (x, y, z) |
| --- | --- | ---: | --- |
| Quay circuit | `Estuary/foundry` | 90,000 | (-200, 6.497477, 160) |
| Fan sprint | `Estuary/loft` | 27,600 | (-159.971548, 6.537909, -199.978436) |
| Beacon reach | `Estuary/beacon` | 109,200 | (200.0002, 6.499593, -159.9998) |
| Harbour run (from 0.8.1) | `Estuary/drydock` | 171,500 | (200, 6.500175, 900.0002) |
| North passage (from 0.8.2) | `Estuary/airfield` | 169,800 | (200.0001526, 6.4993014, -1900.0001221) |
| South passage (from 0.8.2) | `Estuary/gardens` | 169,400 | (-200.0004578, 6.5002089, 1899.9997559) |

Use `--location Estuary` to inspect the four turns, the return and rapid crossings. Look for the first longest interval's `max_tick` and its `max_at_ms` relative to the route sample start. A spike can be visible in the maximum even if it has little effect on p99. Compare each pass separately, paying attention to the number of intervals over 8.33 ms and the sampled memory peaks. Counts depend on how many frames were rendered.

The `segments` array supplies ordered boundaries, each with a unique short ID and an inclusive integer `end_tick`. From 0.8.1 all Estuary guides require the published order and exact boundaries. The three original guides retain their 0.8.0 layouts. Harbour run adds `northbound` through tick 74,543, `pier_turn` through 83,218, `southbound` through 155,046 and `return` through 171,500.

The two passages each cover 3.8 km in one direction with a fresh virtual pack. Measure each as a separate flight. The end ticks come from the recorded crossings at the first landmark, the center plane and the last landmark, followed by completion.

| Segment | North passage | South passage |
| --- | --- | --- |
| `departure` | 18,406 at Gull terminal | 21,013 at Orchid gate |
| `first_half` | 79,639 at z = 0 | 80,296 at z = 0 |
| `second_half` | 133,572 at Sunwheel | 134,721 at Sky cradle |
| `arrival` | 169,800 at finish | 169,400 at finish |

For other routes and historical recordings, segments are optional. Use up to 48 ASCII letters, digits, underscores or hyphens, beginning with a letter or digit. Boundaries must increase from the warmup tick through the route's final tick. Each segment must include measured frames. A frame spanning a turn belongs to the segment in which it ends. The first group includes any frames ending at the warmup tick.

Each group's `end_offset_us` is the cumulative measured wall time through its last interval. Its memory window starts at the previous offset (initially zero) and excludes the end offset. A reading exactly at a boundary belongs to the following group. A short group can have valid frame timings and no memory reading, shown as `n/a`. The same uncertainty in process and engine clock alignment applies here. The reports make no estimate for segments absent from earlier recordings.

## Audit or compare

The survey directory contains the following local files.

| File | Contents |
| --- | --- |
| `survey.json` | Settings, issues, route frame metrics, load time and peak bytes by phase. Peak times are milliseconds from process creation. |
| `<Location>-memory.csv` | Elapsed microseconds, working-set bytes, private bytes and the OS peak working set observed at each sample. |
| `work/<Location>/benchmark.json` | Original timing intervals, device information and game checks. |
| `<Location>.log` and `work/<Location>/*.log` | Local diagnostics. Logs and synthetic profile folders can contain local paths. Keep them outside the repository. |

A nonzero game or runner exit, failed game check, failed strict audit, requested settings mismatch or unusable memory trace fails the survey. A failed attempt can retain measurements for diagnosis. Keep each strict audit and each survey to one release. The 0.8 series requires a full version string such as `0.8.0` or `0.8.1`. Shortened, zero-padded or suffixed labels are ambiguous and fail the check. To inspect a specific report, run the same independent audit used for package acceptance.

```powershell
python -B tests/flight/bench_report.py (Join-Path $work 'baseline01\work\Mesa') --strict
if ($LASTEXITCODE) { throw 'Review the route checks' }
```

`compare` accepts directories or their `survey.json` files. It reports **candidate minus baseline**. A negative time means a shorter interval. It rejects failed or incomplete runs, different location or route order, unexpected route durations, different segment IDs or boundaries, and mismatches in resolution, quality, cap, lighting, seed or the digest of the CPU, GPU and audio driver labels. Matching labels cannot establish identical hardware, driver builds or background load. Build version and triangle count can change between versions. Keep route recordings, launch conditions and visibility scenarios comparable when following the [roadmap](Roadmap.md).

By default both reports must cover the same locations and routes. When one release has more maps or guides, compare the shared routes of two complete sweeps with the following command.

```powershell
python -B tools/survey.py compare (Join-Path $work baseline01) (Join-Path $work candidate01) --common
if ($LASTEXITCODE) { throw 'No valid comparison of complete sweeps' }
```

`--common` verifies every route on each side against the ordered itinerary for its release, including routes excluded from deltas. It prints the names of routes present on just one side. Comparing 0.8.1 to 0.8.2 yields 15 paired flights and lists `Estuary/airfield` and `Estuary/gardens` as candidate only. Comparing 0.8.0 to 0.8.2 pairs 14 flights and also excludes `Estuary/drydock`. Shared routes must still match in duration, segment IDs, boundaries and settings.

Estuary's load and startup measurements remain comparable. With different route counts, the command omits the whole-process memory delta for that map and recalculates the steady working-set and private-byte peaks independently from the shared route windows. Full observed peaks and all individual flight measurements remain in the original survey. Extra flights contribute no samples to the paired figures.

Use the default comparison for two single-location runs with identical coverage. When adding a map or guide, record its first release in the benchmark auditor's `INTRODUCED` or `ROUTE_INTRODUCED` table so historical sweeps stay reproducible.

## Test the wrapper

Run the synthetic tests with temporary files redirected to local scratch. The Windows child test allocates memory in a Python subprocess. It starts no game or graphics session.

```powershell
$previousTemp = $env:TEMP
$previousTmp = $env:TMP
try {
    $env:TEMP = $work
    $env:TMP = $work
    python -B tests/flight/test_bench_report.py
    if ($LASTEXITCODE) { throw 'Benchmark auditor test failed' }
    python -B tests/test_survey.py
    if ($LASTEXITCODE) { throw 'Survey wrapper test failed' }
} finally {
    $env:TEMP = $previousTemp
    $env:TMP = $previousTmp
}
```
