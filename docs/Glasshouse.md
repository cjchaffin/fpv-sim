# Glasshouse

A fictional winter garden for free flight. Look for the jade barrel vault between
the coral ribs to the west and the gold flower sculpture to the east. Most of
the architecture fits inside 160 × 144 m. The lawns separate the last rows of
planters from the tree belt. Frosted roof panels and high windows are solid.
The slots between shades and the open ends of the vault are real openings.

## Lines to try

- **Citrus court · easy.** Start north along the gold dashes at about 3 m.
  After the third arch, round the corner to the right beneath the shades.
  Keep the tall tree and its six gold petals on your right all the way back.
  The long sides have open ends if you miss a turn.
- **Orchid walk · intermediate.** Enter the coral tunnel from the south.
  Pass left of the first planted column, then right, left and right. Each turn
  has 24 m to develop. Hold one outside lane to simplify it, or turn left
  beyond the last rib and come back under the lower jade nursery hoops.
- **Lantern deck · technical.** From the 26 m lookout, face south and climb
  above the white ridge. Centre the three gold squares and descend through
  their 5.46 m opening. As the last rim passes, level out toward the south
  lawn under the jade bridge. The centre aisle stays clear to the far apron.
  If the rims don't line up, carry on over the roof and circle back.
- **Palm house · rehearsal.** Start at the recovery end. Follow the low
  aisle north under both bridges, then rise behind the lookout. For a side
  transfer, pass below the clerestory between the balcony and the floor.

## Checks

Run `python -B tests/site/glasshouse_check.py` from the repository root.
The checker registers Glasshouse in memory if needed. It rebuilds seeds
198604 and 42, compares the mesh and metadata, then checks both directions
through the authored lines, pad lifts and supports, rounded turns, outside
lanes and skylight edges. After registration, also run
`python -B tests/site/locations_check.py --map Glasshouse`.

The architecture is original procedural geometry. The seed varies the
project's existing botany, using the shared canopy atlas and site materials.
The chart uses the standard 500 m span. The four tips are free-flight prompts.
Sweeps test geometry only. Check sightlines, shading and recovery turns in
the integrated game before release.
