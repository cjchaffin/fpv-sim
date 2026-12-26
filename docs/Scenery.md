# Build a fly-through in Python

Try **Header 07**, a pair of steel portals carrying two flanged pipes. Fly low through both frames or skim over the beams between the pipes. The example lives outside the shipped map.

## See the opening

From the repository root, run this with Python 3.10 or newer. The standard library is enough. The check runs in memory and writes no files.

```sh
python -B tests/site/example_bay_check.py --preview
```

Use `python3` or `py -3` if that is how you start Python. Each `#` in the front view marks a solid surface along the sightline. The checker then sweeps spheres against the actual collision triangles in both directions. Expect `PASS`, 12 bay sweeps and a repeated seed. You can drop `--preview` for a quicker check.

## Make one change

Open [example_bay.py](../tools/site/example_bay.py). Change `WIDTH` from `5.0` to `4.8` and run the check again. **The right lane should fail.** Its centre is 2.15 m east of the opening’s centre. The original post starts at 2.50 m, leaving 35 cm. A sphere with a 30 cm radius clears it, and a 40 cm sphere clips it. Narrowing the opening moves the post to 2.40 m and leaves only 25 cm.

Restore `WIDTH = 5.0`. For a first design change, try a different beam colour or a second brace. Keep the reference paths fixed while you adjust the geometry.

## Build your own

Start a branch in your fork. Copy the [bay](../tools/site/example_bay.py) and its [checker](../tests/site/example_bay_check.py) under new names. Update the module import and references, give your probes and camera unique names, and adapt the test paths to the line you want to fly.

- Coordinates are metres in a right-handed world. +X points east, +Y up and +Z south. The preview looks north along −Z. The local `p()` helper moves every part together.
- [Mesh primitives](../tools/site/mesh.py) include boxes, beams and tubes. A box takes its centre and **full** dimensions. [Works](../tools/site/works.py) adds pipes, ladders and steelwork. Use the [existing material keys](../game/site/World.gd).
- Give physical obstacles solid geometry. Use `solid=False` for details like paint on concrete. Add `site.test(name, start, end, radius, clear)` for an open line and a deliberate hit. Keep seed variation local with `Random(seed)`.
- Check the same seed twice and try a second seed with `--seed 42`. The checker compares geometry, collision and metadata.

## Try a location

```sh
python -B tests/site/example_bay_check.py --at 75 180
```

This optional check adds the bay to a temporary in-memory Northbank at X 75, Z 180. It screens an 8 × 18 m lot up to 6 m high, then checks the combined probes and pad ascents. Try `--at 0 154` to see the protected test field rejected. These coordinates are examples. Site changes can affect results. The command leaves the source and installed maps untouched.

Review [roads](../tools/site/grounds.py), [launches and district calls](../tools/site/generate.py) and the [recorded flight lines](Locations.md). Preserve approaches, exits and recovery space. The lot screen can reject near misses. A passing sweep covers that straight segment and radius. Native dynamics, curved lines, foliage visibility and lighting still need separate review.

To test an existing district, run `python -B tests/site/dispatch_check.py --quick` for [Dispatch 12](Dispatch.md). Add `--full` to include the current combined site.

The example bay’s `--at` option is specific to Northbank. For the other three locations, start with [the site registry](../tools/site/locations.py) and run `python -B tests/site/locations_check.py --map Mesa`. The keys are `Tideway`, `Mesa` and `Meridian`. Repeat with `--seed 42` for a second vegetation and detail placement. Each map has its own coordinates, so include the map and nearest pad with any proposal.

## Share it

Follow [CONTRIBUTING.md](../CONTRIBUTING.md). Link the issue in your pull request. Include your proposed X and Z, the pilot’s approach, dimensions, seed, test commands, results and any untested assumptions. Leave the shared map unchanged for an isolated proposal. Review the diff before pushing your source and tests.

A prompt you can give a coding assistant in your fork looks like this.

> Read AGENTS.md, CONTRIBUTING.md and docs/Scenery.md. Copy Header 07 into a new module and checker for a small service arch. Keep both directions clear under the arch and add a blocked test through a post. Run the Python checks and show me the preview, results and diff. Leave the shared map alone and wait for my review before pushing.
