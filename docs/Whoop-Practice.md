# Whoops in Free Flight

From the hangar, press **B** for Workbench, then **B** for Aircraft. Pick
**65 mm Whoop** (5) or **75 mm Whoop** (6). The first selection creates a
normal saved aircraft. Selecting it again reopens that build. Existing aircraft
and the global game input choice stay in place.

Press **Esc** to return home, then **M** for the map. Choose **Hearth**,
select any of its four launch pads and press **Enter** for Free Flight.
The same map picker also works with other sites. The regular game controls,
pause, reset and DVR apply. There is no separate room or Y shortcut.

## What the presets simulate

Both use the existing virtual Micro components and controller preset with
separate saved profiles. The K65 and K75 have distinct game frames, camera
angles and visual ducts. The class names describe the intended sizes.
The game uses scaled 140 and 150 mm frames because its current simulation
limits exclude true-size whoops. Expect a larger collision footprint. The
ducts are visual and have no independent contact model. Handling and
controller fidelity at actual whoop scale have not been established.

## Source checks

Run `python3 -B tests/pilot/check.py WORK GODOT` with a scratch directory
outside the checkout and a Godot executable. The synthetic core checks both
presets through the ordinary menus, all four Hearth pads, game input forwarding,
recording startup and profile reload. This test does not run native physics.
Run `python3 -B tests/PackageAudit.py` and `python3 -B tests/whoop/test_package.py`
for the source and simulated pack inventory. Native Windows gameplay and
rendering still need a separate review.
