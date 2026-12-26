# Working waterfronts

Look left on the way out of Foundry quay for the red portal crane. Its hook
hangs over the water above the end of the workboat run. On the other three
quays, a blue travel lift holds a launch at Sail loft, a lookout overlooks the
rescue tender at Beacon steps, and striped tanks feed the green pipe manifold
at Sluice house. The loads, cables and vehicles are stationary and solid.
Watch for the dock ladders when skimming the water.

## Layout

[The port generator](../tools/site/estuary_port.py) uses the same local
coordinates as [Estuary](Estuary.md). Each bridge centre is X = 0 and
positive Z points inland. The second waterfront faces across the other cut.
The layout adds equipment after the districts and before spatial batching.
The seed selects paint without moving equipment or consuming the district
random streams. Existing routes, camera positions, spawn pads and probes are
unchanged.

The equipment uses the normal solid mesh primitives, including the two closed
hulls. Window panes and flush container details sit on solid walls. All 127
placements stay clear of the shipping centre lines by at least 20 m, clear of
the four approach axes by at least 12 m, and outside a 47 m radius around
each turn centre. Everything added lies inside the central 820 m square,
leaving the wide high-speed returns beyond it unchanged.

## Checks

Run from the repository root with Python 3.10 or later.

~~~powershell
python -B tests/site/estuary_port_check.py
~~~

The [port check](../tests/site/estuary_port_check.py) runs the standard
[Estuary checks](../tests/site/estuary_check.py) for each of nine seeds.
Use the optional flag `--seed 198604` for just the default map.

The test reserves the space below every existing above-ground face against
each new assembly's bounds. It permits the workshop roof to support the new
sawtooth vents. It checks the protected lanes, turns and outer limits, then
sweeps both ways through the four transverse rack exits on each quay and
against machinery, ladders and cargo. It repeats these sweeps on the
assembled docks. Each seed gets 112 additional sweeps. Across all nine, the
port's vertex positions, normals, UVs, triangle indices and collision flags
must match.

The waterfront adds 28,076 triangles, including 25,456 solid and 2,620
decorative. In the combined coast and crossing fixture this added 15 grouped
material batches. These checks measure geometry and clearances. Check the
render, frame timing and recorded flight paths in the combined game build.
