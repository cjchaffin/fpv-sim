# Violet City

Open **Maps** with **M** from the hangar. Select **Violet City** across the top. Press **1** to watch [Prism pass](../game/lines/Approach.gd) or **2** for [Neon chute](../game/lines/VioletDive.gd). For free flight, pick a pin with the arrow keys and press **Enter**.

The map covers 500 × 500 m. The segmented sun marks the north end of the main avenue. The skyrail crosses east to west 12 m above the street. Use the train to find the night market on the west side and the two tall spires to find the dive on the east side.

| Pad | Heading | Height above street | First move |
| --- | --- | ---: | --- |
| 01 · Prism Walk | North | 0 m | Follow the double stripe through the cyan, violet and pink folds. |
| 02 · Spire roof | East | 112 m | Lift above the cyan roof and move out over the shaft before rolling in. |
| 03 · Night market | East | 0 m | Fly beneath the pink sign. Hold about 2.7 m to pass below the lanterns. |
| 04 · Orbit deck | North | 22 m | Gain about 7.5 m to centre the violet ring. Look through it for the cyan one. |

## Two guided lines

**Prism pass.** Stay low through the folds and beneath the rail. Aim through the amber sunburst, then under the north arch. For a second pass, try a loop around the arch. Fly through at about 6.5 m, pull up on the far side, come back over the sign at about 22.5 m and drop back onto the avenue.

**Neon chute.** The bright V marks point down the shaft. Recover facing south, with cyan on your right and pink on your left. Fly under the cyan bridge, then under the rail. The openings beneath them are 13 m and 12 m high. Pass the cyan, pink and amber fins in that order. Each leaves 13 m between its feet and 13.5 m below its crossbar. Past amber, the avenue opens into a 34 m wide space to turn back toward the towers.

## Three ways off the main lines

- **Market to station.** Count five lantern rows from the west entrance. Turn left between the SIX and JUNIPER signs just after row five. This narrow cross aisle leads north under the train toward Orbit deck. For a return above the lanterns, climb inside the market after passing the entrance sign and descend before the far sign.
- **Orbit well.** From above the observatory, drop through the horizontal cyan rim midway between the two upper rings. Level out around 11.4 m facing east or west. The lower amber rings line up with passages under the side galleries.
- **Spire transfer.** At 36 m above the street, both spires have an open floor. Fly east across the shaft through the middle of the two column rows. Stay level until clear of the second tower.

## Geometry checks

Run these from the checkout with Python 3.10 or newer. The [generator](../tools/site/violet.py) and [route checks](../tests/site/violet_check.py) operate in memory. They need no game installation or pilot profile.

```powershell
python -B tests/site/locations_check.py --map Violet
python -B tests/site/violet_check.py
python -B tests/site/violet_check.py --seed 42
```

The first check repeats generation and sweeps the embedded probes and pad centres both ways. The second checks face normals, duplicate triangles, four clear volumes, launch envelopes, the first 12 m of seven camera sightlines, the three fin colours and the bridge, rail and fin clearances. It also tests four continuous paths. Each chord's test radius increases by the maximum distance from the chord to its arc.

| Geometric path | Turn radius | Clear sphere radius |
| --- | ---: | ---: |
| Dive south under the bridge and out through the fins | 12 m | 4.5 m |
| Drop through Orbit and exit east | 7 m | 3.5 m |
| Turn north through the market cross aisle | 4 m | 1.2 m |
| Loop the north arch | 8 m | 4.5 m |

The default seed `198604` produced 81,472 triangles, including 55,048 solid triangles. The route check passed 428 sweeps across both directions per seed on 26 December 2026 UTC, including the default and `42`. These paths describe available space. The [guided dive](VioletDive.md) and [contact report](Route-Contacts.md) cover the actual simulator flights.
