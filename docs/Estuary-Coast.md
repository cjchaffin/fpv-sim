# Estuary coastline

From the centre of [Estuary](Estuary.md), look northeast past the lighthouse to find the hillside town. The sea wall bends around two ferry piers. Follow the bank east to the cargo cranes, then turn west through Tide Lift for the open water and offshore turbines. The six ships, cranes and turbines on the distant shore are static scenery.

The flight area remains 1 km square. Every triangle added by the [coast generator](../tools/site/estuary_coast.py) stays beyond ±555 m on X or Z. This geometry adds no collision, lights, labels, pads, cameras or probes.

## How the banks fit together

The shoreline follows 576 bearings around the junction. Each bearing samples 25 points from the tidal shelf through the first shoulder, middle ridge and far divide. The ridges drop away at different rates toward the western opening. Broad changes in vertex colour separate vegetation from exposed stone. The same samples supply normals at neighbouring sector edges so the lighting stays continuous around the shore.

The coast uses the existing `rock` and `paint` materials. Sixteen directional sectors group the terrain and tree crowns. A sector only receives a second batch where it has painted structures. The default coast has 48,507 vertices, 55,503 decorative triangles and 24 batches. Its vertex and index arrays occupy 2,994,372 bytes.

## Check the skyline

Run the following commands from the checkout with Python 3.10 or later. The first two build the map with and without the coast in memory. The third compares the entire current map with an existing expanded build in `$stage`.

```powershell
python -B tests/site/estuary_coast_check.py
python -B tests/site/estuary_coast_check.py --seed 42
python -B tests/site/estuary_check.py --packed "$stage\Estuary.site"
```

The [coast checker](../tests/site/estuary_coast_check.py) verifies the mesh, repeated seed, western opening, terrain depth and memory budget. It requires all three vertices of each triangle to lie beyond the same side of the protected square. It also compares the original batches, new batches, metadata and ordered collision geometry before and after integration.

To compare a scenery revision with an earlier export, use `--previous` only when the seed, bridges, quays and physical equipment match. The comparison reads the metadata and the ordered material and position data of each solid triangle. Decorative vertices may move without affecting this check.

```powershell
python -B tests/site/estuary_coast_check.py --previous "$previous\Estuary.site"
```

## Verification record · 26 December 2026 UTC

Two snapshots separate the coastline change from the additional equipment on the four playable quays. The values below use seed 198604 and SHA-256 prefixes.

| Measurement | Isolated coast on original quays | Combined port snapshot |
| --- | ---: | ---: |
| Estuary.site | `f0867844df57ca3c` | `15e621caaadecc05` |
| File bytes | 9,838,546 | 13,513,902 |
| Batches | 345 | 371 |
| Vertices | 175,575 | 244,391 |
| Triangles | 116,307 | 147,279 |
| Solid triangles | 51,932 | 78,924 |
| Ordered solid digest | `72d54a879b211a38` | `489363c489ce728d` |

- The isolated version retained the original `647135aabd1b4729` site's metadata and all 51,932 solid triangles. Replacing its rock clusters and distant boats reduced the total from 523 batches to 345. The Python generator took a median 354 ms over nine runs. A separate allocation trace peaked at 15,892,617 bytes.
- The combined version used light field `cb39150817715bd0`. With the coast disabled, the same quays and equipment still produced 78,924 solid triangles and the same ordered solid digest. Four pads, 11 views and 93 probes were identical in both runs.
- Both snapshots passed 2,216 route sweeps and 202 standard location sweeps each on seeds 198604 and 42. Twelve seeds passed the isolated coast checks. The nearest new face was about 588.1 m from the origin along a common horizontal axis.
- The clear, cloudy and dusk captures show the built-up bank behind the lighthouse and separate ridges. The west-facing clear view shows open water past Tide Lift. These checks cover selected still views. The distant trees use simplified crowns, and the turbines have fixed blades.
