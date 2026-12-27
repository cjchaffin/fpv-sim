# Pilot data ownership on Windows

Each cooperating copy of Kiln claims its actual Godot user directory before accessing any pilot data. One copy can own a given directory on one Windows machine. Independent user directories can run concurrently.

**Close 0.2.0 and 0.3.0 before opening another version on the same account.** Those releases predate this guard. They can read and overwrite the same files while a newer build is running. This guard also cannot coordinate applications on another computer, including two independently synced copies of a save folder.

## Scope and lifetime

[Profiles.gd](../game/Profiles.gd) can copy a damaged file during restore and replace `hangar-v1.json`, its backup and temporary files during a save. It also duplicates controller images and layouts under `user://aircraft/`. [Firmware.inc](../src/Firmware.inc) opens the virtual controller and can trigger EEPROM and OSD writes. A check just before saving would miss a stale in-memory hangar, recovery work or a controller already opened elsewhere.

[ProfileLock.hpp](../src/ProfileLock.hpp) takes a UTF-8 absolute path. It opens the existing directory with metadata access, allows ordinary reads and writes to its contents and keeps the directory handle until shutdown. It never creates a directory or writes a sentinel. Windows [directory handles](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew) and [file identity information](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info) supply the volume serial and 128-bit file identifier. The same directory reached by different spellings therefore gives the same key.

A [Windows named mutex](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createmutexw) in the machine's [shared kernel namespace](https://learn.microsoft.com/en-us/windows/win32/termserv/kernel-object-namespaces) stores the claim. The key includes the directory identity and excludes the build version, username and path. The first successful creation keeps a noninheritable handle. If the name already exists, the contender closes its handles and reports a conflict immediately. There is no wait or recursive acquisition on the same thread. Closing the last handle releases the name. Windows also closes process handles on abnormal exit.

A missing directory, unsupported identity query, invalid path or inaccessible mutex stops startup. There is no retry loop or second storage location. This is cooperative ownership. It does not provide access control against unrelated software, repair interrupted writes or guarantee that a folder permits subsequent file creation.

## Startup and close contract

- Store one `kiln::ProfileLock` in [KilnCore](../src/Kiln.cpp) and bind a `lock_profile` method. Pass the UTF-8 bytes to `acquire`. An empty string grants ownership. Any other string is the reason to show the startup error.
- [Main.gd](../game/Main.gd) calls `core.lock_profile(OS.get_user_data_dir())` before any branch that can access the hangar or firmware, including read-back QA. Godot creates the directory at startup. The synthetic first-run fixture below verifies this on Windows.
- On failure, Main disables profile writes and remains on its boot page. The [notice](../game/HangarNotice.gd) closes directly on click, Esc or Enter. Window close bypasses `saves.store()` on that page. The denied path skips pilot restore, controller setup and input binding. Automated launches report `KILN_PROFILE_BLOCKED` and exit with code 9. The engine itself may create its own log or cache before game startup.
- On success, retain ownership through rebuilds, aircraft changes, stock demonstrations and Configurator disconnects. At shutdown, save and close the controller while the core still exists. Its member destructors then release ownership. A failed claim cannot release another holder.

## Controller image checks

[ControllerProfile.hpp](../src/ControllerProfile.hpp) selects the desktop reader for the [shared snapshot logic](../src/ControllerProfileSnapshot.hpp). Capture requires a nonempty `controller.eeprom`. Only missing `hd.osd` and `analog.osd` files can be skipped. Each present file is limited to 1 MiB. A failed open clears the selection. A failed tune refresh keeps the previous bytes, including both layouts. The `:demo:` path bypasses storage.

[The Windows reader](../src/ControllerProfileWin32.hpp) pins the existing directory and opens files for shared reading only. Practice holds separate before and after readers through the reset. An edit releases the comparison handles before committing a rename. An absent layout has no handle. The hangar owner still coordinates cooperating writers.

