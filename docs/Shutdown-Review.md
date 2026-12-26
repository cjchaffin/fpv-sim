# Closing the rendered game

## What failed on 0.9.0 A

Two sensor-test processes completed all 26 checks and wrote the eight expected images, then failed to exit. The captured standard output reached the pass line. The session log was still empty. One run coincided with other checks. The other reproduced on a fresh profile without competing tests. Eight later consecutive clean exits on the same binary show why one successful retry was insufficient.

The first stalled process had the same main-thread wait in two read-only stack samples 35 seconds apart. The Windows condition variable was asleep inside the engine, the 20 worker threads were waiting and the virtual controller DLL had unloaded. The game had already verified release of its audio stream. The export lacks source symbols for the exact engine call.

## What changed on B

The [Godot 4.8 shutdown sequence](https://github.com/godotengine/godot/blob/4.8-stable/main/main.cpp#L5305-L5338) deletes the main loop before asking the worker pool to exit the scripting languages. [Upstream issue 126038](https://github.com/godotengine/godot/issues/126038) describes a stall when low-priority jobs remain queued. Workers can go back to sleep while a deferred job is waiting for a free slot. The last active workers can claim that job without waking every sleeper. This fits the observed stack samples, but the samples cannot identify a particular pending job.

[Main.gd](../game/Main.gd) now calls `RenderingServer.force_sync()` on rendered exit. It then posts a low-priority task that only reads the monotonic clock and waits for that task. Given [the version's queue order](https://github.com/godotengine/godot/blob/4.8-stable/core/object/worker_thread_pool.cpp#L165-L265), this lets workers claim earlier pending jobs before the engine changes its shutdown state. Already executing work can still finish later. New submissions and changes in future engine versions remain possible.

The diagnostic reports the time taken by each call only during automated tests. Nothing runs in the flight loop. A small separate queue experiment with six low-priority slots confirmed this distinction. After 128 synthetic jobs of 35 ms each, the marker returned at 749 ms with two jobs still unfinished. The experiment waited for every job and exited at 784 ms.

## Windows checks on B

The 64-bit practice package used the same game host, virtual firmware, maps and guides as A. Of 286 packed entries, 283 were identical. The changed entries were the main script, its scene and the resource identifier cache.

| Exercise | Exits checked | Result |
| --- | ---: | --- |
| Fresh 1920 × 1080 sensor tests | 24 | All eight images per run, 26 checks, normal exit in 8.673 to 9.191 seconds from process start |
| Sensor tests with four other headless game starts per run | 6 + 24 | All passed, including the 24 separate core checks |
| Previously used profiles | 4 | HD and analog at 1920 × 1080, 1600 × 900 or 1280 × 960, including one WASAPI run |
| Other rendered controls | 10 | Six keyboard flights, two practice checks and two virtual controller checks |
| Immediate quit after changing an option | 4 + 4 | Both exit paths on both sensors and all four headless preference reads passed |

The first three groups cover 34 completed sensor tests. The 24 fresh runs spent 21 to 21,375 microseconds waiting for the marker. The four immediate exits on the expanded project spent 0.288 to 0.497 seconds waiting. A window closed just after the first frame can still have work queued. These observations describe one machine and do not rule out other exit stalls.

One additional warm-profile run exceeded a Windows shader cache path limit in a deeply nested work directory. That process closed but logged an error. The same test passed with a shorter, fresh profile path. The errored run is excluded from the table.

## Reproduction

Use the Windows [build instructions](Building.md) to set `$exe` to the staged executable and `$work` to the local work directory with both engine executables. Run the following from the project checkout. Keep the work path short for Windows shader caches. Use distinct output tags and distinct synthetic profile names for fresh starts.

```powershell
$candidate = Split-Path -Leaf (Split-Path -Parent $exe)
$project = Join-Path $work "out\$candidate"
python -B tests/ExitReview.py $work --project $project
if ($LASTEXITCODE) { throw "Exit and reopen check failed" }
foreach ($i in 1..24) {
    $name = "cold$i"
    python -B tools/run.py $work $name --user $name --exe $exe --clean-path --seconds 60 --size 1920x1080 -- --video
    if ($LASTEXITCODE) { throw "Sensor exercise or process exit failed at $name" }
}
```

[ExitReview.py](../tests/ExitReview.py) copies the expanded project to a disposable folder. Its [scene test](../tests/ExitReview.gd) changes the stick display setting on the first rendered hangar frame. It uses either the real Quit action or the root window’s close notification and signal. The latter pair simulate the [engine callback](https://github.com/godotengine/godot/blob/4.8-stable/scene/main/window.cpp). Each case must exit normally. A second headless process restores the preference and selected sensor and the runner checks the manifest digest again. The external scene test runs in portable Godot. The separate sensor exercise runs in the packaged game.
