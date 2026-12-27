"""Assemble a private Northbank-only Apple kit from verified local inputs.

No repository history, environment, checkout state or generated editor cache
is copied. All staging is in a new directory outside the source checkout.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import plistlib
import re
import shutil
import zipfile

import shared
from kit import verify

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "tools/ios/kit"
BUILD = "Kiln-Northbank-NB4-R1"
NATIVE = """
firmware/bf_flight.cpp firmware/bf_flight.h firmware/bf_access.c
firmware/BfTargets.cmake firmware/Build-Firmware.ps1
src/Sound.hpp src/flight/Turtle.hpp tests/ios/VirtualTune.hpp
src/flight/Flight.hpp src/flight/PadRest.hpp src/world/Collision.hpp src/radio/Input.hpp
tests/flight/K5.hpp tests/ios/Pilot.cpp tests/ios/RadioGate.hpp tests/ios/ci.sh
tests/ios/extension.sh tests/ios/native.sh tests/ios/xcode.sh tests/ios/embed.sh
tests/ios/pinned.py tests/ios/prepare.py tests/ios/stage_core.py tests/ios/core.cmake
tests/ios/probe.c tests/ios/replay.c tests/ios/network.h
game/input/UdpJoystick.gd game/site/Boundary.gd game/fonts/BarlowCondensed-Bold.ttf
""".split()
SCENE = {"export_presets.cfg", "kiln.svg", "main.tscn", "project.godot"} | verify.SHADERS | {
    name + ".gd" for name in verify.SCRIPTS - {"Boundary", "NorthbankBuild", "UdpJoystick"}}
SCENE = {name for name in SCENE if "/" not in name}
NOTICES = "Godot-COPYRIGHT.txt Godot-LICENSE.txt godot-cpp.txt barlow_OFL.txt Poly-Haven.txt".split()
FIRMWARE = "GPL-3.0.txt libfpv-MIT.txt fmt.txt zstd.txt Open-Location-Code.txt SimplexNoise.txt".split()
XCODE = {
    "Kiln.pck", "PrivacyInfo.xcprivacy", "Kiln/dummy.cpp", "Kiln/dummy.h", "Kiln/dummy.swift",
    "Kiln/export_options.plist", "Kiln/Kiln-Info.plist", "Kiln/Kiln.entitlements",
    "Kiln/Launch Screen.storyboard", "Kiln/dylibs/empty", "Kiln/en.lproj/InfoPlist.strings",
    "Kiln.xcodeproj/project.pbxproj", "Kiln.xcodeproj/project.xcworkspace/contents.xcworkspacedata",
    "Kiln.xcodeproj/xcshareddata/xcschemes/Kiln.xcscheme",
    "AccessKit.xcframework/Info.plist", "Kiln.xcframework/Info.plist", "MoltenVK.xcframework/Info.plist",
    "Kiln/Images.xcassets/AppIcon.appiconset/Contents.json", "Kiln/Images.xcassets/AppIcon.appiconset/sizes",
    "Kiln/Images.xcassets/SplashImage.imageset/Contents.json",
    "Kiln/Images.xcassets/SplashImage.imageset/splash@2x.png",
    "Kiln/Images.xcassets/SplashImage.imageset/splash@3x.png",
}
LIBS = {f"{fw}.xcframework/ios-arm64{arch}/lib{lib}.a"
        for fw, lib, sim in (("Kiln", "godot", "_x86_64"), ("MoltenVK", "MoltenVK", "_x86_64"),
                             ("AccessKit", "accesskit", ""))
        for arch in ("", sim + "-simulator")}


def copy_file(path, dest):
    verify.require(path.is_file() and not path.is_symlink(), "Expected input " + path.name)
    dest.parent.mkdir(exist_ok=True, parents=True)
    if path.suffix in (".sh", ".py", ".gd", ".gdshader", ".gdshaderinc"):
        dest.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    else:
        shutil.copyfile(path, dest)


def files(root):
    for path in sorted(root.rglob("*")):
        verify.require(not path.is_symlink(), "Symlink in staging")
        if path.is_file():
            name = path.relative_to(root).as_posix()
            verify.require(verify.safe(name), "Invalid staged file name")
            yield name, path


def write_project(root, opt, offline):
    project = root / "Xcode"
    found = set()
    libraries = {}
    for name, path in files(opt.xcode):
        if name in LIBS:
            libraries[name] = verify.sha(path)
            if not offline:
                continue
        elif name in XCODE:
            found.add(name)
        elif not re.fullmatch(r"Kiln/Images\.xcassets/AppIcon\.appiconset/Icon-\d+(-\d+)?\.png",name):
            # The official template also expands unused visionOS camera
            # placeholders. They have no reference in the iPhone project.
            if re.fullmatch(r"libgodot_camera\.visionos\.(release|debug)\.xcframework/.*", name):
                continue
            raise ValueError("Unexpected Xcode file " + name)
        copy_file(path, project / name)
    verify.require(found == XCODE and set(libraries) == LIBS, "Incomplete Xcode export")
    info = project / "Kiln/Kiln-Info.plist"
    plist = plistlib.loads(info.read_bytes())
    plist["NSLocalNetworkUsageDescription"] = verify.RADIO
    info.write_bytes(plistlib.dumps(plist, sort_keys=False))
    # A compact kit must be able to restore these exact libraries by name.
    template = opt.apple / "ios.zip"
    verify.require(verify.sha(template) == verify.TEMPLATE, "Wrong iOS template")
    with zipfile.ZipFile(template) as z:
        for name, value in libraries.items():
            original = name.replace("Kiln.xcframework", "libgodot.ios.release.xcframework")
            verify.require(verify.digest(z.read(original)) == value, "Unexpected static archive")
    return libraries


def write_sources(root, opt, offline):
    for path in NATIVE + ["tests/ios/app/" + x for x in sorted(SCENE)]:
        copy_file(ROOT / path, root / "source" / path)
    copy_file(opt.bake / "NorthbankBuild.gd", root / "source/tests/ios/app/NorthbankBuild.gd")
    shared.stage(root / "source/tests/ios/app")
    for path in NOTICES:
        copy_file(ROOT / "licenses" / path, root / "licenses" / path)
    for path in FIRMWARE:
        copy_file(opt.notices / path, root / "licenses/Firmware" / path)
    for path in ("verify.py", "build.sh", "README.md"):
        copy_file(KIT / path, root / path)
    wheel = "scons-4.9.1-py3-none-any.whl"
    copy_file(opt.apple / wheel, root / "inputs" / wheel)
    index = opt.apple / "inputs/sources.json"
    copy_file(index, root / "inputs/sources.json")
    for item in json.loads(index.read_text("utf8")):
        pin = item["revision"]
        verify.require(re.fullmatch("[0-9a-f]{40}", pin) and
                       re.fullmatch(r"https://github.com/[\w-]+/[\w-]+\.git", item["url"]), "Public source pin")
        if offline:
            copy_file(index.parent / (pin + ".pack"), root / "inputs" / (pin + ".pack"))


def archive(root):
    dest = root.with_suffix(".zip")
    with zipfile.ZipFile(dest, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, path in files(root):
            info = zipfile.ZipInfo(root.name + "/" + name, (2026, 12, 27, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            info.compress_type = (zipfile.ZIP_STORED if path.suffix in (".whl", ".pck", ".pack", ".png")
                                  else zipfile.ZIP_DEFLATED)
            with z.open(info, "w") as out, path.open("rb") as data:
                shutil.copyfileobj(data, out, 1024*1024)
    with zipfile.ZipFile(dest) as z:
        verify.require(z.testzip() is None, "Archive integrity")
    print(verify.sha(dest), dest.name, dest.stat().st_size, flush=True)


def assemble(opt):
    opt.out = opt.out.resolve()
    verify.require(ROOT not in (opt.out, *opt.out.parents), "Keep staging outside the checkout")
    opt.out.mkdir(parents=True)
    for mode in verify.MODES:
        root = opt.out / (BUILD + "-" + mode)
        root.mkdir()
        offline = mode == "offline"
        libraries = write_project(root, opt, offline)
        write_sources(root, opt, offline)
        spec = dict(mode=mode, build="NB4-R1", base=verify.REVISION, app=verify.ID, sdk="iphoneos",
                    platform="arm64", minimum="17.0", engine="4.8-stable",
                    pack=verify.sha(root / "Xcode/Kiln.pck"),
                    map=verify.sha(opt.bake / "Northbank.nbk"), libraries=libraries)
        (root / "build.json").write_bytes((json.dumps(spec, indent=2, sort_keys=True) + "\n").encode())
        manifest = "".join(f"{verify.sha(path)}  {name}\n" for name, path in files(root))
        (root / "SHA256SUMS").write_bytes(manifest.encode())
        verify.verify(root, spec)
        archive(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("xcode", "bake", "apple", "notices", "out"):
        parser.add_argument("--" + field, required=True, type=Path)
    assemble(parser.parse_args())
