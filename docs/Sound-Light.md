# Longshore daylight

For a 4 km flight area, use the [CPU baker](../tools/site/Skylight.cpp) with a full horizontal span of 4096 m. This leaves a 48 m margin on each edge. Pass the same span to both the weather and water shaders.

```powershell
.\sky.exe Estuary.site Estuary-light.site 4096
```

The accepted spans are `512`, `1024`, `2048` and `4096`. Omitting the span still selects 512 m. The larger grid keeps the [outer harbour](Delta-Light.md) spacing at 2 m across each sky layer and 0.5 m on each floor plane. The 16-byte little-endian header stores `KL02` followed by 2048, 40 and 8192 as unsigned 32-bit dimensions. The horizontal span comes from the map.

| Data | Dimensions | Sample centres | Storage |
| --- | --- | --- | ---: |
| Sky | 2048 × 2048 × 40 | X and Z from −2047 to +2047 m, Y from 0.5 to 39.5 m | 160 MiB |
| Apron | 8192 × 8192 | X and Z from −2047.75 to +2047.75 m at Y = 0.19 m | 64 MiB |
| Contact | 8192 × 8192 | Same receivers as apron, surfaces between 0.203 and 1.45 m | 64 MiB |

Each layer runs in positive X order, then positive Z. Use `xz / 4096 + 0.5` and `y / 40` for texture coordinates. Check dimensions and the exact 301,989,904 byte length before allocation. With R8 textures and mipmaps on the two floor planes, the payload is about 331 MiB before driver overhead and temporary copies. The shader fade and the camera's visible range are separate from the CPU field coverage.

The 8704² raster has 256 fine texels of padding on each side. The 64 direction samples and two height sweeps for grazing rays are unchanged. All 40 heights and both floor planes fit inside that padding. Each of four workers allocates 361.25 MiB of raster and 288 MiB of counts. The final accumulation reuses one worker's counts. The largest raster index is 75,759,615 and the complete output payload has 301,989,888 bytes, within signed 32-bit indexing.

## Isolated trial · 26 December 2026 UTC

These are offline CPU measurements using **0.8.1 A geometry in the larger field**. Its SHA-256 prefix is `9d3ba95299feef24` and 285,639 faces contributed. The release MSVC flags were `/EHsc /O2 /std:c++17 /MT /W4 /utf-8`. Each timed trial used one baker process. Wall time includes reading the site and writing the field. Compression is raw DEFLATE level 6 over the complete file, measured separately as a storage estimate.

| Sky / floor width | Bake | Peak working set | Raw bytes | Compressed bytes | R8 with floor mipmaps |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2048 / 8192 | 18.41 s | 2611.2 MiB | 301,989,904 | 19,871,793 | 330.7 MiB |
| 1536 / 6144 | 9.93 s | 1507.2 MiB | 169,869,328 | 12,608,104 | 186.0 MiB |
| 1024 / 4096 | 5.13 s | 707.2 MiB | 75,497,488 | 6,461,318 | 82.7 MiB |

The smaller widths were isolated experiments. The 4096 m option uses 2048 / 8192 because it retains narrow shadows at the original sampling positions. For each smaller trial, bilinear interpolation used the original 2 km texel centres at each height, without mipmaps. The table counts absolute differences of at least 32 on the 0–255 brightness scale, rounded to the nearest level.

| Sky / floor width | Sky samples | Apron samples | Contact samples |
| --- | ---: | ---: | ---: |
| 2048 / 8192 | 0 | 0 | 0 |
| 1536 / 6144 | 267,426 | 19,280 | 47,375 |
| 1024 / 4096 | 496,843 | 69,316 | 137,239 |

At (−77, 20.5, −683) m the middle resolution changed visibility from 12 to 229. At (825, 20.5, 307) m the smallest changed it from 12 to 240. The full grid matched all 41,943,040 original sky and 16,777,216 contact samples. Only 1,308 apron samples in the original outermost row or column changed, by at most three brightness levels. The five-tap filter now has neighbours beyond those edges.

With only the 2 km geometry, 5,055,716 sky and 3,931,386 apron samples outside the original extent recorded shade. Contact remained entirely clear outside it. Only the positive X margin recorded grazing shadows, with 2,057 sky and 2,912 apron samples below 255. Actual 4 km scene measurements, texture allocation and in-game appearance need separate integration checks.

## Regression

