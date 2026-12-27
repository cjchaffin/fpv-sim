"""Offline structural checks for the unsigned, device-only Kiln K5 IPA."""
import hashlib
from pathlib import Path, PurePosixPath
import plistlib
import struct
import sys
import zipfile

APP = "Payload/Kiln.app/"
PILOT = APP + "Frameworks/Pilot.framework/"


def check(condition, why):
    if not condition:
        raise ValueError(why)


def macho(data, filetype):
    magic, cpu, _, kind, count, total, _, _ = struct.unpack_from("<8I", data)
    check(magic == 0xFEEDFACF and cpu == 0x0100000C, "Expected thin ARM64 Mach-O")
    check(kind == filetype and total <= len(data) - 32, "Incorrect binary type or length")
    at = 32
    platforms = []
    for _ in range(count):
        code, size = struct.unpack_from("<II", data, at)
        check(size >= 8 and at + size <= 32 + total, "Invalid load command")
        check(code != 0x1D, "Unexpected code signature")
        if code == 0x32:
            check(size >= 24, "Invalid LC_BUILD_VERSION")
            platforms.append(struct.unpack_from("<I", data, at + 8)[0])
        at += size
    check(at == 32 + total and platforms == [2], "Expected physical iOS platform, not Simulator")


def inspect(path):
    with zipfile.ZipFile(path) as ipa:
        files = ipa.infolist()
        check(0 < len(files) < 10000 and sum(f.file_size for f in files) < 1024**3, "Unexpected size")
        names = set()
        for f in files:
            name = f.filename
            check(name not in names and "\\" not in name and ".." not in PurePosixPath(name).parts,
                  "Duplicate or ambiguous path")
            names.add(name)
            check(name == "Payload/" or name.startswith(APP), "Unexpected bundle contents")
            check(not (name.endswith(".mobileprovision") or "_CodeSignature" in name), "Unexpected provisioning or signature")
            check((f.external_attr >> 16) & 0o170000 != 0o120000, "Unexpected symlink")
        check(ipa.testzip() is None, "Archive integrity error")
        app = plistlib.loads(ipa.read(APP + "Info.plist"))
        check(app["CFBundleIdentifier"] == "org.kiln.practice", "Unexpected app ID")
        check(app["CFBundlePackageType"] == "APPL" and "iPhoneOS" in app["CFBundleSupportedPlatforms"], "Incorrect target")
        check("transmitter" in app.get("NSLocalNetworkUsageDescription", "").lower(), "Missing local transmitter permission description")
        exe = app["CFBundleExecutable"]
        check(exe and "/" not in exe and exe not in (".", ".."), "Invalid app executable")
        fw = plistlib.loads(ipa.read(PILOT + "Info.plist"))
        check(fw["CFBundleExecutable"] == "Pilot" and fw["CFBundlePackageType"] == "FMWK"
              and fw["CFBundleIdentifier"] == "org.kiln.practice.pilot", "Invalid flight framework")
        for entry, kind in ((APP + exe, 2), (PILOT + "Pilot", 6)):
            info = ipa.getinfo(entry)
            check(info.file_size < 384*1024*1024 and (info.external_attr >> 16) & 0o111, "Missing or invalid executable")
            macho(ipa.read(entry), kind)
        check(any(f.filename.endswith(".pck") and f.file_size for f in files), "Missing Godot game pack")
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest(), app.get("MinimumOSVersion", "unspecified")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 check_ipa.py Kiln-K5-unsigned.ipa")
    try:
        digest, minimum = inspect(sys.argv[1])
    except (OSError, ValueError, KeyError, struct.error, zipfile.BadZipFile, plistlib.InvalidFileException) as error:
        sys.exit("FAIL " + str(error))
    print("PASS archive structure and unsigned ARM64 iOS targets. Minimum OS", minimum)
    print("SHA256", digest)
    print("Signing, installation and flight on iPhone still require separate verification.")
