# Saved aircraft from 0.5 and 0.6

The 0.7 reader reopened both synthetic **32-aircraft** hangars. Saving immediately preserved the bytes and modification times of the primary and its distinct backup. After changing video kits, the original primary became the backup. A second process restored the selected aircraft, both kits and the individual camera views. Its unchanged save left both files intact.

This regression covers version 1 storage. It uses the [profile reader and writer](../game/Profiles.gd), [part transactions](../game/aircraft/BuildEdit.gd) and [kit memory](../game/catalog/Kit.gd) in tiny headless Godot projects. The runner uses opaque marker files to test copying and retention. No controller library reads them. Firmware tune semantics, menu behavior and packaged builds have separate tests.

## Reproduce

Use Windows, Python 3.10 or later and the portable Godot 4.8 console executable beside its companion. Set `SCRATCH` to an absolute local directory outside the checkouts and `GODOT` to the console executable. From the project root run

```bat
python -B tests\profiles\parts_upgrade.py --scratch "%SCRATCH%" --godot "%GODOT%"
```

The [runner](../tests/profiles/parts_upgrade.py) creates a fresh directory and private user data for each source version. The [fixture](../tests/profiles/PartsUpgrade.gd) reconstructs explicit historical fields. Both synthetic generations must match the full SHA-256 fingerprints recorded from the earlier writers. This default mode needs no old checkouts or existing hangar.

To verify the original writers directly, optionally add `--v05 "%SOURCE05%" --v06 "%SOURCE06%"` with the two earlier source roots. The runner copies only five scripts from each one. It validates their hashes before executing that writer in a separate project. The fixture and all subsequent checks remain identical. Neither mode starts the game or uses an editor import.

Expect four `PARTS_UPGRADE PASS` lines and one `PARTS_DISK PASS` line per version. Logs, private profiles and the exact staged scripts remain under the printed directory.

## What the checks cover

- **Legacy save.** All 47 previous slot and part ID pairs appear across each 32-aircraft fleet. The final row is active. Aircraft IDs, names, colors, parts, controller history, rates, Match inputs, output caps and mode assignments survive. The global lens-effect switch is independent of each aircraft's tilt, field of view and per-camera history. Version 0.5 defaults to daylight option zero. Version 0.6 retains option two.
- **Edits.** Every aircraft receives the new HD and analog kits with distinct camera views. Replacing onboard video equipment clears matched mass and keeps pack inputs. A separate hangar exercises all 21 added components, including a linked 4S pack and two explicit pack changes. These changes clear the old pack inputs while preserving the kits. Python checks the serialized JSON independently of the reader.
- **Damaged fields.** Invalid optional rows leave the aircraft selectable. A bad kit is discarded as a unit. Valid Match fields survive alongside invalid ones. Camera history accepts whole numeric tilt and field-of-view pairs in 0–60° and 75–150°. Strings, fractions, booleans, malformed arrays and out-of-range entries fall back to the lens defaults. The separate live tilt and field-of-view fields retain their earlier conversion and clamping behavior. A 33-row primary recovers all 32 aircraft from the preceding backup and preserves the rejected bytes separately.
- **Copy and rollback.** The 32-aircraft limit blocks a further copy. From a separate 31-row hangar, both ordinary and fresh copies exercise cancel, an obstructed staging path, a Windows reader blocking final replacement, and a successful retry. A failed final replacement can leave an uncommitted `.new` file. A new reader ignored that file, restored the committed 31 rows and selected the original aircraft. Successful retry consumed the staging file. The tests check both committed generations, the original object, options, candidate cleanup, copied marker contents and the absence of orphan folders.
- **Storage isolation.** Each fleet has 16 synthetic aircraft directories containing three distinct marker files at the expected sizes. All 96 original marker files across the two fleets retained their bytes and modification times. A successful ordinary copy duplicates its three markers. A fresh copy starts with an empty directory, default output cap and unassigned modes.

## Recorded run

Godot 4.8 stable `6b1d9928d` on Win64 passed 643 initial reader checks, 195 edit checks and 1,130 reopen and recovery checks **per source version**. Each real writer passed six additional fixture checks. The standalone reconstruction passed three additional checks per version. The two paths produced identical primary and backup inputs and identical upgraded video manifests.

| Source | Writer SHA-256 prefix | Original primary | Earlier backup | Upgraded primary |
| --- | --- | --- | --- | --- |
| 0.5.0 | `EFBF3A5D7BCF391B` | `0E6C19C9DBF48C8B` | `39675EB512A95407` | `8C5ECD2C24EA3994` |
| 0.6.0 | `17A9491B463881BE` | `FC174ADE73E6D0A6` | `62D5C7C71C197197` | `4811E8D903E7CE59` |

The 0.7 scripts in this run had SHA-256 prefixes `64F930A7909AA5F5` for Profiles, `EDA71285EA662ABA` for Kit and `DCD88F79BFFF8F99` for BuildEdit. These fingerprints describe the tested source snapshot.

