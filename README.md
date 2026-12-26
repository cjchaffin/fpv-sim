# FPV Sim

**Kiln FPV · Windows · In development.** Fly a five-inch freestyle quad through Northbank Works. Make a low pass under the turbine crane, dive through an open roof or build a heavier quad and try the same line. Godot 4.8 renders the site. Virtual Betaflight runs on a native fixed-step flight model. Handling and parts data include estimates.

**[Start contributing](docs/Getting-Started.md)** · [Build on Windows](docs/Building.md) · [Design a fly-through with Python](docs/Scenery.md) · [Pilot controls](tools/Flight%20card.txt)

[Explore all 11 launch pads](docs/Northbank.md) for a route through the works, from an easy pass under the crane to a dive through the sorting tower. In 0.4.1, press **M** in the hangar and choose **1** for Turbine loop, **2** for Tower dive or **3** for Dispatch roll. **Enter** starts your own aircraft on the corresponding pad, disarmed.

**[Pitch an idea](https://github.com/cjchaffin/fpv-sim/issues/new?template=idea.md)** · [Report a bug](https://github.com/cjchaffin/fpv-sim/issues/new?template=bug.md) · [Contribute with or without AI](CONTRIBUTING.md)

Describe a line you want to fly or something that feels off. No code required. On Windows with Python 3 and Tk, run [Open Dashboard.cmd](outputs/Open%20Dashboard.cmd) from a checkout. GitHub activity needs a signed-in GitHub CLI. The Ideas tab saves locally. Use GitHub Issues to share suggestions publicly.

- [Current playable, milestones and next steps](outputs/Build-Status.md) · [Northbank flight report and timings](docs/Release.md)
- [Pilot experience](docs/Design.md) · [Radio calibration](docs/Radio.md) · [Virtual controller](docs/Virtual-Controller.md) · [Troubleshooting](docs/Known-Issues.md)
- [Parts catalog](docs/Catalog.md) · [Flight model](docs/Flight.md) · [Handling tests](docs/Validation.md) · [Compare a trace](docs/Trace-Comparison.md)
- [Architecture](docs/Architecture.md) · [Decisions](docs/Decisions.md) · [Asset and dependency records](docs/Provenance.md) · [Project instructions](AGENTS.md)
- [Contributing from another agent or computer](CONTRIBUTING.md)

The public Git repository holds the source, selected licensed art, tests, build tools and project docs. Playable folders, local history, pilot settings and raw pilot measurements stay on the development PC. Links into the Play directory and earlier local notes work on that PC only.

## Original brief

- [Build plan and acceptance tests](outputs/Build-Plan.md)
- [Five-inch simulator vision and feasibility plan](outputs/Five-Inch.md)

The earlier house simulator served as a flight reference. Private handoffs, the original kickoff and the superseded whoop proposal remain local.

## How we work

CJ wants to learn how to direct AI-assisted game development. CJ describes the experience, sets priorities, flies builds and gives feedback in pilot language. Codex turns that direction into proposals, handles all engineering, assets, editor work, tests and packaging, and explains decisions through their effect on play. No coding or editor assignments for CJ. This supersedes the teaching roles in the original handoff.

The kickoff moved development into implementation on December 25, 2026 local time. The earlier plans remain historical context. Current builds and observed test results are tracked in the build ledger.

## Scope

Keep House build read-only, including its source, packaged game, map and pilot save. Keep private house geometry, photos and deployment files out of this repository. Kiln uses its own project ID, map, save slot and build directory.

Prioritize accurate handling, configuration and the pilot's view. A timed line, ghosts and rewind are optional later ideas.
