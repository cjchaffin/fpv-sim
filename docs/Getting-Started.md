# Help build Kiln FPV

Kiln is a five-inch freestyle flight simulator for Windows. [Northbank Works, Tideway Docks, Red Mesa and Meridian Plaza](Locations.md) offer 23 launch points. There are no laps or timers to beat. The useful question for a new feature is what the pilot can do, see or feel after it lands.

## Pick something to try

| I want to… | Start here | Useful result |
| --- | --- | --- |
| Suggest a gap or trick | [Flight idea](https://github.com/cjchaffin/fpv-sim/issues/new?template=idea.md) | Name the approach, obstacle, exit and recovery space. A rough sketch of your own design helps. |
| Test the sim | [Build guide](Building.md) and [pilot card](../tools/Flight%20card.txt) | Give the build, map, launch pad, aircraft, input device and shortest way to reproduce the behavior. [Report a bug](https://github.com/cjchaffin/fpv-sim/issues/new?template=bug.md). |
| Design scenery | [First fly-through](Scenery.md) | One original structure with a clear pass and a deliberate collision. Try it with Python alone. |
| Check handling | [Flight model](Flight.md) and [validation](Validation.md) | A repeatable maneuver and a prediction you can test. Keep estimates separate from measurements. |
| Improve a component | [Catalog](Catalog.md) | Identify the parameter, units and public source. State which builds change and how. |
| Improve controls | [Radio](Radio.md) | Reproduce a problem with synthetic stick positions, then test arming, disconnect and recovery. |

The public repository contains source and documentation. Packaged playable builds are not stored in the repository. A local link into `outputs/Play` in the build ledger won't open a download on GitHub.

## First experiment

Fork [cjchaffin/fpv-sim](https://github.com/cjchaffin/fpv-sim/fork), open your fork in a local checkout and start a branch. To see how a gap is tested, run this in the checkout with Python 3.10 or later.

```sh
python -B tests/site/example_bay_check.py --preview
```

The terminal draws a pair of steel portals. The checker moves a sphere down a line near the right post. At a 30 cm radius it passes, at 40 cm it catches the post. Try narrowing the bay as described in the [scenery guide](Scenery.md). The engine and a radio are optional for this experiment.

For a first change, put your own variation in a separate module and give it a test. For a first playtest, try changing only the battery while holding the same inputs. Say where you needed to catch the dive and how the heavier build behaved.

## Working with an AI assistant

Here is a starting prompt for your own checkout.

> Read AGENTS.md and CONTRIBUTING.md as a community contributor. Find a small, testable change for the issue I selected. Explain its effect from the pilot's point of view. Show me the proposed files before editing. Use synthetic data, a local scratch directory outside the checkout and the smallest relevant regression test. Leave physical hardware and personal profiles alone. Show me the diff and test output before any push.

Describe the outcome in your own words and verify the result. Review every file before making a [pull request](../CONTRIBUTING.md). Use a small branch you can explain and link the relevant issue. Include what you tested and anything the maintainer still needs to try. Share only content you have permission to contribute. Keep personal controller dumps, recordings, logs, local paths, credentials and generated builds out of the public repo.

Community contributors can use forks. The live agent reporting instructions are for assigned project workers. The dashboard's local ideas inbox stays on your computer. Use [GitHub Issues](https://github.com/cjchaffin/fpv-sim/issues) for a public suggestion.
