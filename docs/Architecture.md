# Kiln FPV · technical design

## Ownership and units

There is one evolving six-degree-of-freedom state. The renderer samples it. No visual physics body integrates it again. Sample input with monotonic timestamps. Quantize a held input to successive 1 ms ticks. Retain fractional time between frames and count discarded ticks on a hitch. Reset clears the accumulator, controller state, velocities, battery, contacts, audio and presentation history.

Coordinates are SI, right-handed. At zero attitude the nose points along −Z, up is +Y and right is +X. A local-to-world quaternion is stored as w,x,y,z in flight code and x,y,z,w at the engine boundary. Attitude is independent of camera uptilt. Stick roll, pitch and yaw range from −1 to +1. Positive means bank right, nose down, turn right. Throttle is 0 to 1. Pilot-axis rates are in deg/s. Body angular velocity is in rad/s. Motor order is rear right, front right, rear left, front left.

The receiver adapter produces calibrated channels once. Safety takes precedence over any saved mode. Loss, focus changes and input changes require deliberate recovery. The controller reads channels and sensor feedback, computes four motor drives and never writes directly to the pose. Host motion uses rigid-body integration and resolves swept contacts before the next sensor sample. Collision comes from the same local geometry as the visible world. Any non-solid detail must be intentional.

## Stable identities

Use immutable IDs for site, pad, component, airframe and controller profile. Pilot labels are editable. Each airframe references its own configuration and camera. External configuration is data only. Settings copied from a real quad must go through a whitelist and preview, with no physical device access. Save separate analog and HD layouts and separate radio calibration. Keep world seed and component values distinct from measured evidence.

## Where a flight happens

```text
Windows joystick or keys → calibrated sample → arming interlock
                                                  ↓
          virtual Betaflight or Acro ← sensors ← state
                       ↓                           ↑
                 four drives → motor, pack, rigid body, contact
                                                   ↓
                            pose history → camera → lens and signal
                            firmware OSD → grid   → monitor
                            rotor state  → stereo → audio generator
```

[Main.gd](../game/Main.gd) owns scene transitions and the monotonic host clock. [KilnCore](../src/Kiln.cpp) owns the receiver, arming interlock, airframe, collision tree, history and rotor audio. Godot calls it on the scene thread. One active aircraft owns the firmware context. The loopback transport has its own service thread. Godot objects and aircraft motion stay on the simulation side of that boundary.

1. The pilot selects a saved aircraft. [Catalog.gd](../game/catalog/Catalog.gd) derives mass, inertia, rotor geometry, pack, drag, optics and equipment delay. The host configures the model, opens the selected controller, resets at the pad and refreshes the preview. Missing previously saved controller files block that Betaflight launch until the pilot chooses recovery or the independent controller.
2. During free flight, the receiver or keyboard supplies one sample per rendered frame. The interlock requires low throttle and centred axes for 200 ms followed by a deliberate arm edge. If bound, the switch must first be observed off. F can always disarm. Receiver loss and window focus loss freeze the session. Resuming an armed aircraft holds its pose and sound until the pilot rearms.
3. A double-precision accumulator carries fractional milliseconds. A call runs at most 100 physics steps. Excess ticks are counted, and a free-flight frame interruption over 250 ms pauses the normal game. A perfect 1 kHz integration does not imply 1 kHz USB input. For a schedule comparison, separate a timestamped input trace from sampled and held commands. See [validation](Validation.md).
4. Inside a step, [Firmware.inc](../src/Firmware.inc) submits gyro, specific force, attitude, position, velocity, rotor speeds, voltage, current and consumption. Firmware supplies setpoints, four motor requests and arm state. An error or failsafe inhibits drive. The alternate Acro path computes its own request. Both paths advance the same [flight model](../src/flight/Flight.hpp). The contact solver corrects velocity and position before the next sample.
5. [FlightHistory.hpp](../src/FlightHistory.hpp) stores up to 127 ms of pose and command delay. The delay option starts off. It can delay commands and displayed poses independently. Disarm is immediate, and interruption clears queued commands. Camera tilt rotates the view about the aircraft's right axis. Neither tilt nor optical distortion changes the attitude read by the controller.

## Presentation

The deck is a Godot canvas. It rebuilds click targets during draw and clears stale ones on navigation. The home aircraft is a separate model viewport. Launch map and scout cameras refresh on demand. The map renders the actual works from above. Its scout view is deliberately raised and has a shallower pitch than the flight camera.

[LiveFeed.gd](../game/video/LiveFeed.gd) masks the display to a 16∶9 HD or 4∶3 analog sensor. Projection compensates for the mask and optional lens overscan. A 20 Hz distance and obstruction estimate from the pilot's launch position drives visual degradation. The link estimate never commands motors. The native controller supplies the OSD pixels. Analog glyphs share the line displacement and dropout treatment. The simulator's stick diagrams, guide and perimeter prompts are a separate overlay.

[Sound.hpp](../src/Sound.hpp) synthesizes stereo audio from the motor and contact state. The free-flight mixer refills from the latest state. Captured footage reads 48 samples per 1 ms physics step, then renders the next frame at the rounded 60 fps timestamp. Both use 48 kHz source audio. See [timing limits and tests](Audio.md).