Run Python 3.10 or later from the checkout. Use the compiled baker, the expanded 0.8.1 A directory and an existing local scratch folder outside the checkout. The [checker](../tests/site/sound_light.py) imports the sibling `estuary_light.py` fixture helper. Allow about 1 GiB of temporary disk space for the base test and 1.6 GiB when also testing a new site.

```powershell
python -B tests/site/sound_light.py --tool "$tool" --reference "$reference" --scratch "$scratch"
```

The base test rejects six malformed invocations, checks a synthetic perimeter, compares a fresh 2048 m bake with the prior field and examines every overlapping texel of the larger field. It then requires an identical second 4096 m bake. Include `--site` to run two more bakes on new geometry. Add `--baked` to compare the staged field byte for byte. Used alone, `--baked` checks dimensions, length and variation and prints compression and coverage statistics. The four outer 48 m strips include their shared corners.

```powershell
python -B tests/site/sound_light.py --tool "$tool" --reference "$reference" --scratch "$scratch" --site "$stage\Estuary.site" --baked "$stage\Estuary-light.site"
python -B tests/site/sound_light.py --baked "$stage\Estuary-light.site"
```

The perimeter fixture `2d4372d9bf1f4745` passed 164 grazing-ray checks covering both ends of each axis on all 40 layers and the top corners. Eight probes tested both floor planes and 24 probes compared the sky to independent ray intersections on an asymmetric roof. All three grid trials repeated byte for byte. Their SHA-256 prefixes in descending resolution were `7fa73a2cd78b6982`, `1ef18ff7a36a4bba` and `68845390b3ee036b`.

For compatibility, both the previous and extended baker also ran the same 0.8.1 A geometry through all earlier spans. The omitted and explicit 512 m forms yielded `94a38240d15c0b10`, 1024 m yielded `4c176f478c473fc1` and 2048 m yielded `7f642ecb02a325a7`. Each pair matched byte for byte.

## 0.8.2 B · exported lighting

The final 4 km scene uses the full 2048 / 8192 resolution. The CPU baker took 875,313 contributing faces from the site with SHA-256 prefix `6128d1ecdcc2e5f5`. Independent full bakes matched each other and the raw development file, prefix `9b0d14c90a7c4d26`. The sky contains 137,603,546 samples below 255. The apron contains 64,464,406 and the contact layer contains 9,074,224. The earlier 2 km reference and the perimeter checks also passed.

The raw Windows resource pack was 743,385,024 bytes. It exceeded the original 512 MiB ceiling and still exceeds the [current 576 MiB ceiling for Kiln.pck](Provenance.md). [The exporter](../tools/lightpack.py) leaves the development file alone and writes the Estuary field into the clean export with `KL03` and the same three unsigned little-endian dimensions. The 40 sky planes, apron and contact planes each have a four-byte unsigned little-endian byte length followed by an independent zlib stream. Each decodes into exactly one R8 plane. Bounds derive from the expected dimensions, with up to 1% plus 64 bytes of compression overhead. Reject extra planes or trailing bytes.

| File | Bytes | SHA-256 prefix |
| --- | ---: | --- |
| Development KL02 | 301,989,904 | `9b0d14c90a7c4d26` |
| Exported KL03 | 63,264,674 | `6c0739d6883a3df9` |
| Windows resource pack B | 504,660,416 | `89e5f91e066012ab` |

This saves 79.05% of the field on disk. GPU texture dimensions and memory requirements stay the same. [World.gd](../game/site/World.gd) reads one plane at a time. All 301,989,888 samples matched in the Godot 4.8 headless test. An independent audit decoded the packed file back into the raw bake. The export manifest also matched all 13 packed site files including the lighting.

Use a disposable local profile. Set `$godot` to the console executable, `$stage` to the expanded project, `$work` to its build workspace and `$scratch` to an existing empty test folder outside the checkout.

```powershell
python -B tests/test_lightpack.py
if ($LASTEXITCODE) { throw 'Light storage tests failed' }
& {
    $old = $env:APPDATA, $env:LOCALAPPDATA, $env:TEMP, $env:TMP
    try {
        $env:APPDATA = $env:LOCALAPPDATA = $env:TEMP = $env:TMP = $scratch
        $check = (Resolve-Path tests/site/PackedLightCheck.gd).Path
        & $godot --headless --audio-driver Dummy --path $stage --log-file "$scratch\light.log" --script $check -- "$work\Estuary-light.site"
        if ($LASTEXITCODE) { throw 'Different light field' }
    } finally {
        $env:APPDATA, $env:LOCALAPPDATA, $env:TEMP, $env:TMP = $old
    }
}
```
