# Kiln Northbank Works · NB1

This private engineering kit targets iPhoneOS 17 or later on ARM64. Its app ID is org.kiln.practice.northbank. It keeps the working K5 app and profile separate. The baseline is 65009b2dce798205468b2624da43949f5022b351. The pre-exported Godot 4.8 project contains Northbank Works only.

Use an Apple silicon Mac with Xcode already configured, the iPhoneOS SDK, CMake 3.24+, Git, Python 3.9+ with venv and pip, and the usual macOS command-line tools. Extract once in a fresh private folder. Review build.sh, verify.py and source/tests/ios before running. From the folder containing build.sh run

    shasum -a 256 -c SHA256SUMS
    bash build.sh

The **offline** kit includes the six static library slices, the SCons wheel, and all seven pinned public dependency trees as Git object packs. It needs no editor, repository checkout, package registry or network downloads. The build installs SCons into a disposable Python environment only. The separate **compact** fallback fetches public pinned dependency revisions and the verified Godot 4.8 template archive. Only that fallback needs internet access. The compact build accepts KILN_IOS_TEMPLATE as an absolute path to the matching ios.zip to skip the large template download.

The script creates a new private temporary directory, builds the virtual Betaflight core and K5 extension, compiles a Release iPhoneOS app without signing, embeds Pilot.framework, compares the PCK and checks the finished archive. Return only Kiln-Northbank-NB1-unsigned.ipa and result.txt through the original private channel. Save both before discarding the temporary directory. Never sign, provision, publish, install or connect hardware. Do not change the source or replace this build with a Simulator target. If blocked, report the first failing command and a short diagnostic with private paths removed.

The source directory includes the native build inputs and the editable scene scripts for reference. The map, render data and imported resources are already in Xcode/Kiln.pck. Build-Firmware.ps1 supplies revision strings only. No PowerShell process runs. Source packs contain public Git objects with no local repository configuration. The virtual controller uses only in-memory state. The existing app-level Tango II Wi-Fi code handles radio input.

To check a returned build independently, keep this extraction intact and run

    python3 -B verify.py --ipa /path/to/Kiln-Northbank-NB1-unsigned.ipa

Compare its SHA-256 with the value in result.txt. This verifies archive structure, identity, platform, unsigned state and game payload. Trust in native code also depends on the builder. Successful compilation alone does not establish installation, flight performance or phone frame rate. This kit is for private engineering work only.
