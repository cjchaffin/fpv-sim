# Kiln inputs and credits

This inventory describes the full Windows build. The [public repository](https://github.com/cjchaffin/fpv-sim) contains source, selected art, notices, tests, tools and project documentation. The executable, PCK, DLLs, App ZIP, private build records, pilot profiles, telemetry and local dashboard reports stay off the public branch. Compiler caches, generated editor data and scene bakes stay in scratch. [Build instructions](Building.md) cover the pinned tools and [architecture](Architecture.md) covers how the parts fit together.

## What the pilot sees and hears

| Material | Origin and evidence |
|---|---|
| Northbank Works | Original, seeded [district geometry](../tools/site/generate.py). The generator writes the static mesh and collision data to `Northbank.site`, [vegetation](../tools/site/botany.py) to a generated canopy texture and [ground details](../tools/site/grounds.py) to a ground map. [Skylight](../tools/site/Skylight.cpp) bakes the light volume. The generated files enter the PCK. |
| Tideway Docks, Red Mesa and Meridian Plaza | Original procedural geometry for the [port](../tools/site/tideway.py), [canyon](../tools/site/mesa.py) and [city](../tools/site/meridian.py). [Location generation](../tools/site/locations.py) uses seed 198604 for the stock release. It builds the sites, launch metadata and collision probes. Each site has its own light bake. The [water surface](../game/site/Water.gdshader) is a shader over solid collision. |
| Violet City | [Issue 4](https://github.com/cjchaffin/fpv-sim/issues/4) requested a neon rooftop dive and a repeatable low route. Kiln’s [original generator](../tools/site/violet.py) builds the towers, bridge, train, market, rings, signs and flight gaps. [Night lighting](../game/site/Night.gd) and [road reflections](../game/site/Weather.gdshader) run in Godot. The reference project supplied no code, meshes, media or music. |
| Eleven guided flights | The [stock input tapes](../game/lines/) contain synthetic stick commands and cues. Each demonstration runs through the virtual flight controller and the collision model. The [route audit](Route-Contacts.md) compares simulated endpoints. No pilot recording or physical aircraft data enters these flights. |
| Surface, vegetation and sky inputs | 45 JPG maps and one HDR sky from 17 [Poly Haven](https://polyhaven.com/license) works under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). [Artist and file ledger](../licenses/Poly-Haven.txt) lists each creator, source page and SHA-256. The record covers the asset files, excluding website content. |
| Menu background | [Afterglow.png](../game/Afterglow.png) was generated with OpenAI from a text-only Kiln concept, according to its contributing developer. The developer reported no private or third-party image inputs. The audit pins this file's bytes. |
| Aircraft and flight sound | [Bench geometry](../game/aircraft/BenchGeometry.gd) and the [quad](../game/aircraft/Quad.gd) use project code and [estimated part data](Catalog.md). [Rotor synthesis](../src/Sound.hpp) computes motor, wake, wind and collision sound from flight state. There are no imported music or sample files. [Audio assumptions](Audio.md) describe the estimates. |
| Interface type | Four Barlow and Barlow Condensed faces, version 1.408, and IBM Plex Mono Medium 2.3. The font name tables identify [OFL 1.1](https://openfontlicense.org/open-font-license-official-text/). Keep the [Barlow](../licenses/barlow_OFL.txt) and [IBM Plex](../licenses/ibmplexmono_OFL.txt) credits. |
| Controller glyphs | The analog Betaflight Configurator MAX7456 font and the [HD glyph set](../firmware/licenses/libfpv-HD-OFL.txt) from libfpv are embedded in the controller. Their sources and separate terms are in the [firmware notice](../firmware/licenses/NOTICE.txt). |

## What runs

- **Kiln.exe** matches the [Godot 4.8 stable](https://github.com/godotengine/godot/releases/tag/4.8-stable) Win64 release template. Keep the [MIT notice](../licenses/Godot-LICENSE.txt) and [engine component credits](../licenses/Godot-COPYRIGHT.txt) together. See [Godot licensing](https://godotengine.org/license/).
- **kiln.dll** contains the C++ host, the [godot-cpp 10.0.1 bindings](https://github.com/godotengine/godot-cpp/tree/7d69bf214ce5f4bd2a75ce9047f606bdd536e679) under [MIT](../licenses/godot-cpp.txt), and statically linked MSVC runtime code. [build.py](../tools/build.py) links against the separate virtual controller.
- **bf_flight.dll** uses the simulation implementation of [libfpv 1.13.3](https://github.com/hammerill/libfpv/tree/b571cf8322ff321ad8a119b5734130293e736202), AJ92 SimITL and AJ92 Betaflight 2025.12.0 beta. The full library identifies GPL-3.0-or-later. The MIT option covers designated files only. [Source pins and notices](../firmware/licenses/NOTICE.txt) cover the forks, fmt, libwebsockets, Zstandard, dyad, Open Location Code, SimplexNoise, MinGW-w64, GCC runtime and WinPthreads. [Controller proof](Firmware-Proof.md) describes the local changes.
- **Betaflight-App.zip** is a separate, optional [browser build](Companion.md). The pinned [2026.12.2 App](https://github.com/betaflight/betaflight-app/tree/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a) supplies its GPL license and two [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) model credits. [Companion credits](../licenses/Companion.txt) identify the authors, [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) Open Sans webfonts, [Lucide and Feather icons](https://lucide.dev/license) and [dependency notices](../licenses/App/Dependencies.txt). These assets belong to the App.

For the App review, an isolated build enabled [Vite's license report](https://vite.dev/config/build-options.html#build-license) at the pinned revision. All 83 reported browser modules matched the [package lock](https://github.com/betaflight/betaflight-app/blob/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a/package-lock.json). Of the ZIP's 411 static files, 410 matched byte for byte. Adding the report changed the service worker, which Kiln withholds. The audit also compared all 12 webfonts to their source files and 45 embedded icons to the installed Lucide data. The report itself stays in scratch.

[Additional runtime notices](../licenses/Runtime.txt) preserve the original terms from [Betaflight printf](https://github.com/AJ92/betaflight/blob/7bd98d801061575fa24cdb1fb1e468a0294eceda/src/main/common/printf.c), [MCUFont decoding](https://github.com/warmcat/libwebsockets/blob/f69835e09c2c2baeb90264066a015330ec2f72b9/lib/misc/dlo/dlo-font-mcufont.c) and [uPNG](https://github.com/warmcat/libwebsockets/blob/f69835e09c2c2baeb90264066a015330ec2f72b9/lib/misc/upng.c). They also credit the OSD symbols, [Zstandard threading and xxHash](https://github.com/facebook/zstd/tree/f8745da6ff1ad1e7bab384bd1f9d742439278e99/lib/common). A scratch link map using the object files for controller build `20db87cb` confirmed these compiled sources. The object cache also contained optional libfpv tests and client components outside the DLL.

## Repeat the checks

Run from a trusted source checkout with Python 3.10 or later. The [audit](../tests/PackageAudit.py) reads files without extracting, launching or rewriting the game.

```powershell
python -B tests/PackageAudit.py
python -B tests/PackageAudit.py --stage "$work\stage\$id" --record "$work\out\$id.json"
python -B tests/PackageAudit.py --package "outputs\Play\0.3.0"
```

Use the same local `$work` and export ID `$id` as the build. The source check compares reviewed notices, selected artwork and pinned build references. The full-stage check verifies the expected file set, clean resource names, Godot pack contents, native library markers and one of the two reviewed App archives. With `--record`, it also checks each original export input, staged file, copied DLL and the generated companion digest against the sidecar and current source. A source edit after export can fail this comparison.

The stage and package inventory allows up to 576 MiB for the root `Kiln.pck` to accommodate the nine-map build. The 512 MiB file ceiling remains in place for other files and export inputs. Stricter per-format limits still apply.

A promoted folder needs its flight card and complete checksum list. The exact historical 0.3.0 manifest selects its original 22 notices and 162 packed resources. The later App and runtime credit additions bring the current set to 25 notices. For other builds, use the corresponding source revision and review any new asset or dependency before updating the audit pins.

**Before external distribution**, ask the owner to settle terms for original project material. This snapshot has no project-wide license file. Review the combined work, source availability including local modifications, compiler runtime terms, App assets and branding. Checksums identify reviewed files. They provide neither release signatures nor a legal determination.
