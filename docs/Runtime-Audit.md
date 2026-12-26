# Audit the virtual controller in a Win64 package

Set `$stage` to a local, finished package directory containing `Kiln.exe`, `kiln.dll`, `bf_flight.dll`, `Kiln.pck` and the matching companion archive. From the checkout, run the following commands with Python 3.10 or later.

```powershell
python -B tests/test_bridge_runtime.py
if ($LASTEXITCODE) { throw 'Controller audit tests failed' }
python -B tests/RuntimeCheck.py --stage "$stage" --strict-paths
if ($LASTEXITCODE) { throw 'Win64 runtime audit failed' }
```

The [tests](../tests/test_bridge_runtime.py) use synthetic strings and directory tables. The [auditor](../tests/RuntimeCheck.py) reads package bytes with the Python standard library. It never loads DLLs or opens a pilot profile. Keep the stage unchanged throughout inspection. Omitting `--strict-paths` makes detected source paths and symbol filenames advisory. All controller, platform and pack checks remain mandatory.

## Choose the matching pair

The host must export exactly `kiln_init`. The auditor identifies its binding automatically.

| Binding | Host requirement | Controller requirement |
| --- | --- | --- |
| Original direct import | One ordinary import of `bf_flight.dll` with the original 15 names | Exactly those 15 named exports |
| Direct import with virtual modes | Same contract plus `bf_step_mode` | Exactly those 16 named exports |
| Pinned opt-in | One read-only module stamp and no ordinary or delayed import of `bf_flight.dll` | Exactly the 16 names plus `bf_can_reload` and `bf_shutdown`, with a matching file digest |

No variant allows a delay import of the controller. The audit rejects repeated imports, ordinal controller imports, unnamed export slots, duplicate names or export indices, forwarded exports and missing targets. A package with both a controller stamp and a direct controller import fails.

## Read the opt-in stamp

The complete 290-byte record must fit within both the raw and mapped extents of one initialized, read-only, non-executable `.rdata` section of `kiln.dll`. The auditor checks for a single `KILN.BRIDGE.` marker in the host file. The fields are NUL-terminated ASCII strings in this order.

1. `KILN.BRIDGE.1`
2. `bf_flight.dll`
3. The 64 lowercase hexadecimal digits of the adjacent DLL's SHA-256 digest.
4. The 18 reviewed function names in ascending ASCII order, each appearing once.

One additional NUL ends the list. The audit compares the host's names against the reviewed interface, inspects the controller export table independently and hashes the full file. If the digest differs, confirm the controller build and rebuild its matching host. Keep the two binaries together. A matching pair establishes consistency only. Use the [package audit](../tests/PackageAudit.py) and the release's reviewed inputs to check provenance.

## Scope

The existing [runtime checks](RuntimeCheck.md) still cover the Windows dependency list, packed extension, remaps, terrain and matching App declaration. The result identifies the binding, the number of controller names and the Windows dependency count. Static inspection cannot establish which code runs, successful controller acquisition, return values from the ABI or reload checks, or clean shutdown. Test these separately in an isolated simulation.
