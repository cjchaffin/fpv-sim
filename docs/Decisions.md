# Engineering decisions

## 2026-12-26 UTC · Kiln FPV at Northbank Works

The title and fictional site are working names. The first run uses an estimated 225 mm five-inch build and simulated monitor views. Preserve unobstructed freestyle and restarts. Course records, online features, a regional streaming world and physical headset output are outside this run.

## Host and firmware

The local Unreal 5.8 install and house handoff have useful precedent for packaging and radio input. Unreal's [Lumen and Nanite](https://dev.epicgames.com/documentation/en-us/unreal-engine/introduction-to-rendering-in-unreal-engine-for-unity-developers) would be strong options for landscape detail. There is a licensing obstacle with a direct link to the firmware. The [earlier EULA](https://www.unrealengine.com/eula/unreal) explicitly addresses GPL. The [December 10 terms](https://www.unrealengine.com/eula/unrealengine) sections 6 and 8(a) restrict uses requiring different licensing terms and tie a version to the agreement supplied with it. No assumption that splitting processes resolves this.

[libfpv](https://github.com/hammerill/libfpv#license) 1.13.3 has an optionally MIT client and header. Its complete flight implementation includes GPL firmware. [Godot](https://godotengine.org/license/) has a permissive MIT license. Selected [Godot 4.8 stable](https://godotengine.org/releases/4.8/) with a native C++17 extension, Forward+ and a batched procedural site. A packaged test exercised our real C++ model under a Win64 release template. We can build, test and repackage without opening an editor. The native controller interface avoids interprocess input delay. A renderer performance advantage over Unreal has not been measured. No product distribution or relicensing is implied.

The full libfpv standalone proof and our integration are separate tests. A selected controller owns motor requests. One common physical model allows matched battery and ballast tests with either controller. Betaflight and its external configuration path are virtual only. Native code can integrate sensors and motors at subframe rates. The simulator must clearly indicate the active controller.
