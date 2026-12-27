# Five-inch workbench

The [editable part records](../game/catalog/PartsData.gd) and [assembly rules](../game/catalog/Catalog.gd) are compiled as ordinary scripts into the Godot export. The catalog works offline. There are 16 slots and **68 options** including point ballast. Each selection uses stable part IDs, so new labels and derived values can coexist with older saves. The [0.7 additions](Component-Expansion.md) include a compact race frame, short-stack electronics, 4S power and two more cameras. See the [pilot guide](Workbench.md) for linked edits and video kits.

## Default aircraft

This fictional starting point weighs 670 g with a full pack. It has a 225 mm true-X frame, 1850 KV motors, 5.1 × 4.3 three-blade props, 50 A model limit per motor and a 6S 1300 mAh pack. The HD camera starts at 25° uptilt and 118° horizontal field of view. The physical Tango 2 still requires calibration. These choices are project defaults. CJ's actual parts, stick rates and video preferences remain unknown.

| Slot | Default mass | Effect on the simulated build |
|---|---:|---|
| Frame | 178 g | Wheelbase, motor locations, drag and chassis mass distribution including fasteners, straps and leads |
| Flight controller | 9 g | Board placement and estimated electrical draw. Firmware selection is independent of the board label. |
| ESC | 17 g | Effective drive current ceiling per motor, mass and placement |
| Motors | 4 × 32 g | KV, effective electrical losses, bell spin inertia and mass distribution |
| Propellers | 4 × 4 g | Diameter, pitch, blade count, aerodynamic load, rotor moment and arm mass |
| Battery | 232 g | Capacity, pack resistance, cell count, voltage, dimensions, mass, placement and drag correction |
| Receiver | 4 g | Electrical load and aft mass. No RF protocol or real binding simulation. |
| FPV camera | 9 g | Nose weight, load, format, lens, default angle and delay estimate |
| Video transmitter | 35 g | Format, draw, rear weight and delay estimate |
| Antenna | 6 g | Position, mass and drag. Radiation pattern is unknown. |
| GPS | 0 g | Optional module mass and electrical load. No navigation model in the catalog. |
| Action camera | 0 g | Optional high forward weight, inertia, frontal drag, and draw if pack powered |
| Accessories | 36 g | Distributed guard mass and projected area |
| Radio / goggles | Off aircraft | Equipment settings, monitor format and optional delay estimates. No mass is added to the aircraft. |
| Ballast | 0 g | Diagnostic 25, 50 or 100 g point load at the current centre of mass |

The host receives a body-space centre of mass in metres, principal inertia estimates in kg·m² and effective drag areas in m². The four motors and propellers are expanded at the corners of the motor square, in rear-right, front-right, rear-left, front-left order. Other components use estimated centres and equivalent box dimensions. The pack sits above a 15.45 mm deck. Its centre moves 10 mm aft to clear a fitted action camera. The default CG is 5.42 mm above and 1.75 mm aft of the motor origin. Each contributes its box inertia plus its parallel-axis offset about the combined centre. Off-diagonal products of inertia are omitted. Bell plus a quarter of prop mass times radius squared estimates spin inertia separately. The reference build yields body XYZ moments near (0.002047, 0.002942, 0.001649). The ideal diagnostic point load contributes no extra moment, drag or electrical effects.

The standard and larger generic batteries weigh 232 and 272 g. The heavier pack has 1550 mAh and an estimated 19.5 mΩ resistance versus 24 mΩ for the standard pack. Compare this change separately from the 50 g centre ballast. See [flight validation](Flight.md) for measured behavior of the standalone fixture.

## Source quality

Every part field is an estimate unless its name appears in that entry's specified list. No component has been weighed by CJ for this project. The referenced product names identify the source of numeric facts only. No vendor meshes, photos, firmware presets or logos are included in the catalog. All prices, purchase paths and remote lookups are excluded from the simulator.

