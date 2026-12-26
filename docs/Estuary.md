# Estuary

This guide describes the 0.8.0 central district. See [Outer harbour](Outer-Harbour.md) for the 2 km map and [Longshore](Sound.md) for the 4 km map. The original Estuary Quays occupied a 1 × 1 km flight area with four quays, two tidal channels and four bridges. One continuous mesh carries the entire route. This is the first [connected-world checkpoint](Roadmap.md#connected-world-checkpoints). Its results describe a single loaded site.

## Fly the quay circuit

From the hangar, press **M**, choose **Estuary Quays** and press **1** to watch the [circuit](EstuaryCircuit.md). Press **2** for [Fan sprint](EstuarySprint.md) or **3** for [Beacon reach](EstuaryReach.md).

Start at **Foundry quay**. Follow the double stripe north through the orange cable supports. Aim about 6.5 m above the road. Cross the channel, follow the painted right turn and look for the next bridge number. Four right turns bring you back to the foundry. Try the same circuit in reverse.

| Pad | Start (X, Z) in metres | Heading | Crossing | What to look for |
| --- | ---: | --- | --- | --- |
| 01 · Foundry quay | −200, 160 | North | Copper span | Red and white furnace stacks behind you, copper cables ahead |
| 02 · Sail loft | −160, −200 | East | Fan bridge | White roof folds behind you, blue and white bridge ribs ahead |
| 03 · Beacon steps | 200, −160 | South | Beacon lock | A striped open lighthouse behind you, twin yellow hoops ahead |
| 04 · Sluice house | 160, 200 | West | Tide lift | Red paddle wheels behind you, two pairs of counterweights ahead |

North is negative Z. East is positive X. The quays and bridge decks are at Y = 0. The water is a solid surface 2.4 m below the quays. The workboats and paddle wheels stay fixed.

**Take the water route.** North cut runs along X = 0 and East cut along Z = 0. Cross the open basin and look for the channel name on the side of the next bridge. Keep enough height to clear the road deck and curbs when crossing the bridge sideways. Look for the buoys near the shore to line up a pass through a workboat.

**Try a vertical transfer.** Each district's tallest structure has a central drop at X and Z magnitudes of 335 m. The southwest furnace is at (−335, 335), the northwest sail shed at (−335, −335), the northeast lighthouse at (335, −335) and the southeast wheels at (335, 335). Enter from above and recover toward the same compass heading as the local launch pad. There is also an elevated passage at right angles to the low exit.

## Find a line

Heights below are metres above the quay. Each entry identifies a distinct obstacle sequence. The two cross-channel routes add to the 36 routes in this table.

| Route | Foundry · SW | Sail loft · NW | Beacon · NE | Sluice house · SE |
| --- | --- | --- | --- | --- |
| Bridge · 6.5 m | Copper span | Fan bridge | Beacon lock | Tide lift |
| Workboat · 3.6 m | Coal lighter | Race tender | Rescue barge | Turbine scow |
| Upper frames · 16 m | Overhead pour | Sail frames | Semaphore | Upper gates |
| Landmark · 6.5 m | Kiln tunnel | Keel run | Lantern walk | Wheel trench |
| Cross passage | Blast gallery · 21 m | Rigging deck · 19 m | Watch passage · 24 m | Axle bore · 28 m |
| Workshop · 4.4 m | Mould shop | Canvas shop | Rescue hall | Pump shop |
| Shore · 4 m | Scrap hoists | Mast racks | Beach huts | Valve racks |
| Inner court · 5.5 m | Ladle court | Regatta court | Signal court | Lock court |
| Perimeter · 3.1 m | Fuel line | Spar line | Lifeboat launch | Siphon line |

## Measure the geometry

The [route checker](../tests/site/estuary_check.py) builds the [site](../tools/site/estuary.py) in memory with Python 3.10 or later. From the checkout, use the first command to list approach distance, entry, exit, recovery distance and clearance radius for all 38 lines. The second changes the skyline and workshop details. The third measures generator time and memory independently.

```powershell
python -B tests/site/estuary_check.py --verbose
python -B tests/site/estuary_check.py --seed 42
python -B tests/site/estuary_check.py --profile
```

Run the standard site check and point the packed check at the generated file in the isolated build folder. The registered IDs are `Estuary/foundry`, `Estuary/loft`, `Estuary/beacon` and `Estuary/sluice`.

```powershell
python -B tests/site/locations_check.py --map Estuary
python -B tests/site/estuary_check.py
python -B tests/site/delta_check.py --packed "$work\sim-bf\Estuary.site"
```

A counted line has at least 25 m of approach and 25 m of recovery, a constrained section at least 20 m long and a tested clear radius of at least 1 m. Each has a second sweep that must hit a physical obstacle above the line. Overlapping parallel paths within 5 m count once. Reverse passes, supplementary dives and the return lap contribute no extra lines.

The fixed loop comprises four 330 m straights and four 35 m radius quarter turns, about 1,539.9 m in all. The corner centres are (±165, ±165). The checker encloses every bend with overlapping capsules, increasing each chord's radius by its maximum deviation from the arc. Both directions clear a 4.8 m radius. The dive checks start at Y = 158 m, bend through 12 m radius turns and leave at Y = 6.5 m with a 3 m clear radius.

## Combined geometry record · 26 December 2026 UTC

- **38 lines per square kilometre.** Each of nine seeds passed 2,216 sweeps, including six 860 m corridors in both directions. Ground or water contact was tested every metre across the central 104 m of each corridor. Seeds 198604 and 42 also passed the 202 standard site sweeps each.
- **Default seed 198604.** The KFP3 export contains 244,391 vertices, 147,279 triangles, 78,924 solid triangles, 93 loader probes, 11 views and four pads. The 13,513,902-byte file with SHA-256 prefix `15e621caaadecc05` matched the generated metadata and geometry arrays.
- **Batching.** Combining adjacent 64 m cells by material reduced the batch count from 788 to 371. Checks compared the original positions, normals, UVs, colours, rebased indices and collision flags. The grouped vertex and index buffers occupy 13,498,116 bytes.
- **Generator cost.** Median generation time was 416.8 ms over nine local Python runs. A separate allocation trace measured 14,730,069 bytes retained and 23,021,921 bytes peak. These measurements exclude the engine, light bake, renderer and native collision tree.

The [port](Estuary-Port.md) adds 127 equipment placements. Additional checks cover each assembly and keep the approach lanes clear. The distant [coastline](Estuary-Coast.md) begins outside the flight boundary. See [flight contacts](Estuary-Contacts.md) for airborne solver checks and [the scale review](Connected-World.md) for the timed crossings, return trip, memory and loading measurements.
