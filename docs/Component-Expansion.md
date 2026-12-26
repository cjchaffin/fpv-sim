# 0.7 component catalog

Kiln adds **21 original estimates** to the [original 47 options](Catalog.md). All 16 slot names, existing part IDs, the v1 selection format and the factory K5 stay in place. The added entries have an empty source URL and an empty list of manufacturer fields. Their model values describe fictional equipment. They provide no hardware ratings, measurements or setup advice.

## Try a build on a copy

Start with the factory K5 and duplicate it in Workbench. Apply the parts below from left to right. Keep the original tune, full charge and default motor cap for comparison. Parts omitted from the list keep the factory choice. The two Dash examples use 20 mm stack spacing.

| Example | Selections | Mass | Avionics | Video delay option | Hover command |
| --- | --- | ---: | ---: | ---: | ---: |
| Factory K5 | Original 225 mm frame and 6S pack | 670 g | 8.00 W | 28 ms | 21.43% |
| Dash HD | Dash X 212, F7 mini, 45 A mini, 2550 KV, 5.0 × 3.8 three blade, 4S 1500, HD sprint, HD short buffer, upright antenna, HD fast display | 543 g | 6.90 W | 16 ms | 22.76% |
| Dash analog | Dash X 212, F4 mini, 52 A mini, 2020 KV, 5.0 × 3.8 four blade, 6S 1100, analog nano, analog pico, analog buffered, no guards | 487.9 g | 3.32 W | 11 ms | 14.73% |
| Relay | Relay X 242, 1680 KV, 5.2 × 4.0 two blade, 6S 1800, decased action camera, GNSS, upright antenna | 835.6 g | 10.95 W | 28 ms | 30.99% |

The hover values come from the simulator's full-charge analytical estimate. The lighter 4S Dash needs a little more command than the factory 6S K5 because its electrical and propeller setup differs. To isolate individual effects, compare the two 5.0 × 3.8 props on the same Dash. The fourth blade adds 4.4 g across the aircraft and increases modeled aerodynamic loading and rotor inertia. The delay column sums the three selected video components. Actual display latency is unknown.

## Added records

The [part table](../game/catalog/PartsData.gd) records mass, center, dimensions, drag corrections, source and slot-specific parameters. Dimensions below are equivalent boxes in millimeters, ordered right, up and aft. A motor or prop mass is for one unit. Frames also include fittings and leads. Offboard displays add no aircraft mass.

| Part IDs | Mass in g | Dimensions in mm | Consequence |
| --- | --- | --- | --- |
| `dash212`, `relay242` | 126, 192 | 111 × 17 × 139, 141 × 21 × 177 | 212 and 242 mm true-X diagonals change the lever arms, inertia, drag and prop clearance. |
| `f7_mini` | 7.5 | 28 × 6 × 28 | 20 mm mounting and 1.1 W. The selected virtual firmware remains active. |
| `mini45`, `mini52` | 13.5, 16 | 31 × 6 × 32, 34 × 7 × 35 | 20 mm mounting. The per-motor limits are 45 A on 4S or 52 A on 4S and 6S. |
| `m1680`, `m2020`, `m2550` | 37, 28, 31 | 31 × 19 × 31, 28 × 18 × 28, 28.5 × 20 × 28.5 | The ID gives KV. Effective drive losses are 177, 151 and 105 mΩ. Bell inertia varies separately. The 2550 KV winding requires 4S. |
| `tri5038`, `quad5038`, `bi5240` | 3.5, 4.6, 3.4 | Diameters 127, 127 and 132.08. Heights 6.4, 7 and 6.6 | Three or four blades at 3.8 inches pitch, or two at 4.0. The 5.2-inch disc requires the 235 or 242 mm frame. |
| `p4s1500`, `p1100`, `p1800` | 179, 188, 312 | 36 × 32 × 75, 35 × 35 × 70, 43 × 51 × 80 | The 4S pack starts at 16.8 V when full. Both 6S packs start at 25.2 V. Estimated pack resistance is 18, 31 and 17 mΩ respectively. |
| `hd_sprint`, `sd_nano` | 8, 4 | 18 × 18 × 20, 14 × 14 × 17 | Default tilt and field of view are 35° and 124° for HD, 27° and 120° for analog. Estimated sensor delays are 4 and 2 ms. |
| `hd_dash`, `sd_pico` | 23, 7 | 26 × 11 × 28, 21 × 8 × 22 | HD and analog links draw 4.4 and 1.6 W. Estimated delays are 8 and 1 ms. |
| `rise` | 8 | 15 × 44 × 30 | The upright mast raises and shifts the load aft, with less overhang than the long stem. |
| `hd_fast`, `sd_box` | Offboard | No onboard geometry | Display profiles add an estimated 4 or 8 ms when component delays are enabled. |