| Optional record | Source and limits checked 26 December 2026 UTC |
|---|---|
| xing2 | [iFlight Europe XING2 2207](https://iflight-rc.eu/en-gb/products/xing2-2207-1855kv-fpv-motor) lists 1855 KV, 31.6 g with wires, and 29.08 × 19.1 mm case dimensions. The modeled effective drive resistance includes estimated losses beyond the specified winding measurement. |
| hqv2 | [HQProp V2S](https://www.hqprop.com/hq-freestyle-prop-5x43x3v2s-2cw2ccw-poly-carbonate-p0233.html) lists 5 × 4.3, three blades, 3.8 g. |
| bms | [HQProp BMS](https://www.hqprop.com/hq-racing-prop-bms-2cw2ccw-poly-carbonate--p0363.html) lists 5.1 × 4.3, three blades, 4.3 g in its spec table. The narrative gives a less rounded 4.26 g. |
| p5140 | [XING2 test table](https://www.rotorama.com/assets/docs/a7096414bfd47dcb0cecd5ae9a9d2967/46280-1/iflight-xing2-2207-1855kv-manual-en.pdf#page=8) and [prop dimensions](https://www.thingbits.in/products/iflight-xing2-2207-unibell-fpv-brushless-motor?taxon_id=258). Only the exact xing2 and p5140 selection enables the static bench interpolation. The blade count, prop mass and transient behavior remain estimates. |
| rl3 | [Tattu R-Line V3](https://www.genstattu.com/ta-rl3-120c-1300-6s1p.html) lists a 6S 1300 mAh pack, 208 ± 20 g and 75 × 38 × 38 mm. |
| rl5 | [Tattu R-Line V5](https://genstattu.com/tattu-r-line-version-5-0-1550mah-6s-150c-22-2v-lipo-battery-pack-with-xt60-plug/) lists a 6S 1550 mAh pack, 254 ± 20 g, 78 × 37 × 52 mm and an XT60 plug. The source identifies it as LiPo. |

Both cataloged Tattu resistance values are estimates. All other parts are generic placeholders except the radio name, which reflects CJ's known controller. A 0 ms input profile adds no simulated delay. End-to-end USB and display latency are unknown.

## Selection rules and verification

The assembly model checks video format, board mounts, disc clearance and simulated cell limits. Unknown IDs fall back by category with a warning. A current-bound combination may still fly with an advisory warning. The R-Line V5 source identifies an XT60 plug. Other pack connectors are unknown. The 7-inch preset labels its 4200 mAh pack as Li-Ion. The simulator does not validate real connector, mounting, electrical or protocol compatibility. The 7-inch cruiser preset uses 6S Li-Ion. Changing a prop alone can retain a compatible 4S pack and ESC under the simulated rules.

The 0.7 integration check covered 2,137 paired edits and 56 virtual flights. The lightest launch response in the standard 43% test reached 0.507 m after 600 ms. The roll test measured 174.62 to 175.10°/s. Use [the panel runner](../tests/flight/panels.py) with `--only catalog --only expansion --only kits` to repeat the controller, geometry, accessory and linked-edit checks in disposable profiles.

### Original 47 options

On 26 December 2026, [catalog_checks.gd](../tests/catalog/catalog_checks.gd) passed 20,666 headless checks, including 1,026 two-part edits, selection serialization, malformed IDs, mass balance, inertia, drag and matching rules. The integrated run passed 20,773 checks using Godot 4.8 Win64, kiln.dll SHA-256 prefix 9B188D526F21BD36 and bf_flight.dll B3076166B7BF94D0. Its 35 separate virtual flights covered the base build, every single change, the matched bench pair and two combined light and heavy builds. Minimum launch height after 600 ms at 43% was 0.821 m. A half roll stick at 34% throttle produced 174.66–175.10°/s after 200 ms. The simulated launch surface was a plain pad. These tests exclude the workbench UI, input hardware and industrial scene.

Reproduce with the headless executable and an isolated copy of the project in the session's local work directory. Copy tests/catalog into that staged project, point APPDATA, LOCALAPPDATA, TEMP and TMP into scratch and run the following from the staging folder. Use a fresh data directory with each invocation. Omit the last two arguments for catalog-only checks.

```bat
"%GODOT_CONSOLE%" --headless --path . --quit-after 2 --script res://tests/catalog/catalog_checks.gd -- --integrated
```
