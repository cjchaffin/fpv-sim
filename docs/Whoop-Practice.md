# Whoops in Free Flight

From the hangar, press **B** for Workbench, then **B** for Aircraft. Pick
**65 mm Whoop** (5) or **75 mm Whoop** (6). The first selection creates a
normal saved aircraft. Selecting it again reopens that build. Existing aircraft
and the global game input choice stay in place.

Press **Esc** to return home, then **M** for the map. Choose **Hearth House**.
From Northbank Works, **Shift+Tab** takes you there. Use **↑** or **↓**
to choose one of the four pads and press **Enter** for Free Flight.
The same map picker also works with other sites. The regular game controls,
pause, reset and DVR apply. There is no separate room or Y shortcut.

## What the presets simulate

The K65 and K75 use 65 and 75 mm diagonal hub spacing in the game world.
The camera, rendered parts, pad support checks and collision shapes use
the same scale. Each guard has a spherical contact shape matching the
outer lip radius, so the hollow center is solid for collision purposes.

Both presets still use the virtual Micro model for handling, mass, inertia,
component estimates and controller settings. The model uses 140 and 150 mm
reference assemblies internally. Game dimensions are derived from the
saved frame ID on load. No profile migration is required. These estimates
do not establish true whoop dynamics or controller fidelity.

The native game library must be rebuilt with these scripts for the collision
shapes to match. Keep the existing Windows trial intact.

## Source checks

Run `python3 -B tests/pilot/check.py WORK GODOT` with a scratch directory
outside the checkout and a Godot executable. The synthetic core checks both
presets through the ordinary menus, all four Hearth pads, game input forwarding,
recording startup and profile reload. This test does not run native physics.
Run `python3 -B tests/PackageAudit.py` and `python3 -B tests/whoop/test_package.py`
for the source and simulated pack inventory. Native Windows gameplay and
rendering still need a separate review.
