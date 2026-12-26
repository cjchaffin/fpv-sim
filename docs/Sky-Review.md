# Daylight camera review

[The comparison script](../tests/site/daylight.py) reads fixed 1920 × 1080 PNGs from five maps. Fourteen daylight views cover indoor and outdoor lines. Three Violet City views check that a daylight selection leaves the night scene alone. The aim is to spot changes that deserve a look at flying speed.

## Reproduce the comparison

Use the same scene seed, game quality, resolution, renderer and camera definitions. Run each capture through [the isolated runner](../tools/run.py). Use a fresh output tag per setting and map. With the candidate staged in a local test workspace named by `$work`, this example picks the five Northbank views in Late sun.

```powershell
python -B tools/run.py "$work" sun61Northbank --user auditSun61Northbank --size 1920x1080 -- --shots --location=Northbank --sky=sun --views=apron_plan,central_yard,hall,exit,broken_sash
```

Use `--sky=cloud` for High cloud and `--sky=blue` for Blue hour. For an earlier baseline without sky controls, omit `--sky`. Check the capture log for the requested camera names, resolution and successful saves. The script expects the same scope for each prefix.

| Folder suffix | Camera names for `--views` |
| --- | --- |
| Northbank | `apron_plan,central_yard,hall,exit,broken_sash` |
| Tideway | `pier,deck,portals` |
| Mesa | `mesa_sun,mesa_rail,mesa_chimney` |
| Meridian | `ribbon_pass,crown_drop,garage_row` |
| Violet | `violet,spire,arcade` |

With Pillow and NumPy available in the QA environment, pass the directory containing the capture folders, then a baseline prefix and one or more candidate prefixes. The names below identify capture runs. Use the prefixes for the runs you saved. The script reads the PNGs in place and writes CSV to standard output.

```powershell
python -B tests/site/daylight.py "$work" baseline60 surface60 sun60 cloud60 blue60 sun61 cloud61 blue61
```

## Read the CSV

- Check `nearest` against `view` before interpreting a pair. `edge_r` is the correlation of absolute differences between adjacent 8 × 8 cell means at the expected camera. The nearest match searches all baseline views. Different shadows can lower the score even when the camera is correct.
- `p01`, `p50` and `p99` are percentiles of display luma, rounded to 0–255 using Rec. 709 weights. `dark` and `bright` are percentages at or below 12 and at or above 245. `black` and `white` count the percentages of exact RGB black and white. `channel` is the percentage with any channel at 255. A bright lamp can raise these readings while the opening beside it stays clear.
- `local` is the median luma standard deviation across 40 × 40 tiles. `center` uses the central 24 × 13 tiles. `probe` subtracts the median luma of two marked regions in six named views. The source lists each rectangle in pixels. A sign change indicates which side is brighter. Colour and outlines also help distinguish a ring or window.
- `mae` gives the mean absolute luma change from the baseline. `changed` counts pixels with a difference in any RGB channel. `peak` is the largest absolute channel change. Water movement and vegetation can change pixels independently of lighting.

Missing or invalid images and frames without a spatial signal stop the comparison. The measurements have no visual pass threshold.

## 0.6 development captures

Godot 4.8 Forward+ captured seed 198604. All 136 PNGs matched successful shots in the render logs. Each of the 119 candidate frames matched its expected baseline view by edge correlation. The analysis used Python 3.13, Pillow 13.0 and NumPy 2.5.

The first two columns use the earlier lighting. The remaining columns show the second pass of each new sky. Values are signed differences between median luma levels at the fixed landmarks.

| Landmark pair | Baseline | Materials only | Late sun | High cloud | Blue hour |
| --- | ---: | ---: | ---: | ---: | ---: |
| Northbank pane − adjacent opening | 82 | 77 | 84 | 65 | 69 |
| Northbank exit − door jamb | 64 | 64 | 71 | 74 | 44 |
| Tideway white − red lighthouse band | 76 | 76 | 79 | 71 | 88 |
| Mesa chimney rim − shaft | 125 | 130 | 136 | 85 | 56 |
| Meridian gold ring − sky | 10 | 10 | 8 | −77 | −30 |
| Meridian stripe − garage pillar | 77 | 77 | 86 | 60 | 66 |

The second pass made the partial panes in Northbank easier to distinguish from the open bays. Between the first and second High cloud passes, pane separation increased from 10 to 65 and central tile contrast from 12.53 to 19.87. Blue hour pillar separation rose from 31 to 66. The repeated diamond pattern in the foreground of the Late sun pier view gave way to softer, irregular ripples.

Across the 42 second-pass daylight frames, no pixel was exact RGB black. The highest dark and bright shares in any single frame were 0.0521% and 0.0234% respectively. The largest exact-white count was 29 pixels on the glass facade to the right of the Meridian rings at Blue hour. The ring itself remained distinct. Each candidate run changed 39 of 6,220,800 Violet City pixels by at most one channel level relative to baseline. The arcade view matched exactly.

## Check in flight

Use `--film --sensor-hd` and `--film --sensor-sd` with [the runner](../tools/run.py)
to compare full flights. Each option uses the stock flight, a clear simulated link
with video processing active and no overlays. This changes only the display.
It keeps the controller, the original mass and the lens position identical.
Use one sensor per process, a new profile per run and matching `--location`
and `--sky` on both. See [the release checks](Environment-Release.md).

The arch and trestle openings remain visible in the stills. Central contrast at `mesa_sun` fell from 13.07 to 6.05 under High cloud. At `mesa_rail` it fell from 29.56 to 15.09 at Blue hour. In both video formats, check how quickly the distant braces become visible on approach. Revisit the partial glass, garage pillars and water reflections while moving. The inspection camera bypasses the video chain. A still cannot establish motion stability, frame time, memory use or how well a gap reads during a roll.