## Flight demonstrations

[FlightDemo.gd](../game/FlightDemo.gd) switches to a stock K5 and a temporary virtual controller. The viewer uses the same controls, motor model and world geometry as the pilot. [StickTape.gd](../game/lines/StickTape.gd) splits a frame at each command edge. Tab changes the rate of simulated time, and Space pauses it. Leaving restores the selected aircraft, controller and global preferences. Enter selects the demonstration's starting pad and requests a fresh, disarmed launch. A lost receiver still requires pilot intervention.

## World contract

[generate.py](../tools/site/generate.py) constructs a district in metres from seed 198604 by default. Place authored structures and flight corridors first, cover details and vegetation last. The scene loads as one resident district. Camera visibility and shadow ranges never unload collision.

[Locations](../tools/site/locations.py) generates Tideway, Mesa and Meridian in the same format. Each area has a separate KFP3 file and light volume. The shared settings keep a launch ID. Unprefixed IDs belong to Northbank. New IDs start with a location key and a slash, for example `Mesa/chimney`. Fixed keys select packaged assets. A saved value never supplies a file path.

When the pilot changes maps, [World.gd](../game/site/World.gd) calls `begin_site` and assembles a separate scene and pending native collision tree. `probe_site` checks the new tree while ordinary sweeps still see the original one. A complete read, positive solid count, valid pads and successful probes let `finish_site` install the pending tree. Only then does the UI replace the old scene. A failed read drops the pending tree. A later failure saving the pad leaves the new map usable for the current session. See [switching tests](../tests/site/switching.py).

| Asset | Producer and reader | Meaning |
| --- | --- | --- |
| `Northbank.site` | [Generator](../tools/site/generate.py) → [World.gd](../game/site/World.gd) | KFP3 header, length-prefixed UTF-8 metadata, material batches, position, normal, UV, colour and index arrays. Metadata includes pads, cameras and expected sweep results. |
| `Northbank-ground.site` | [Grounds](../tools/site/grounds.py) → ground material | Road, slab, yard and local weathering masks in world coordinates. |
| `Northbank-canopy.png` | [Vegetation](../tools/site/botany.py) → canopy shader | A generated RGBA atlas of branch and plant cutouts. |
| `Northbank-light.site` | [Skylight.cpp](../tools/site/Skylight.cpp) → site materials | Ground contact and sky visibility sampled around the buildings. |

Each batch begins with its solid triangles. The same vertex positions feed the rendered mesh and [collision tree](../src/world/Collision.hpp). Decorative geometry follows the solid prefix. The solver sweeps a centre proxy and four moving rotor proxies against triangles. It resolves impacts and friction, including off-centre torque. A static sphere test is useful for geometry. A connected, banked pass also needs a controller replay. See [scenery authoring](Scenery.md) and [routes](Northbank.md).

## Storage and controller sessions

[Profiles.gd](../game/Profiles.gd) stores up to 32 aircraft in `user://hangar-v1.json` and rotates a verified prior generation into a backup. Each aircraft has its own directory under `user://aircraft` with a 32,768-byte controller image and separate HD and analog layout files as applicable. The [writer lock](ProfileLock.md) is per profile. A newer save schema leaves the session in temporary Acro mode. Close earlier installations before starting another version.

Before rotating a valid primary, the writer checks the staged JSON and verifies a copy of the primary by digest. An existing backup is held under a unique rollback name until the primary replacement succeeds. If Windows denies that replacement the writer restores the held backup, or removes the newly created backup when none existed. A failed rollback disables further writes in the session. Repeated saves preserve a distinct valid backup. Restore preserves a damaged backup separately, so the next save can repair it. These cases have [Win64 regression tests](../tests/profiles/Upgrade.gd). They do not guarantee completion across a power cut.

Duplication and [text import](Import.md) use a provisional aircraft. The host verifies copied files, opens the candidate controller and commits the hangar only after the requested operation succeeds. On failure it reopens the original. Unknown or changed files are left alone. The optional [Betaflight App](Companion.md) edits the active controller directly. It uses a pinned local ZIP and two IPv4 loopback services. It does not pass through the import allowlist. Read the [virtual controller guide](Virtual-Controller.md) before testing.

## Build and evidence

[bootstrap.py](../tools/bootstrap.py) prepares pinned dependencies outside the repository. [build.py](../tools/build.py) assembles a clean export from source and generated files, embeds the companion digest and writes a sidecar inventory. [PackageAudit.py](../tests/PackageAudit.py) verifies the inventory, resource checksums, artwork and notices. [release.py](../tools/release.py) promotes into a new version directory with a flight card and checksums. Never substitute a DLL from another build.

Use [the Windows build guide](Building.md) to reproduce a package. [run.py](../tools/run.py) redirects the pilot directory for tests. Use a fresh test identity per case except for deliberate restart checks. Never run QA modes against real pilot data. Keep raw captures, traces and dependencies in the local work folder.
