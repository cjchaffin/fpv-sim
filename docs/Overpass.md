# Overpass

A fictional freight court built around two cuts in a parking deck. Watch for
the shafts of daylight under the roof. Each one marks a way to change levels
without going around the building.

## Try a line

- **South apron · Easy.** Follow the white lane under the name board.
  The middle aisle stays open all the way through. Turn either way in the
  daylight before the numbered shutters. The return lane passes under the
  two blue links. The wide south lot gives you room to start again.
- **Twin wells · Easy to intermediate.** Follow the turquoise dots across
  the roof, turn around 01, cross the middle again and reverse the turn
  around 02. Take a wider loop outside the edge if you miss the crossover.
  For a variation, drop through either 8 × 10 m well and leave along the
  upper half of the red aisle.
- **Amber bend · Intermediate.** Follow the dashes out from under the deck.
  The 8 m wide curve rises 6 m through half a turn. Level off at the parking
  stripes and carry on straight into open air, or turn onto a blue link and
  climb above the teeth of the loading canopy.
- **East slot · Technical.** Line up the illuminated corners of all three
  red arches. Stay below the chamfers, then keep low through the opening
  underneath the bend. To skip the arches, climb over the red headers
  between the pillars and turn out through a light well before the bend.

These are free-flight suggestions. No recorded demo is included.

## Check the geometry

Run `python -B tests/site/overpass_check.py` from the repository root.
It checks seeds 198604 and 42 twice each, including the three ramp tracks,
the full figure-eight, low passes, deliberate clips and launch supports.
It also works before registration. Once registered, run
`python -B tests/site/locations_check.py --map Overpass` and repeat with
`--seed 42` to include the shared pin and metadata checks.

All structures and markings are original procedural geometry in
[overpass.py](../tools/site/overpass.py) using Kiln's existing materials.
The seed varies perimeter depots, freight colors and crate stacks. Pad and
route positions are fixed. Swept spheres check the sampled paths. Lighting,
camera readability and handling still need review in the playable build.
