# Dispatch 12

Dispatch hall sits in the southeast of Northbank. Look for the red tower marked **12**, three sawtooth ridges and a faded shipping sign over five loading bays. A missing roof and the buckled beam at the east end expose the sorting floor. The fork truck, carts, partly unloaded trailer and damaged return belt tell the story of a shift cut short.

## Lines to try

- **First pass.** From the Dispatch hall pad, fly north through D02 at about 2.4 m above the yard. Keep the painted lane between the columns and duck under the sorting bridge. The far door points out between the groves. For a shorter run, turn left at the yellow cross aisle.
- **Loading loop.** Enter D05 low, pass under the bridge, pull up in the clear cross aisle, and return above the bridge through the broken upper window. Leave room to clear the awning as you drop back outside. The diagonal glass remnants, steel dividers and lamps have collision.
- **Trailer run.** Line up with D03. Aim through the open semitrailer at roughly 2.4 m above the yard, carry through the bay and turn into the cross aisle. The roller chutes flank the exit.
- **Shaft dive.** Find the yellow rim on the red tower. Descend through the centre of the spiral, then take the southwest gap over the yellow scanner towards D02. The higher exit at about 4.4 m above the yard offers extra clearance. Set up the recovery early. The lower turn of the chute and the scanner are solid.

These lines have geometric clearance checks. The listed heights describe the scene and the tested path centres. Momentum, camera offset, tilt and pilot inputs still determine whether a manoeuvre succeeds.

## Layout and ownership

[dispatch.py](../tools/site/dispatch.py) exports `build(site, seed)`. Northbank calls it once before planting. Units are metres, +Y is up, +X is east and +Z is south.

| Feature | World coordinates or dimensions |
| --- | --- |
| Warehouse | X 144–204, Z 120–156, slab top Y 0.10 |
| Loading court | X 142–208, Z 156–184, road on Z 174 from the west |
| North tie-in | X 158 at Z 120 |
| Launch | ID `dispatch`, position (158, 0.072, 178), yaw 0° |
| Tower and lift | Centre (179, 126) in XZ, skylight at Y 27.43, highest beacon Y 29.79 |
| Cross aisle | Z 138, roof opening at X 159, opposing upper side windows at Y 8.2 |
| D05 return | X 189, low line Y 2.4, high line Y 8.2 |

No changes to shared terrain or groves are required by the module. The lead owns the road and apron surface. Geometry is authored for this game. It reuses the project's [mesh compiler](../tools/site/mesh.py), [steelwork and stairs](../tools/site/works.py), [plant strips](../tools/site/botany.py), materials and [texture credits](../licenses/Poly-Haven.txt). No external vehicle model, licensed brand, map survey or physical building dimensions were used. The conveyor, cab, packages and machinery are stationary.

A local random stream changes weathering, selected missing sidelights, carton colours, rubble and weeds. The shaft, bridge, gates, flight gaps, mast, access routes and cameras stay fixed. Solid triangles come from the same geometry as the rendered surfaces. Lettering, thin paint, flush trim and ground foliage are cosmetic. Keep the five camera IDs `dispatch_court`, `dispatch_sort`, `dispatch_lift`, `dispatch_drop` and `dispatch_breach` for the lead's `--shots` review.

## Independent checks

Run from the project root with Python 3 and bytecode caching disabled. The checks build the mesh in memory and create no files. The full pass tests the current combined scene including other districts, pads and planted trees.

```powershell
python -B tests/site/dispatch_check.py --quick
python -B tests/site/dispatch_check.py --full
```

On 26 December 2026 UTC the revised district generated 52,871 triangles at seed 198604, including 43,972 solid triangles in 41 material and spatial batches. The largest tested variant had 52,951 triangles against a 70,000 target. Seven distinct seeds and one repeat passed finite-value, bounds, nondegenerate triangle, winding, coincident-face and metadata checks. Foliage cards use two-sided shading and are exempt from the face-normal and coincidence tests. The repeated default geometry and metadata fingerprint matched `dd78fa026a6ed3e65dc5aea4351d6451003a837fb72f5bdce7512079d5739d4b`.

The [test](../tests/site/dispatch_check.py) independently measures distance from each sweep segment to candidate triangles using face, edge and vertex cases. It checks both directions for 35 exported route and obstruction probes, eight additional clearance probes, 85 connected flight segments, the launch and five cameras. All 2,144 isolated sweeps and 628 combined sweeps passed in the tested scene with 425,480 solid triangles. Combined counts will change as the site evolves.

The D05 route clears a 1.2 m radius along two 2.9 m turns joined by straight passes under and over the bridge. The tower recovery clears a 0.95 m radius from Y 42 through a 3.5 m quarter circle beginning at Y 7.9, out over the scanner, then around a smooth descending bend through D02 to the pad. The checks expand each chord by a bound on its deviation from the intended arc or cubic curve. They cover the full continuous path between samples.

At Y 4.4 the horizontal dive recovery segment from (179, 126) to (168, 130.54) in XZ clears a 1.25 m sphere and contacts at 1.36 m. At Y 3.8 the corresponding limits are 0.72 and 0.76 m. These are radii swept along straight lines. Native collision timing, flight dynamics and final rendered appearance are separate integration checks.
