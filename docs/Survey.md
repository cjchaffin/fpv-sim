# Windows route memory survey

Use [survey.py](../tools/survey.py) to compare two packaged builds on the same PC. It runs the [standard benchmark](Locations.md#measure-all-eleven-flights) once per location through [run.py](../tools/run.py). Each launch uses a fresh synthetic profile, stock aircraft, hidden window, real audio driver, restricted path and scripted controls. The tool works offline and requires no editor or additional Python packages.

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

The default runs every [audited location](../tests/flight/bench_report.py) sequentially at 1920 × 1080 High with a 165 fps cap. The timeout is 150 seconds per location. For a short investigation, add `--location Mesa` to both runs. Other options include `--size 1440x1080`, `--quality low`, `--quality ultra`, `--uncapped` and `--seconds 210`. Keep other graphics workloads idle. The runner requests a hidden window and uses the same off-screen placement as the standard benchmark. Rendering and audio work still run.

Starting in 0.6, `--sky sun`, `--sky cloud` and `--sky blue` select Late sun, High cloud and Blue hour. Violet stays at night. A preset mismatch on a daylight map stops a matched comparison. The default `sun` includes the original daylight in earlier builds, so a comparison with 0.5 measures the full change to the default lighting. The setting is local to the benchmark.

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

## Audit or compare

The survey directory contains the following local files.

| File | Contents |
| --- | --- |
| `survey.json` | Settings, issues, route frame metrics, load time and peak bytes by phase. Peak times are milliseconds from process creation. |
| `<Location>-memory.csv` | Elapsed microseconds, working-set bytes, private bytes and the OS peak working set observed at each sample. |
| `work/<Location>/benchmark.json` | Original timing intervals, device information and game checks. |
| `<Location>.log` and `work/<Location>/*.log` | Local diagnostics. Logs and synthetic profile folders can contain local paths. Keep them outside the repository. |

A nonzero game or runner exit, failed game check, failed strict audit, requested settings mismatch or unusable memory trace fails the survey. A failed attempt can retain measurements for diagnosis. To inspect a specific report, run the same independent audit used for package acceptance.

```powershell
python -B tests/flight/bench_report.py (Join-Path $work 'baseline01\work\Mesa') --strict
if ($LASTEXITCODE) { throw 'Review the route checks' }
```

`compare` accepts directories or their `survey.json` files. It reports **candidate minus baseline**. A negative time means a shorter interval. It rejects failed or incomplete runs, different location or route order, unexpected route durations and mismatches in resolution, quality, cap, seed or the digest of the CPU, GPU and audio driver labels. Matching labels cannot establish identical hardware, driver builds or background load. Build version and triangle count can change between versions. Keep route recordings, launch conditions and visibility scenarios comparable when following the [roadmap](Roadmap.md). New areas use the itinerary maintained by the benchmark auditor.

## Test the wrapper

Run the synthetic tests with temporary files redirected to local scratch. The Windows child test allocates memory in a Python subprocess. It starts no game or graphics session.

```powershell
$previousTemp = $env:TEMP
$previousTmp = $env:TMP
try {
    $env:TEMP = $work
    $env:TMP = $work
    python -B tests/test_survey.py
    if ($LASTEXITCODE) { throw 'Survey wrapper test failed' }
} finally {
    $env:TEMP = $previousTemp
    $env:TMP = $previousTmp
}
```