[Quad](../game/aircraft/Quad.gd) uses the new sizes for the workbench model. Cell labels, nominal voltage, pack seams and balance taps follow the selected battery. Rotation, blade count, hub spacing, short transmitter shells, upright masts and stack markings follow the selected parts. [Studio](../game/Studio.gd) keeps the original home camera distance for existing builds. In Workbench, a swept rotor bound lets the camera back away at steep angles without zooming as the propellers turn.

## Compatibility and linked edits

The [catalog](../game/catalog/Catalog.gd) checks the modeled frame allowance, adjacent rotor separation, front post clearance, stack mounting pattern, powertrain cell limits and video format. On the Dash, a 5.0-inch prop has 22.91 mm between adjacent discs and 1.21 mm to the front post. A 5.1-inch disc intersects that post. This calculation ignores flex, tolerances and arbitrary accessories. The checks cannot establish connector fit, thermal limits or real-world compatibility.

- Loading a selection normalizes unknown IDs independently. A known but conflicting set remains visible, and `spec().compatible` is false. The warnings explain the conflicts. A 4S pack with a lower-KV winding remains selectable with a speed advisory.
- An explicit change prioritizes the requested part. For example, selecting Dash on a factory K5 proposes the F7 mini, 52 A mini and 5.0 × 3.8 three blade. Selecting a 6S pack on Dash HD replaces the 4S-only ESC and motor. Matching video components stay in place. A 4S XING2 and 5140 pairing uses the estimate because the old interpolation describes a 24 V bench reference.
- `Parts.preview(selection, slot, id, preferred_hd)` returns independent `before` and `after` selections, `changed` slot names, secondary `linked` slot names, `valid`, `compatible` and `warnings`. The optional last argument restores a remembered HD camera on a VTX or display switch. Cancel by discarding the preview. Selecting a previous part can leave compatible companions in place.

## Integration checks

[Workbench](Workbench.md) describes the preview and the effect on matched aircraft. The [native flight matrix](Component-Envelope.md), [launch review](Pad-Review.md) and [historical saves](Parts-Upgrade.md) cover the integrated changes. The controller suite can rerun the full catalog and model tests in lightweight projects with `python -B tests/flight/panels.py $work --only kits --only catalog --only expansion`.

1. In Workbench, preview linked replacements before updating the aircraft. Resolve labels through `Parts.label` and `Parts.part`. Pass the remembered HD lens. On confirmation use the same resulting IDs for the drawing, save and simulator. Keep the old selection, optics and match inputs available until storage succeeds.
2. Preserve the pilot's per-lens tilt and field of view. In [Profiles](../game/Profiles.gd), accept any recognized HD camera for `last_hd`, including `hd_sprint`. Retain the fallback for missing or analog IDs. Invalidate matched mass on any onboard swap and both battery inputs on any pack swap, including linked replacements.
3. Update the [flight matrix generator](../tests/flight/envelope.gd) and [native coverage assertion](../tests/flight/envelope.cpp) together. Record every rejected raw row and test the 18,630 compatible rows. Retain the 2,592 legacy rows. Run the native flight, collision, user-interface and rendered checks before packaging.

## Reproduce the isolated checks

