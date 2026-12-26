# Kiln FPV · game design

**Find a line, change the quad, fly it again.** A pilot should be able to recognize a gap from the ground, scout a recovery, and decide whether to dive, loop or leave it for another build. Northbank Works is a fictional abandoned industrial site. Its eleven launch pads share one continuous district.

## First flight

Start on the Turbine apron with the stock K5. The hangar shows aircraft, battery, actual input source and active controller. The sample aircraft is an estimated 670 g five-inch 6S quad with 25° of camera tilt. Free flight has no score, gates to clear in order, countdown or forced tutorial.

- **Open space.** On pad 05, hold a shallow forward angle and catch a descent above the painted road. A pilot can check throttle response before taking on a roof or pipe rack.
- **A clear line.** On pad 01, pass under the overhead crane and stay low through the rack. Pull up after the last pipe. The roof and loading yard lead back to the same approach.
- **A commitment.** On pad 09, align above the painted rim. Steer between the racks and arrest the dive before reaching the basin. Use the exit between the piers.
- **A linked sequence.** On pad 11, enter D02, climb through the broken upper window above D05 and roll across the yard. Return through the open trailer into D03.

The [field guide](Northbank.md) covers every pad. The scout camera helps choose a landmark. The flight camera is lower and follows the aircraft’s actual tilt. The map draws the forward cone at the launch position even when a nearby pin is offset for readability.

### Learn a line on the sticks

Fifteen optional demonstrations use the real simulation with a temporary stock aircraft. The pilot sees stick positions, timing, speed, firmware display and short cues. Pause to inspect an exit or slow to half speed. Enter puts the pilot's own aircraft on that route's starting pad with a new pack and motors disarmed. A heavier build or a different tune may need an earlier catch.

Guides start with a clear signal so that a wall between the start and the aircraft cannot hide the next gap. Press **B** to see the simulated breakup. Returning to the map or starting a personal flight restores the pilot’s signal preference.

At [Tideway, Red Mesa and Meridian](Locations.md), a northbound first pass teaches a feature before a second line adds a maneuver. Follow the crane portals before looping a jib on the ship. Try the railway underpass before diving the rock chimney. Line up the rings in open space before trying them in the opposite direction after the tower dive. In Violet City, a low run through the avenue introduces the fins used in the roof dive. In Estuary, a short sprint and a two-way pass revisit the bridges from the first lap. The fourth line takes the same yellow hoops at speed between the shipyard and the race pier. The six locations load separately. A change of map keeps the aircraft, component choices and controls.

### Recover quickly

A reset returns to the current pad. Focus loss, a lost receiver and a pause freeze flight. Resume after a deliberate safe arm. If a selected transmitter is missing, visit Radio or explicitly choose keyboard. The edge cue advances with closing speed. Crossing a boundary resets the aircraft without a hidden wall.

## Building an aircraft

The Workbench assembles a five-inch build from [sixteen categories](Catalog.md). A duplicate gives the pilot an independent aircraft and controller image. The model can be orbited and recoloured. Compare shows component and estimated physical differences against another build or a factory reference.

A useful first experiment is to duplicate the K5 and fit the 1550 mAh pack. Compare the 710 g and 670 g builds in a descent catch. A second experiment with centred ballast separates added weight from the battery's electrical response. [Handling tests](Validation.md) explain why the initial velocity matters when comparing coast distance.

Show physical context for choices. On-aircraft parts can change mass, centre of gravity, inertia, drag, current or rotor behaviour. Off-aircraft devices influence view and optional timing. The **Radio model** in the Workbench describes equipment. The **Radio** page determines which physical input is actually used. A descriptive part name does not certify hardware equivalence.

## Controller and video

The default virtual Betaflight profile belongs to the selected aircraft. The independent Kiln Acro controller has its own saved rates. Camera-specific optics are remembered. A switch between analog and HD selects compatible camera, VTX and goggles. Analog and HD position banks preserve separate OSD layouts.

Use direct rate edits for small changes, the [preview and copy flow](Import.md) for supported settings from a text export, and the optional [local App](Virtual-Controller.md) for direct changes. An App save changes the currently selected virtual controller. Duplicate before an experiment.

The analog view uses a 4∶3 image, bandwidth loss, noise and line distortion. HD uses a 16∶9 image and block breakup. Signal degradation is visual. Optional latency and lens distortion have separate controls. The intended comparison is a familiar monitor view, with no claim to reproduce a specific headset or RF link.

## Design tests

| Pilot question | Evidence needed |
| --- | --- |
| Can I get through that opening? | Intentional clear and blocked sweeps, matched visible geometry, a banked route and a moving view. |
| Can I keep the same tune on two builds? | Compare independent controller files, edit the copy, restart and inspect the original. |
| Did that part make a difference? | Controlled stock, ballast and battery trials, including equal starting speeds. |
| Will a new setting survive a crash? | Exercise failed storage, previous-generation recovery and a subsequent clean restart. |
| Does it feel like my quad? | Pilot feedback and a held-out real maneuver with matched mass, commands, camera angle and battery state. This remains open. |

## Direction after Northbank

The [version roadmap](Roadmap.md) schedules flight realism, visuals and customization before connecting the first 1 × 1 km area. Expand the region incrementally after profiling line density, memory, collision availability and frame times on both sides of a join. DVR, saved spots, rewind and ghosts follow the connected-world work. Timed challenges and custom airframes outside the five-inch class remain future decisions.
