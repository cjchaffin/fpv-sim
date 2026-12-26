# Estuary daylight

For the 2 km build see [outer harbour lighting](Delta-Light.md). The following notes describe the original 0.8.0 bake.

The [CPU baker](../tools/site/Skylight.cpp) covers [Estuary](Estuary.md) with a 1,024 m square centred on the channel junction. Each edge has 12 m of coverage beyond the 1 km flight area. The third argument gives the **full horizontal span in metres**. Omitting it keeps the original 512 m span. The current tool accepts `512`, `1024` and `2048`.

```powershell
.\sky.exe Estuary.site Estuary-light.site 1024
.\sky.exe Tideway.site Tideway-light.site
```

## How to read the field

The KL02 header records dimensions only. Use the same span for the bake and for the weather and water shader lookups. For Estuary, map horizontal coordinates to `xz / 1024 + 0.5` and height to `y / 40`. The field runs from negative to positive X and Z, with X varying fastest. A byte of 255 means open sky.

| Plane | Resolution | Estuary sample spacing | Original sample spacing |
| --- | --- | --- | --- |
| Sky volume | 512 × 512 × 40 | 2 m across, 1 m up | 1 m across, 1 m up |
| Floor sky and floor contact | 2048 × 2048 each | 0.5 m | 0.25 m |

The file occupies 18,874,384 bytes including its 16-byte header. Volume samples run from 0.5 to 39.5 m above the quay. Both floor planes sample at 0.19 m and contact uses geometry between 0.203 and 1.45 m. The water sits below the quay, so the floor planes approximate the shade there. They cannot capture occluders entirely below 0.203 m.

The baker projects geometry and receivers with the same horizontal scale. The five most oblique of the 64 sky directions can push receivers outside the 256-texel margin at high elevations. On Estuary those directions reuse the raster buffer twice, centred at heights of 10 m and 30 m. Each layer still receives exactly 64 rays. In those five directions the relative shift stays below 226 texels. Floor sampling stays unchanged.

## Check a build

Use Python 3.10 or later from the checkout. Set `$stage` to an expanded build with the six light files and `$reference` to the expanded `kiln-070-b` folder. This command reads the baked files without running the compiler or baker. Omit `--reference` to inspect Estuary alone.

```powershell
python -B tests/site/estuary_light.py --baked "$stage" --reference "$reference"
```

For the full regression, set `$scratch` to an existing local work folder outside the checkout and `$tool` to the compiled `sky.exe`. The [checker](../tests/site/estuary_light.py) uses one process at a time and keeps its temporary files in that folder. The reference folder must also contain the original five geometry files.

```powershell
python -B tests/site/estuary_light.py --tool "$tool" --site "$stage\Estuary.site" --reference "$reference" --scratch "$scratch"
```

It compares all five earlier fields byte for byte, checks an explicit 512 m bake, rejects six malformed invocations and compares two independent Estuary bakes. It probes the workshops, outer buildings, vessels, clear channels and corners in all four districts. A synthetic roof checks 24 positions against direct ray intersections. Four covered points at (±499, 39.5, ±499) test the grazing rays at the edges.

## Waterfront revision · 26 December 2026 UTC

In the [combined site](Estuary.md), the baker used 71,502 triangles from `15e621caaadecc05` for light field `cb39150817715bd0`. Independent bakes of the same input were byte-identical. All five earlier fields matched 0.7.0 C. The regression checks below passed on this revision, including the covered corners and synthetic roof. In-game views in Late sun, High cloud and Blue hour show the working waterfront and approach lanes. The course, channel and outer turns use the same coordinates in every preset.

## Earlier isolated bake · 26 December 2026 UTC

The initial Estuary geometry `647135aabd1b4729` contributed 47,576 triangles to the bake. The covered corner readings were 4, 8, 12 and 12 before the correction and zero at all four points afterwards. The two floor planes stayed identical. The workshop passages measured 12–24 at 4.5 m and 247–255 at 22.5 m. These values describe stored daylight samples.

| Map | Light SHA-256 prefix | Comparison |
| --- | --- | --- |
| Northbank | `2f284b5c21d89819` | Identical to 0.7.0 B |
| Tideway | `4f0f4b5b97f36f34` | Identical to 0.7.0 B |
| Mesa | `638555c22b528c71` | Identical to 0.7.0 B |
| Meridian | `b0f8989fdbcae741` | Identical to 0.7.0 B |
| Violet | `269d0ee587c8d834` | Identical to 0.7.0 B |
| Estuary | `0bbc6886d99cf0e4` | Identical repeat at 1,024 m |