In an x64 Visual Studio developer PowerShell, set `$source` to the checkout root and use a fresh local scratch folder as the working directory with `TEMP` and `TMP` pointing there. Build each check with assertions enabled.

```powershell
foreach ($test in 'Snapshot','SnapshotWin32') {
    cl.exe /nologo /std:c++17 /EHsc /permissive- /utf-8 /W4 /WX "/I$source\src" "$source\tests\profiles\$test.cpp"
    if ($LASTEXITCODE) { throw "$test compile failed" }
    & ".\$test.exe"
    if ($LASTEXITCODE) { throw "$test failed" }
}
```

[Snapshot.cpp](../tests/profiles/Snapshot.cpp) uses only C++17 and synthetic in-memory data. [SnapshotWin32.cpp](../tests/profiles/SnapshotWin32.cpp) exercises the desktop binding with synthetic files, a Unicode path, simultaneous readers, blocked writes and deletion, recovery and size limits.

## Reproduce the isolated checks

In a Windows x64 Visual Studio developer PowerShell at the repository root, use an absolute `KILN_PROFILE_SCRATCH` path in the current thread's local work folder. `KILN_GODOT` can point to the Godot 4.8 console executable for the optional first-run probe. The test creates fresh synthetic folders and never opens an installed game or a real pilot save.

```powershell
$source = (Get-Location).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:KILN_PROFILE_SCRATCH ("ownership-" + [guid]::NewGuid().ToString('N')))
$oldTemp = $env:TEMP
$oldTmp = $env:TMP
Push-Location $run.FullName
try {
    $env:TEMP = $run.FullName
    $env:TMP = $run.FullName
    cl.exe /nologo /MT /EHsc /std:c++17 /permissive- /utf-8 /O2 /W4 /WX "/I$source\src" "$source\tests\profiles\Owner.cpp"
    if ($LASTEXITCODE) { throw 'Ownership helper compile failed' }
    $options = @()
    if ($env:KILN_GODOT) { $options += @('--godot', $env:KILN_GODOT) }
    python -B "$source\tests\profiles\check.py" --helper .\Owner.exe --scratch $run.FullName @options
    if ($LASTEXITCODE) { throw 'Ownership check failed' }
} finally {
    Pop-Location
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
}
```

The [Python runner](../tests/profiles/check.py) accepts `--peer` for a second compilation of [Owner.cpp](../tests/profiles/Owner.cpp). For MinGW-w64, build with C++17 and `-municode` for its wide entry point. Only helper processes started by the runner are terminated during the forced-close checks.

### Development verification

MSVC 14.44 and MinGW-w64 GCC 16.2 on Win64 passed the following checks together.

| Scenario | Observation |
| --- | --- |
| Two cores on the same thread, including a repeated claim | Second claims failed. The rejected instance could claim after destruction of the first. |
| Rejected open loop | 1,024 busy attempts per helper left the process handle count unchanged. |
| Same directory through six path forms | Forward slashes, case variation, dot segments, the extended Windows path and the ordinary spelling all conflicted. |
| Independent user directory | A second directory with the same final name opened while the first remained held. |
| Concurrent launches | Four groups of 12 contenders yielded one holder apiece. Two ordinary exits and two forced exits each allowed immediate reacquisition. |
| Data integrity | Arbitration preserved fixture bytes and modification times. A holder could replace hangar, EEPROM and OSD files. A refused contender left the replacements intact. |
| First run | A minimal Godot 4.8 headless project found the correct user directory before SceneTree initialization completed with empty, missing and Unicode APPDATA roots. |

For the integrated game check, hold a synthetic root with `Owner.exe hold <absolute folder>` and keep its input pipe open. Launch a game build with the same isolated APPDATA. Verify its denial path without entering the flight loop, compare the pilot files, then send `release` followed by a newline to the helper. A subsequent launch should load the existing hangar. Distinguish these native and minimal-engine checks from actual packaged UI verification.
