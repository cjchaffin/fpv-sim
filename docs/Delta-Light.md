# Outer harbour daylight

Pass `2048` as the full horizontal span in metres to the [CPU baker](../tools/site/Skylight.cpp). A square flight area extending 1,000 m in each direction then has a 24 m margin on each side. Omitting the span still selects 512 m. The three original options are `512`, `1024` and `2048`. The [4 km trial](Sound-Light.md) adds `4096`.

```powershell
.\sky.exe Estuary.site Estuary-light.site 2048
```

## Field layout

The 16-byte little-endian header contains `KL02` and three unsigned 32-bit dimensions. The bytes that follow hold the volume in ascending height order, then the apron and contact planes. X varies fastest within each Z row. A value of 255 means open sky.

| Span | Sky volume | Each floor plane | Horizontal sample spacing, sky / floor | File bytes |
| --- | --- | --- | --- | --- |
| 512 m | 512 × 512 × 40 | 2048 × 2048 | 1 m / 0.25 m | 18,874,384 |
| 1024 m | 512 × 512 × 40 | 2048 × 2048 | 2 m / 0.5 m | 18,874,384 |
| 2048 m | 1024 × 1024 × 40 | 4096 × 4096 | 2 m / 0.5 m | 75,497,488 |

The map supplies the span separately. For the outer harbour, use `xz / 2048 + 0.5` for both weather and water and `y / 40` for volume height. Validate the dimensions and length against the selected map before creating textures. The first and last horizontal centres are ±1023 m for sky and ±1023.75 m for the two floor planes. Sky heights run from 0.5 m through 39.5 m. Floor visibility samples at 0.19 m. Contact uses surfaces between 0.203 m and 1.45 m.

## Coverage and cost

The baker keeps the [Estuary](Estuary-Light.md) projection and extends the integer raster window by 1,024 fine texels on each side. This preserves floating-point triangle interpolation over the common area. The old outermost apron and contact rows and columns now have neighbours for the five-tap filter.

The 64 directions include grazing rays. At two fine texels per metre, a ray exceeding the single-pass margin uses two sweeps centred at 10 m and 30 m. The relative shift stays below 226 texels before rounding, within the 256-texel padding. The baker checks the first and last receiver on both axes for every layer and ray of the 1024 m and 2048 m fields. It rejects non-finite or excessive vertex coordinates in projected geometry before integer conversion.

The larger raster is 4608². Its largest linear index is 21,233,663. Four workers each use 101.25 MiB of raster and 72 MiB of counts. Summation reuses the first result. The earlier sizes retain eight workers. On the 71,502-face Estuary input, one 2048 m run took 3.80 s with about 700 MiB peak working set using the release MSVC flags. Geometry affects both cost and shading.

## Verification

From the checkout, set `$tool` to the compiled baker, `$reference` to the expanded 0.8.0 B folder and `$scratch` to an existing private local work folder outside the checkout. Use Python 3.10 or later. The [outer harbour test](../tests/site/delta_light.py) uses the existing sibling `estuary_light.py` fixture helper. Both checks run one baker process at a time.

```powershell
python -B tests/site/estuary_light.py --tool "$tool" --reference "$reference" --site "$reference\Estuary.site" --scratch "$scratch"
python -B tests/site/delta_light.py --tool "$tool" --reference "$reference" --scratch "$scratch"
```

With a new 2 km site, add `--site` to run two further bakes. Add `--baked` to compare the staged field byte for byte. Using `--baked` alone checks the header and length and reports coverage without running the baker.

```powershell
python -B tests/site/delta_light.py --tool "$tool" --reference "$reference" --scratch "$scratch" --site "$stage\Delta.site" --baked "$stage\Delta-light.site"
python -B tests/site/delta_light.py --baked "$stage\Delta-light.site"
```

### Isolated CPU trial · 26 December 2026 UTC

All five original 512 m fields and the 1024 m Estuary field matched 0.8.0 B. Two 2048 m bakes of that same Estuary geometry produced SHA-256 prefix `c4a487657697a006`. All 10,485,760 common sky and 4,194,304 contact samples matched. Only 1,014 apron samples on the former unfiltered perimeter changed, by at most two brightness levels.

| Plane | Samples below 255 outside the old field | Outer 24 m at −X | +X | −Z | +Z |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sky | 2,109,124 | 0 | 10,150 | 2,160 | 0 |
| Apron | 1,886,425 | 0 | 10,726 | 3,056 | 0 |
| Contact | 0 | 0 | 0 | 0 | 0 |

Corner samples count in both adjoining strips. Grazing shadows can reach the margin far from solid structures. The synthetic field `d3876da4685bf48f` passed 164 roof probes across all 40 heights and four corners, eight floor and contact boundary probes and 24 direct ray-intersection checks. Six malformed invocations and three invalid coordinate fixtures were rejected. The following integration check uses the final outer harbour geometry.

### Integrated 2 km harbour

The harbour in 0.8.1 uses geometry `9d3ba95299feef24` and a 75,497,488 byte KL02 field. With the new islands in place the sampling counts change as follows. The two columns for each axis count the outermost 24 m of the new field. The first count excludes the central 1,024 m square.

| Plane | Samples below 255 in the new area | −X | +X | −Z | +Z |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sky | 23,809,633 | 166,404 | 261,844 | 214,760 | 304,318 |
| Apron | 12,185,473 | 130,042 | 169,078 | 145,066 | 161,266 |
| Contact | 1,933,175 | 0 | 0 | 0 | 0 |

The packaged game loaded the field and passed the daylight checks including 1,111 rendered checks and 17 checks on reopening. The [harbour report](Outer-Harbour.md) covers the approaches and the cost of the new geometry and light field together.
