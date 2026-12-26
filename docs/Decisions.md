# Engineering decisions

## 2026-12-26 UTC · Kiln FPV at Northbank Works

The title and fictional site are working names. The first run uses an estimated 225 mm five-inch build and simulated monitor views. Preserve unobstructed freestyle and restarts. Course records, online features, a regional streaming world and physical headset output are outside this run.

## Host and firmware

The local Unreal 5.8 install and house handoff have useful precedent for packaging and radio input. Unreal's [Lumen and Nanite](https://dev.epicgames.com/documentation/en-us/unreal-engine/introduction-to-rendering-in-unreal-engine-for-unity-developers) would be strong options for landscape detail. There is a licensing obstacle with a direct link to the firmware. The [earlier EULA](https://www.unrealengine.com/eula/unreal) explicitly addresses GPL. The [December 10 terms](https://www.unrealengine.com/eula/unrealengine) sections 6 and 8(a) restrict uses requiring different licensing terms and tie a version to the agreement supplied with it. No assumption that splitting processes resolves this.

[libfpv](https://github.com/hammerill/libfpv#license) 1.13.3 has an optionally MIT client and header. Its complete flight implementation includes GPL firmware. [Godot](https://godotengine.org/license/) has a permissive MIT license. Selected [Godot 4.8 stable](https://godotengine.org/releases/4.8/) with a native C++17 extension, Forward+ and a batched procedural site. A packaged test exercised our real C++ model under a Win64 release template. We can build, test and repackage without opening an editor. The native controller interface avoids interprocess input delay. A renderer performance advantage over Unreal has not been measured. No product distribution or relicensing is implied.

The full libfpv standalone proof and our integration are separate tests. A selected controller owns motor requests. One common physical model allows matched battery and ballast tests with either controller. Betaflight and its external configuration path are virtual only. Native code can integrate sensors and motors at subframe rates. The simulator must clearly indicate the active controller.

## What changes flight

The [catalog](Catalog.md) derives airframe properties from immutable part IDs. The simulator applies mass, centre of gravity, inertia, motor and propeller estimates, pack behaviour and selected optics. Equipment labels alone never identify a USB device. Keep unsupported effects visible to the pilot. A matched test of one motor and propeller cannot establish performance for other combinations. Separate repeatable simulation tests from comparisons with a measured flight.

## How the map teaches a line

Every pad is accessible at the start. Nine demonstrations replay time-stamped stick inputs through a fresh stock controller, with the same contact geometry as free flight. This allows pilots to watch the commands and try the line on their own aircraft without changing its saved tune. Returning to the pad disarmed keeps control transfer predictable, even on a radio with a bound switch. A launch scout shows the approach from above the deck. Flight uses the chosen camera angle.

Each 500 m site stays resident during flight. Seeded scenery, hand-placed structures, light visibility data and swept clearance tests are generated together. Far hills provide context outside the current flight volume. A map selection loads a candidate scene and collision tree while the previous area stays available. This costs temporary memory during the switch and lets the pilot keep flying if the new map fails validation. A connected region will need separate measurements at district joins.

## What gets saved

Use one Windows writer per pilot directory. A separate controller image belongs to each airframe. A text tune import needs a preview and a verified new copy. Live Betaflight App saves edit the selected virtual controller. The simulator never forces an EEPROM save on disconnect because that could commit a half-transmitted layout. Follow [the App completion cue](Virtual-Controller.md#why-the-wait-matters).

## Release and contributions

Keep known working Windows releases in separate local directories and test each candidate with disposable data before promotion. The public repository is for reviewed source, tests, licensed inputs and project documentation. Pilot files, generated worlds, game builds and local recordings stay off GitHub. Integrate contributions through pull requests, leaving the owner in charge of merges.
