# Daylight materials for 0.6

Kiln 0.6 changes how existing surfaces catch light during flight. The checks here cover the first material pass in isolation. See the [lighting guide](Lighting.md) for the integrated presets, [camera comparisons](Sky-Review.md) for the second pass and [the build ledger](../outputs/Build-Status.md) for package results.

## Material routing

[World.gd](../game/site/World.gd) selects the surface shader. In `material(key)`, `rock` selects dry sandstone through the `kind` parameter.

```gdscript
m.set_shader_parameter("kind",2 if key=="rock" else (1 if key in ["floor","crack","asphalt"] else 0))
```

Violet City enables `night` on Weather and Glass. In the five 0.6 sites, only Northbank uses Ground and Foliage. Tideway uses Water. Only Red Mesa uses the `rock` key.

| Material | What changes at flight height | Existing texture reads in the source |
| --- | --- | --- |
| [Ground](../game/site/Ground.gdshader) | Northbank's 6.05 × 4.42 m slabs get worn shoulders, 18–32 mm joints and local pooling. The road mask and baked tyre sweeps guide surface polish. Shelter restrains strong puddle reflections. | 11 in the yard, 4 on distant slopes, both in the overlap |
| [Weather](../game/site/Weather.gdshader) | A broken mineral rim follows the splash zone at the base of porous walls. The rim skips route paint. Wet asphalt keeps its coarse pores. Dry rock gets warm footing, gently dipping beds and a warped scan to reduce repetition in the wash. | 10 by day, 11 at night |
| [Glass](../game/site/Glass.gdshader) | Daylight distortion follows the pane through rolls. Deposits collect at lower levels. The pane stays opaque and every flyable opening comes from the mesh. | 4 |
| [Water](../game/site/Water.gdshader) | Crossing 10.3, 3.6 and 1.3 m waves break up reflected light. Each fades as the pixel footprint grows. The flat collision surface and waterline stay at Y = 0. | 2 |
| [Foliage](../game/site/Foliage.gdshader) | Ground plants follow the canopy gust. Low stems at or below 4 cm stay fixed. The existing cutout threshold keeps the leaf silhouettes. | 1 mask and 1 colour for surviving fragments |

The first pass added arithmetic, including trigonometry for rock and water. It used the same inputs, render modes and number of lookups. The counts above refer to that pass. The final pass uses two additional samples from the baked floor and contact layers for Tideway water. It replaces the patterned metal normal map on the water with irregular detail from the existing grass and rock scan. Glass on the factory, painted posts in the garage and sheltered water now have additional parameters. The 37-input check below applies to the first pass.

## Checks on the isolated draft

- Godot 4.8 headless parsed the five originals and five drafts. All 37 uniform names, types and hints matched. A standalone ShaderMaterial read back the expected kind for each of the 12 material keys using the expression above. A separate invalid shader triggered the expected parser error. The dummy renderer produced no images.
- In the five exported site files, the 126,276 affected foliage vertices belong to decorative batches with zero solid indices. The maximum calculated bend is 17.9 mm. All other vertex functions match the baseline. With the day branches removed and aliases expanded, the two shaders used in Violet retain their original night calculations.
- A numerical sweep of 80 combinations of joint width and pixel footprint checked the filtered coverage. At a 100 mm footprint the representative 25 mm joint integrates to 25 mm, down from 82.6 mm with the previous widening rule.
- The roll, texture and wave comparisons each used 65,536 cases with seed 46332. The maximum change in the recovered glass normal after a camera roll was below 10⁻¹² in double precision. Shifting a level-zero rock scan by one original tile changed the luminance correlation from 1.00 to 0.17 and 0.11 on its two axes. The warp's minimum Jacobian determinant is 0.923, so the coordinates do not fold.
- For the procedural waves alone, shifting by one original wind wavelength reduced slope correlation from 1.00 to 0.57. Root mean square slope stayed close to 0.0233. These CPU calculations exclude lighting, camera exposure and video processing.

## Render review

Use [the isolated runner](../tools/run.py) with separate output tags for the baseline and candidate. Capture the same camera and resolution with `--shots --location=Northbank --views=apron_plan,central_yard,hall,exit,broken_sash`, substituting the map and view names below. Keep lighting fixed for the first comparison, then check the full daylight setup. Use the recorded flights to judge motion. The inspection camera bypasses the pilot video chain.

| Map | Fixed views | Watch during the flight |
| --- | --- | --- |
| Northbank | `apron_plan`, `central_yard`, `hall`, `exit`, `broken_sash` | Skim across several slab joints and enter the hall. Check tyre reflections, puddles in shade, grass edges, window openings and the bright exit. |
| Tideway | `pier`, `deck`, `portals` | At 20.023 s and 22.300 s in the ship stunt, check the roll, horizon and sunlit water for crawling stripes or a glare patch hiding the bow. |
| Mesa | `mesa_sun`, `mesa_rail`, `mesa_chimney` | At 6.500 s, 10.400 s and 14.600 s, inspect the wash, overhead ground texture, chimney walls and shadow detail. |
| Meridian | `ribbon_pass`, `crown_drop`, `garage_row` | At 14.650 s and 15.390 s, compare the ring edges against glass. Roll past a facade to check reflection stability. |
| Violet | `violet`, `spire`, `arcade` | Compare the same night poses, including both sensor formats. Check wet pavement, window emission and the dark space beneath bridges. |

Run the same routes at matching quality and frame cap. Compare frame-time distributions, spikes, memory, dropped simulation time and audio skips. Inspect low passes through both video formats for shimmer, obscured gaps and loss of contrast in the transition between sun and shade.
