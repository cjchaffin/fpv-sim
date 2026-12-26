# FPV Sim · build ledger

## Current playable · Kiln FPV 0.2.0

[Run Win64](Play/0.2.0/Kiln.exe) · [Pilot card](Play/0.2.0/Flight%20card.txt) · [Checksums](Play/0.2.0/Checksums.sha256)

2026-12-26 02:49 UTC. Stages 0–2 delivered locally. Stage 3 active, parts of 4–5 already in test. Preserve 0.2.0. First release includes virtual Betaflight 2025.12.0 beta via patched SimITL, separate Acro option, keyboard and calibratable Windows joystick, editable aircraft, 6 pads and initial Northbank. No physical calibration verified. The official App UI, in-game config import, video effects, final site and full benchmark remain ahead.

The shipped binary set matched the staged 0.2.0 candidate. Win64 headless firmware-required test passed, including 2,401 opaque OSD pixels. Scripted keyboard drive on RTX 4070 Ti at 1920×1080 passed launch, pitch, pause, low-throttle interlock, rearm, disarm, USB-loss reset guard and 37.6 ms reset. During a one-second interval, 165 frames, zero lost simulation ticks and zero steady WASAPI skips. The synchronous PNG captures stalled audio. This was a smoke test, not a performance benchmark. The game output bus was muted for automation. The output executable ran separately at 1600×900 from an unrelated directory with only Windows on PATH and isolated APPDATA. Nine rendered views were captured. The pre-release controller and map changes are in tools/site, game, src and firmware. Hash records identify packages in this initially uncommitted tree.

Worker review corrected a reset bypass when disconnected, rejected calibration selecting an old radio, and an ignored rotation-only prop strike. Portable unit and integration suites passed. An earlier background test with the entire swapchain off the desktop reported excessive audio starvation. Keep the swapchain present for timing runs. Owner assignments now include aircraft and foliage with radio, catalog and western terminal with flight, controller adapter and eastern district with firmware. Lead owns the App proof, UX, release engineering, combined simulation, world and QA.

### 02:57 UTC · Stage 3 integration

App proof passed against a fresh Godot headless session with a matched native pair. Built [Betaflight App 2026.12.2](https://github.com/betaflight/betaflight-app/tree/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a) unmodified and opened its local web UI against the game's disarmed virtual FC. The App recognized SimITL 2025.12.0. Actual roll changed from 700 to 760°/s, battery voltage became visible in profiles 1 and 2 (2081 to 6177), warning 350 to 358 cV. Closed the browser connection and listener. All three edits survived closing and reopening the EEPROM. Pointer simulation did not complete a grid drag, so a coordinate move still needs repeatable package proof. No hardware touched. First HTTP test inside sandbox timed out, then loopback-only test outside sandbox worked and shut down.

Regression found and fixed before shipping. Adding preview to the adapter changed numbered DLL exports. A stale development extension paired with that new DLL crashed on open. Always rebuild and ship both libraries together. The matching pair passed 10 fresh processes and the firmware build now generates named imports for the next link. Fixed 0–3 ms receiver packet phase on reset, residual in-process controller history remains under review. Western terminal rendered and passed combined sweeps. Next integrate in-game settings, package a local optional App, video and per-layout tests. Dynamic specialist now owns LocalApp.gd, companion tools and validation. Other owners unchanged.

## 2026-12-26 UTC · Baseline history

CJ started full implementation. No previous build or commits in this repository. README.md and four planning files were present and untracked. Original plans and the separate house handoff are preserved. All current changes are local. New simulator identity **Kiln FPV**. Map **Northbank Works**. Use the simulator's own user directory and an isolated test directory.

- Baseline verified on Windows build 26300, i5-13600K, GeForce RTX 4070 Ti 12282 MiB, NVIDIA 621.47, about 395 GB free on C. UE 5.8.0 CL 55116800, MSVC 14.44.35207 toolset folder, Windows SDK 10.0.19041.0, Python 3.13.15 and .NET SDK 10.0.300.
- Lead owns engine, world, collisions, user experience, builds and integration. Firmware worker owns firmware/ and standalone proof. Dynamics worker owns src/flight and tests/flight. Radio worker owns src/radio and tests/radio. No shared project descriptors delegated.
- Next verify Windows Godot export and real firmware before committing to the renderer. Keep flight functional with a selectable independent Acro backend. No physical radio test or real-world measurements yet.
- Local scratch for this run is the active visualization root’s work directory. Resolve a new root next session. Do not ship or reference scratch at runtime.

### 02:29 UTC · native host proof

Godot 4.8 stable (6b1d9928d) Windows release template with godot-cpp 10.0.1 and static MSVC CRT exported and ran in scratch. Exit 0. The package reported 205.138 deg/s after 130 ticks with +0.5 roll at 32% throttle using the independent controller. APPDATA pointed to isolated scratch and the engine reported the expected KilnFPV directory. This boot proof is not playable. Selected Godot for the first game. Firmware integration remains under test. Next connect world mesh, swept contact and visible flight. Radio worker follows with the aircraft model and dynamics worker with the component catalog.

### 02:34 UTC · packaged firmware closed loop

Scratch proof-bf-a Win64, isolated APPDATA and headless release executable, exit 0 and KILN_CHECK PASS. Betaflight 2025.12.0 beta through patched SimITL was the real controller with our own physics, one swept plane and 1 ms steps. At 34% throttle for 0.8 s after arming, altitude reached 1.694 m. Half roll requested 177.19 deg/s and reached 169.66 deg/s at 120 ms, then held a bank. Firmware reset 36.9 ms. Independent controller also passed. Standalone tests passed for contact (thin surface both sides, graze, gap, drop), synthetic radio and sound. No licensed physical measurements inferred. Next verify actual Configurator, render Northbank, test safety flows and ship an intermediate playable. No pilot measurements yet.

## 2026-12-26 03:14 UTC · Radio calibration · 0.3.0 development

`agent/stick-hold` from `88e0ac0` adds two-second automatic holds for center and eight end stops, a countdown, mouse reset and cancellation. Only the last hold commits the profile. Enter still captures short-range sticks. Independent review found that extra auxiliary axes could mask a low throttle. Known mappings now guard the center step and a newly discovered off-center throttle prompts for center again.

In isolated Windows scratch, MSVC x64 passed 2,095,685 native assertions including seven hold schedules at 20–1,000 Hz. Godot 4.8 headless passed the firmware-required flight check and 194 checks in `tests/radio/integration.py` with synthetic joystick and mouse events. Physical Tango 2 travel and feel remain unverified. The integration lead owns the combined rerun, visual check and next package. The local 0.2.0 playable is unchanged.
