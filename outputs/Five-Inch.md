# Five-inch FPV simulator

## CJ's direction · December 25, 2026

Personal use, possibly shared with close friends. No commercial or public release planned. Start with five-inch quads and expand later. Aim for full Betaflight configuration where feasible, a parts catalog and a pilot view that follows the selected analog or digital equipment. The long-term goal is to recreate a real build down to individual parts and get credible performance from those choices.

## Freestyle and exploration

CJ primarily flies freestyle. The draw of Liftoff is building a quad, exploring and discovering lines. TRYP FPV stands out for its graphics and the size of its environments. Design for a pilot who chooses where to go and what to try next.

**CJ's world direction** — One connected fictional region, starting with an abandoned industrial complex. Expand toward city, suburbs, countryside and mountains. Preserve open space for handling tests. Leave gates, timers and compulsory routes out of the first free flight.

**Proposed scale, pending benchmarks** — First build out a 500 × 500 m industrial site around a flyable turbine hall, pipe racks and silos. Keep a 2 × 2 km district in mind for expansion. Aim for a 4 × 4 km region before deciding whether 8 × 8 km adds enough variety to justify the work. Sizes are design targets, not measured capacity.

**Generation approach** — Generate terrain, vegetation, street and rail layouts, building shells and repeated structural pieces from stable seeds. Save the result and preserve local edits across regeneration. Codex designs the signature lines, sightlines and connections, reserves clear flight corridors, and checks collisions. Start with a repeatable blockout. Test full-speed approaches, abrupt reversals and resets across streaming boundaries before expanding. CJ judges line variety and feel.

**Playtest** — Can CJ spot an interesting gap, connect it to a second feature and find a different way back without prompts? Ask which line CJ wanted to fly again and where the scenery looked flyable but was blocked. Use those answers to guide expansion into a larger environment.

## Pilot feedback and handling references

CJ has flown Liftoff, TRYP FPV, VelociDrone, Uncrashed and DRL. Liftoff is the closest reference for the overall simulator CJ wants. TRYP FPV is another favorite. The physics feel broadly similar across these sims. CJ sometimes notices floatiness in simulators and in real flight, and suspects accurate weight matters. Preserve believable momentum. Use CJ's real quad to judge the result.

**Proposed test** — Weigh the complete flight setup including the battery. Compare an identical simulated throttle chop, coast and catch with and without a known payload at the center of mass. Hold battery, tune, props, camera, initial speed and attitude fixed. Record height lost before the catch, forward distance and time to arrest the descent. Then replay the same trajectory at different fields of view to isolate perceived speed. Ask CJ which phase feels off before tuning. A real battery swap changes both mass and available power, so test it separately.

## Recommended first proof · awaiting a separate build chat

Pick one actual quad. Use the Tango 2 in Acro in an open field with a few scale references and instant reset. Preserve the house project unchanged. Test [libfpv](https://github.com/hammerill/libfpv) standalone before committing to a renderer. Its documented capabilities have not been tested locally. Compare a GPL-compatible engine path such as [Godot](https://godotengine.org/license/) with the existing Unreal approach. Avoid direct GPL integration in Unreal under [Epic's terms](https://www.unrealengine.com/en-US/eula/unreal/).

1. Connect Betaflight Configurator to a virtual controller only. Record firmware version and import supported settings from a copy of the real configuration. Report ignored, translated and hardware-only settings. Never write to the real aircraft.
2. Verify axis direction, ranges, arm switch and rate profiles. Change a rate, measure the requested rotation, restart and verify persistence.
3. Move a live voltage indicator in Configurator and verify its position, warning and persistence in each supported [OSD canvas](https://betaflight.com/docs/development/API/DisplayPort). Keep video degradation and goggle optics separate from overlay layout.
4. Match the first aircraft's mass, geometry, motors, props, battery and camera angle. Compare hover, punch-out, roll reversal and dive recovery with real footage and Blackbox data where available. Reserve another maneuver for validation. CJ judges feel.
5. Swap one known battery. Compare sag, acceleration and flight time with the real change. Expand the catalog once parts produce credible differences.

## Catalog design

Track each value as measured, manufacturer-specified, estimated or unknown. Record compatibility and placement. Frame and component placement affect mass distribution. Motor, prop, ESC and battery combinations determine available thrust and response. Camera, VTX, goggles and radio affect framing, latency, signal presentation and inputs. Include receiver, antennas, mounts and payloads in the build. Distinguish simulated equipment profiles from physical headset support.

## Open decisions

Choose the first five-inch reference and video system. Determine its firmware version, available logs and exact parts before promising configuration parity. Decide whether the first build needs physical goggle output or a monitor representation. No engine or library has been selected.
