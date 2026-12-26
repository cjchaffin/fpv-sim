# FPV Sim · Persistent build plan

**Start condition** — CJ sends the [kickoff prompt](Agent-Kickoff.md) in a separate implementation chat. This document is a plan. No build, hardware test or engine choice is implied.

**Target experience** — Pick a five-inch quad, configure it, lift off in Acro, find an unmarked gap through a turbine hall, dive past the silos and try another way back. Change the battery and feel the difference. CJ decides whether the result feels right. The agent owns the work.

## Scope of the first persistent run

Deliver milestones 0–5 below. Ship a first playable at 2 and keep it accessible throughout. Complete the supported work even when a hardware test is pending. The proposed site is about 500 × 500 m. A larger region, traffic, physical goggle output, other aircraft classes, public distribution and multiplayer are future decisions. See [pilot preferences](Five-Inch.md).

Use an estimated five-inch profile, monitor view and quiet industrial site until better evidence is available. Label these defaults. Never invent CJ's hardware, rates, measured performance or preferred video system. Design for fast restarts, clear sightlines and low input latency. No forced races or progression.

## Parallel team

The lead owns project files, interfaces, dependency versions, shared assets, integration, change review and release. Allocate as many useful independent tasks as available slots allow. With three workers use each row as a wave. With fewer, queue tasks. With more, split independent tests or research. Begin the next available task when its dependencies are ready.

| Wave | Specialist 1 | Specialist 2 | Specialist 3 |
| --- | --- | --- | --- |
| A · Evidence | Standalone Betaflight and libfpv feasibility | Renderer, Windows packaging and license review | Read-only review of house input, flight and test patterns |
| B · Core | Flight backend and telemetry | Radio calibration, arm and failsafe | Industrial blockout, collision and spawn |
| C · Experience | Configuration and save isolation | Video, OSD and camera | Workshop, parts and battery effects |
| D · World | Seeded structures and terrain | Lighting, materials, audio and readability | Collision sweeps and streaming stress tests |
| E · Independent review | Reproduce flight and save tests | Inspect packaged visuals and performance | Clean launch, recovery and dependency audit |

Each assignment includes objective, dependencies, exclusive files, scratch subfolder, test command or observable outcome, and return format. Require changed paths, results, reproduction steps and gaps. No concurrent edits to one binary asset or project descriptor. Route shared changes through the lead. Serialize competing editor, GPU and packaging jobs. Reviewers should test another worker's work. Reproduce important failures, fix them and rerun affected tests.

## 0 · Establish the baseline

- Follow CJ's startup route. Inspect repository status and protect existing changes. Create a current-session work directory under the exact writable visualization root plus Windows subfolder work. If unavailable use a unique local CodexScratch work directory under LOCALAPPDATA. Pass the resolved absolute path to every worker. Never put scratch in Drive-backed folders or create links back to scratch.
- Verify engine, compiler, SDK, disk and GPU availability. Record versions. Keep the house checkout, game, assets and saves read-only. Use independent project identity, map, user data, build paths and save slots. Keep private files and real aircraft configs out of commits.
- Start outputs/Build-Status.md with the current milestone, owners and next action. Settle units, coordinate conversions, monotonic timestamps, normalized channels, fixed simulation ticks, contact ownership and profile IDs before workers integrate. One simulation owns flight state.

**Exit** — A clean baseline inventory, assigned work and a reversible test path. Start technical experiments immediately.

## 1 · Prove the control loop and select an engine

