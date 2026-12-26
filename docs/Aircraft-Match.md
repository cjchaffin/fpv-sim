# Match a five-inch aircraft

Open **Workbench → Match** or press **B** then **M** in the hangar. The [Workbench guide](Aircraft-Matching.md) explains the draft, the reset buttons and what happens after a parts change. **Controller → Battery** edits the same pack values.

Choose the closest [parts](Catalog.md) first. Duplicate the aircraft to keep a baseline with the same tune. On the copy, enter only values you want to change. An unset field uses the catalog value or a full pack. All three inputs are per aircraft.

| Input | Whole-number range | What it represents | Stock K5 |
| --- | ---: | --- | ---: |
| All-up weight | 250–1,800 g | Total flying mass including the battery, straps and anything mounted on the aircraft | 670 g |
| Pack resistance | 3–100 mΩ | Effective resistance of the whole pack including leads | 24 mΩ |
| Starting charge | 10–100% | Fraction of nominal capacity available at reset | 100% |

These limits describe the simulator's inputs. The game treats entered values as pilot estimates. It cannot verify the equipment, measurement method or conditions. Leave the resistance field unset if you only know a single cell's reading. The generic 1550 mAh pack keeps its estimated 19.5 mΩ until you set a whole-number value.

## Compare one change

Try 730 g on a copy of the stock K5 and leave both battery fields unset. Use the same pad, controller, rates, camera, wind and stick commands. Compare the motor demand at hover, then the height lost after a throttle cut and recovery. The keyboard's automatic hover can mask differences. For a controlled comparison, use the same scripted inputs and check the starting speed and attitude. Repeat on a fresh reset with the original aircraft.

To test voltage sag, restore the catalog mass and change only pack resistance. Compare voltage at the same current and starting charge. To test a partial pack, leave resistance at its catalog value and set starting charge to 65%. On a 1300 mAh pack, the model starts with 845 mAh available. A reset repeats that starting condition. These examples use synthetic values. [Trace comparison](Trace-Comparison.md) explains how to compare a separate maneuver with local observations.

## How the model uses the settings

[Match.gd](../game/aircraft/Match.gd) builds a fresh [catalog specification](../game/catalog/Catalog.gd) and applies the selected fields before [host configuration](../src/Kiln.cpp).

- **Mass** replaces the total. The selected parts still determine geometry, center of mass, rotor inertia and drag. The model assumes unchanged mass distribution and multiplies all three body moments by the ratio of entered mass to assembled mass. Each stays within 0.0002–0.025 kg·m². For the 730 g example, this factor is about 1.09. Diagnostic point ballast in the catalog has a different purpose. It adds mass at the center while leaving body moments unchanged.
- **Resistance** converts milliohms to ohms. The [battery model](../src/flight/Flight.hpp) includes charge-dependent losses and a slower voltage response to load. A single resistance setting cannot reproduce all temperatures, aging and cell imbalances.
- **Charge** converts a percentage into a fraction. It sets the initial state of charge without changing nominal capacity, battery mass or cell count.

## Save behavior and reproduction

[Profiles.gd](../game/Profiles.gd) stores only the selected `grams`, `milliohm` and `charge` integers in the aircraft's optional `match_data` object. Unknown fields and invalid values are ignored individually. Duplicating an aircraft copies its inputs independently. Clearing the last field removes this object on disk. An unchanged 0.4.3 hangar needs no new field, so a no-op save preserves its distinct backup. Older versions may discard these new inputs if they rewrite a shared hangar.

On Windows, set `$work` to the absolute external work folder containing the project's portable Godot 4.8 binaries. Run the [standalone fixture](../tests/profiles/matching.py) from the checkout.

```powershell
python -B tests/profiles/matching.py $work
```

The runner launches two headless processes in one new isolated project. It copies only the profile, match, catalog and [test](../tests/profiles/Matching.gd) scripts. The first pass checks assembly, units, invalid fields, backup retention and copy isolation. The second reopens the saved aircraft, exercises a blocked copy and recovers from a truncated primary. These checks exercise calculations and persistence. They do not evaluate the rendered interface, virtual firmware or real flight response.