From the checkout on Windows, set `$work` to the absolute local work folder containing a private portable Godot 4.8. Run the [fixture](../tests/catalog/Expansion.gd) after staging the candidate sources. The minimal run needs no editor, extension, imported font, saved aircraft or controller.

```powershell
$base = Join-Path $work ('components-' + [Guid]::NewGuid().ToString('N').Substring(0, 8))
$game = Join-Path $base 'game'
$engine = Join-Path $work 'engine/Godot_v4.8-stable_win64_console.exe'
$saved = @{}
try {
    foreach ($name in 'APPDATA','LOCALAPPDATA','TEMP','TMP','HOME','USERPROFILE','KILN_COMPONENT_ROOT') {
        $saved[$name] = [Environment]::GetEnvironmentVariable($name)
        if ($name -eq 'KILN_COMPONENT_ROOT') { continue }
        $dir = New-Item -ItemType Directory -Path (Join-Path $base $name) -Force
        [Environment]::SetEnvironmentVariable($name, $dir.FullName)
    }
    $env:KILN_COMPONENT_ROOT = Join-Path $env:APPDATA 'ComponentFixture'
    foreach ($folder in 'aircraft','catalog') {
        New-Item -ItemType Directory -Path (Join-Path $game $folder) -Force | Out-Null
    }
    Copy-Item game/Profiles.gd, tests/catalog/Expansion.gd $game
    Copy-Item game/catalog/Catalog.gd, game/catalog/PartsData.gd (Join-Path $game 'catalog')
    Copy-Item game/aircraft/Match.gd, game/aircraft/ModesView.gd (Join-Path $game 'aircraft')
    @(
        'config_version=5'
        '[application]'
        'config/name="Component checks"'
        'config/use_custom_user_dir=true'
        'config/custom_user_dir_name="ComponentFixture"'
    ) | Set-Content (Join-Path $game 'project.godot') -Encoding ascii
    $log = Join-Path $base 'check.log'
    & $engine --headless --audio-driver Dummy --path $game --script res://Expansion.gd --log-file $log --quit-after 120
    if ($LASTEXITCODE -or (Select-String -Path $log -Pattern 'ERROR:|EXPANSION_FAIL' -Quiet) -or
            -not (Select-String -Path $log -Pattern 'EXPANSION PASS' -Quiet)) {
        throw 'Component expansion checks failed'
    }
} finally {
    foreach ($name in $saved.Keys) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
}
```

For the extended run, use a new isolated copy of the matching game with its imported fonts, Studio, Quad and native extension. Keep the same isolated application settings, environment and empty data directory. Stage the test and run it as above. Confirm `geometry=true studio=true host=true` in the pass line. Run [catalog_checks.gd](../tests/catalog/catalog_checks.gd) with `-- --integrated` in a separate fresh fixture.

### Isolated results · 26 December 2026

- Godot 4.8 passed 143,447 minimal checks and 162,705 extended checks with host `FA88534D1F` and firmware `6D6A295931` by SHA-256 prefix. The headless model run staged the bundled font as a local resource. No rendered screenshots were taken.
- The three envelope load cases produced 33,075 raw rows. Of these, 18,630 passed compatibility and 14,445 were rejected. Analytical full-charge hover commands ranged from 14.72% to 57.04% on the accepted rows. See the [native maneuver matrix](Component-Envelope.md) for the powered flight results.
- The existing catalog suite passed 42,449 integrated checks, including 2,137 paired edits and 56 synthetic flights. Four additional combined builds took off, followed a roll command and settled with zero dropped steps. The source tune retained roll P of 51 after setting the copy to 54. The source controller image remained byte-identical.
- Comparing with the previous catalog found no changes in 1,026 legacy paired edits or 2,592 legacy assembly specifications. Mesh arrays matched across 31 individual legacy swaps. The framing fixture sampled 40,960 projected rim points and retained at least 12.7 pixels at each viewport edge. The [Workbench report](Workshop-Release.md) covers the integrated pilot menus and rendered inspection.