Test a pinned [libfpv](https://github.com/hammerill/libfpv) revision standalone in local scratch. Verify actual firmware version, virtual controller connectivity, a rate change, save/reload, motor response and OSD output. Record unsupported features. Keep configuration endpoints local and isolated from physical flight controllers.

Compare a Godot integration with a viable Unreal 5.8 approach using Windows build reliability, firmware fidelity, latency, visual quality and licensing. Check current primary terms for all dependencies. Avoid directly combining GPL firmware with Unreal. Process separation alone does not establish compatibility. Favor a proven compatible path with real firmware. If blocked, use a replaceable original flight backend and keep firmware support explicitly pending. Do not let dependency work stall the playable room-scale tests or site blockout.

**Exit** — Record the choice, evidence and fallback. Run a repeatable stick-to-pose test without waiting for physical hardware.

## 2 · First playable Windows build

- Implement calibrated Tango 2 input, Acro, arm/disarm, pause on disconnect, safe recenter/rearm, and instant reset. Provide a keyboard or gamepad fallback for testing. Show live channels and allow tilt and horizontal FOV adjustment.
- Build a true-scale open test area beside an original turbine hall, pipe racks and silo. Provide a safe launch, a low pass, a vertical dive and a linked return. Preserve space to recover. Add readable lighting, motor sound and impact feedback.
- Test axis signs, held bank, throttle chop and catch, high-speed thin-wall impacts, open gaps and reset under one second. Verify the reset clears motion and simulation history. Use scripted input for repeatability. Inspect actual rendered views from launch, inside and on exit.

**Release** — Package Win64 into a fresh versioned outputs/Play directory. Launch the packaged executable with isolated user data. Confirm map, materials, controls, audio path and reset survive packaging. Provide executable path, controls, limitations and a short flight to try. Keep working.

## 3 · Controller configuration and video

Support separate saved profiles. Use copies of supplied configuration only. Report applied, translated, skipped and hardware-specific settings. Test a rate change through Configurator where supported. Verify commanded rates and persistence after restart. With a fallback backend, expose only functioning controls and describe the missing firmware features.

Provide selectable analog and HD views. Verify a live voltage element, warning threshold, repositioning and persistence per layout. Separate OSD rendering from camera optics, link artifacts and optional latency. Identify approximations and avoid claiming exact headset behavior.

**Exit** — Repeat the configuration round trip on the package. Check that switching quads or video modes leaves other profiles intact.

## 4 · Workshop and flight validation

Provide a small editable catalog with a frame, motors, props, battery choices, camera, VTX, radio and goggles. Record units, source, confidence, compatibility, position and which properties affect simulation. Start with one coherent build and two battery options. Highlight unsupported or cosmetic choices. Save, duplicate, edit and reload a build.

Test ballast separately from battery changes. Compare hover, coast, roll reversal, sag, acceleration and recovery with identical input traces. Record expected direction, measured result and anomalies. Compare fixed-tick traces at 30, 60, 120 and 144 render FPS where feasible. Log dropped ticks and drift. Distinguish simulated schedules from achieved frame rates. Use real logs only when available and reserve a separate maneuver for validation.

**Exit** — A component change has measurable, explainable consequences. Record unknowns and identify what still needs CJ's judgment.

## 5 · Expand, polish and verify

Develop the industrial site around reusable seeded structural bays, pipework, vegetation and weathering. Preserve edited landmarks and protected flight corridors across regeneration. Validate a seed twice, inspect the scene and sweep representative window edges, roof openings and connected paths. Test fast reversals, remote resets and collision loading at a streaming boundary if enabled. Leave an expansion edge toward the future district.

Benchmark the packaged route at a recorded resolution and quality setting. Report median and 95th/99th percentile frame times, hitches, hardware and any missing measurements. Inspect moving footage for pop-in, blur and exposure shifts. Fix reproducible crashes, invisible blockers and save corruption before release.

**Final delivery** — Retest a fresh versioned package, provide an executable, pilot guide, parts and dependency provenance, known limitations, reproducible test summary and next pilot questions. Confirm no dependency on scratch paths or House build. Retain the last verified build. Mark the run complete or explicitly partial.

## Continuity and recovery

Update outputs/Build-Status.md after each integration, release, failure that changes direction and before any pause. Keep raw logs in scratch. Preserve concise evidence and reproducible commands in the project. Record build ID, source revision or change inventory, verified executable, test outcomes, active workers, blockers, assumptions, and exact next action. Never record secrets.

On resume, inspect the working tree and current agent state, reconcile the ledger and rerun a small smoke test. Recreate missing scratch from source. Avoid duplicate workers. Do not overwrite CJ's edits or remove prior builds. If a decision blocks only one feature, continue unrelated work. Ask CJ only for consequential choices, necessary permissions or pilot observations. A planned feature is never a passed test.

## Approved continuation after the six stages

The [version roadmap](../docs/Roadmap.md) governs work after the first six stages. Finish the four-location and nine-flight releases before 0.5 flight realism and radio refinement. Continue through graphics, component customization, a connected area starting at 1 × 1 km, DVR and practice features, then final validation. Benchmark performance and line density at every size before choosing the next footprint. Keep real handling measurements separate from simulator estimates.
