# Kiln 0.9.0 · Windows practice checks

The [practice guide](Practice.md) explains playback, rewind, launch spots and racing a previous attempt. This report covers the Win64 export and its matching expanded project. Every flight used simulated input. No transmitter, physical flight controller or pilot save was used.

## What shipped

Candidate B was installed as 0.9.0 after the [shutdown review](Shutdown-Review.md). All 159 export inputs and 30 staged files matched the manifest. The only source change from A to B was the exit handler.

The staged executable created a clip, played it, restored control after a rewind, marked a launch spot and followed a reference quad. It passed 77 checks in that run and 18 after reopening the profile. Removing the saved clip left the current flight available. A separate profile guard rejected 46 unsafe starts, accepted one valid site test and preserved all 235 synthetic files.

| Staged exercise | Result |
| --- | --- |
| Virtual controller and restart | 91 and 7 checks |
| Workbench and restart | 79 and 24 |
| Settings and restart | 41 and 65 |
| Latency lab | 69,185 |
| Northbank guides | 142 |
| Maps and last launch recovery | 553 and 3 |
| Video, headless core and rendered menu tour | 26 video checks, core and tour completed |

The [controller comparison](Practice-Parity.md) includes a native replay against earlier firmware. On Red Mesa a five-millisecond voltage dip can cross a [battery sample](Battery-Replay.md). A previous flight can therefore change one warning for 0.2 seconds. Comparing like schedules preserved both controller input and output bytes. The guide trajectories matched.

## Practice and recovery

The [expanded-project runner](../tests/practice/check.py) uses the scripts and native modules from the export input with an isolated headless Godot instance. The package tests above use the exported game itself.

| Check | Result |
| --- | --- |
| [Recording and seeking](Recorder.md) | 752 checks |
| [Saved launch surfaces](Spots.md) | 1,664 across 39 pads |
| [Ghost timing and identity](Ghost.md) | 358 |
| [Virtual controller profiles](Profile-Guard.md) | 428 with 26 cold starts |
| [Retry and rearming](Retry.md) | 267,155 assertions in this run |
| [Keyboard and simulated switch transfer](Practice-Input.md) | 286 |
| [HD and analog return](Practice-Optics.md) | 851 |
| [Map changes](Practice-Maps.md) | 275 with a new profile and 145 with missing content |

Source checks also exercised 119,004 menu assertions at four shapes and the mocked Windows radio path. The latter passed 390 integration, 136 controller-access and 217 map-transition checks. Mock input cannot establish a physical transmitter’s mapping or latency.

## Frame timing

On a Core i5-13600K and RTX 4070 Ti, the exported game ran all 17 guided flights at 1920 × 1080 High with WASAPI audio. Each reported 165 fps at the 165 fps cap. Across 153,614 warm intervals the median was 6.060 ms, p95 was 6.083 ms and p99 was 6.183 ms. The longest was 14.784 ms. The count over 8.33 ms was 6. None exceeded 16.67 ms. The six reports passed 114 game checks without dropped simulation steps, clamped time, reported impacts or sampled audio skips.

| Area | Load s | Peak working MiB | Peak private MiB | Intervals | p99 ms | Longest ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 5.893 | 1,736.6 | 2,973.1 | 8,448 | 6.182 | 7.783 |
| Tideway | 5.159 | 1,611.8 | 2,845.8 | 6,765 | 6.154 | 6.506 |
| Mesa | 4.756 | 1,445.3 | 2,404.3 | 6,121 | 6.218 | 6.641 |
| Meridian | 5.084 | 1,523.1 | 2,471.6 | 5,248 | 6.185 | 6.693 |
| Violet | 4.659 | 1,474.7 | 2,440.5 | 5,974 | 6.201 | 6.773 |
| Estuary | 6.523 | 1,968.1 | 3,460.4 | 121,058 | 6.182 | 14.784 |

These [process callback intervals and sampled memory](Survey.md) come from a fresh process per area. They exclude screenshot writes and do not measure display latency, VRAM or live DVR costs. The [previous survey](Sound.md) recorded a pooled p99 of 6.184 ms. These tests cover one PC.

## Installed copy

The installer-free copy passed 31 file checksums, a second archive audit and a second runtime inventory. The game recorded and reopened a practice session, saved and reopened an aircraft and a virtual tune and repeated the latency lab. Estuary loaded with 1,461 probes and 12 pads. A scripted keyboard flight at 1920 × 1080 took off, reset and sent 111,613 stereo frames to WASAPI with no reported skips or rejected buffers. The test bus was muted.

| File | SHA-256 |
| --- | --- |
| Export manifest | `fb21d68fc88302c6d797e1a1a62798b6f8663f2a01aa5d1f73d591c3ad50d522` |
| Kiln.pck | `d59a1b1003ee9827acdd8dd3c70f8eca361e4314ca5ec926363a21853065dd6f` |
| kiln.dll | `96a38a0ac4c44e77c03ccac7113cee72d6acb2cc37895273fb13394405f45aef` |
| bf_flight.dll | `852049740fafd835b13843c73c119a1d51efedcb4f6fec20991b6573393199cf` |

## Repeating the test

Use [the build instructions](Building.md) with a separate local work directory. In the same PowerShell session, use an unused capture tag for each process.

```powershell
python -B "$src\tools\run.py" $work sensor --exe $exe --clean-path --size 1920x1080 --user sensor -- --video
if ($LASTEXITCODE) { throw "Video check failed" }
python -B "$src\tools\survey.py" run $work practiceTiming --exe $exe --seconds 1020
if ($LASTEXITCODE) { throw "Survey failed" }
```

The [launcher](../tools/run.py) checks the final message for each requested test after the process returns. A previous log cannot pass a new test. If the game fails to close, the timeout fails that run even if the console contains a positive result. A restart check should use the same `--user` with a new output tag.
