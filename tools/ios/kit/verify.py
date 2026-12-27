"""Read-only verifier for the private Northbank NB4-R1 engineering kit and unsigned IPA."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import plistlib
import re
import struct
import sys
import zipfile

BASE = Path(__file__).resolve().parent
ID = "org.kiln.practice.northbank4"
REVISION = "232be5ab176c68e0b530d3c42b8b6f1fe8077bfd"
APP = "Payload/Kiln.app/"
FW = APP + "Frameworks/Pilot.framework/"
RADIO = "Kiln connects to your selected Wi-Fi transmitter for local flight controls."
MODES = ("offline", "compact")
SCRIPTS = {"Boundary", "NorthbankBuild", "UdpJoystick", "check", "main", "northbank",
           "pads", "quality", "radio_check", "radio_menu", "sticks", "transmitter",
           "deck", "osd", "profile", "rotors", "session", "aircraft/ModesView", "catalog/Catalog",
           "catalog/Fleet", "catalog/PartsData", "practice/Ghost", "practice/Library", "practice/Recording",
           "practice/Spots", "race/Course", "race/GateRenderer", "race/RaceLoop", "race/StockCourses", "site/World"}
SHADERS = {"works.gdshader", "yard.gdshader", "leaves.gdshader", "light.gdshader",
           "daylight.gdshaderinc", "practice/Ghost.gdshader"}
TEMPLATE = "03c70ecf0ae27885ca93ce942e74dd4c0d5f7354370f7fa2152ba68c24174d1e"
WHEEL = "d2db1a22eb6039e97cbbb0106f18f435af033d0aad190299c9688378e2810a5e"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe(name):
    return (0 < len(name) <= 1024 and "\\" not in name and ":" not in name and
            not name.startswith("/") and all(x not in ("", ".", "..") for x in name.split("/"))
            and all(ord(c)>=32 for c in name))


def pack(data, expected_map):
    f = io.BytesIO(data)
    head = struct.unpack("<4s5I2Q", f.read(40))
    require(head[:-1] == (b"GDPC",4,4,8,0,2,112) and head[-2]<head[-1]<len(data), "Expected Godot 4.8 PCK")
    base, directory = head[-2:]
    f.seek(directory)
    count, = struct.unpack("<I",f.read(4))
    require(count == 77,"Unexpected PCK resource count")
    records, seen = [], set()
    for _ in range(count):
        size, = struct.unpack("<I",f.read(4))
        require(0<size<=1024 and size%4==0,"Invalid resource path length")
        name = f.read(size).rstrip(b"\0").decode("ascii")
        offset,length,checksum,flags = struct.unpack("<QQ16sI",f.read(36))
        require(safe(name) and name.lower() not in seen and not flags,"Invalid or duplicate PCK resource")
        seen.add(name.lower())
        require(length>0 and base+offset+length<=directory,"Invalid PCK record")
        records.append((base+offset,length,name,checksum))
    require(f.tell()==len(data),"Trailing PCK directory bytes")
    end = base
    contents = {}
    for start,length,name,checksum in sorted(records):
        require(start==((end+15)&~15),"PCK gap or overlap")
        end = start+length
        buf = data[start:end]
        require(hashlib.md5(buf, usedforsecurity=False).digest()==checksum,"PCK checksum mismatch "+name)
        contents[name] = buf
    names = set(contents)
    require({x[:-4] for x in names if x.endswith(".gdc")}==SCRIPTS,"Unexpected compiled scripts")
    for script in SCRIPTS:
        require(contents[script+".gdc"].startswith(b"GDSC") and script+".gd.remap" in names,
                "Missing compiled resource "+script)
    expected = {"project.binary","main.tscn.remap","Northbank.nbk","kiln.svg","kiln.svg.import",
                "BarlowCondensed-Bold.ttf.import",".godot/uid_cache.bin",".godot/global_script_class_cache.cfg"}
    expected.update(SHADERS)
    expected.update(s+suffix for s in SCRIPTS for suffix in (".gdc",".gd.remap"))
    for name in ("main.tscn.remap","kiln.svg.import","BarlowCondensed-Bold.ttf.import"):
        matches = re.findall(rb'^path(?:\.\w+)?="res://([^"]+)"',contents[name],re.M)
        require(len(matches)==1 and matches[0].startswith(b".godot/"),"Expected one imported resource for "+name)
        expected.add(matches[0].decode())
    require(names==expected,"Unexpected or missing resources "+str(names^expected))
    m = contents["Northbank.nbk"]
    require(m.startswith(b"KNB2") and digest(m)==expected_map,"Northbank digest mismatch")
    return count


def macho(blob, kind):
    magic,cpu,_,actual,count,total,_,_ = struct.unpack_from("<8I",blob)
    require(magic==0xFEEDFACF and cpu==0x0100000C and actual==kind,"Expected thin ARM64 Mach-O")
    require(0<count<5000 and total<=len(blob)-32,"Invalid load command table")
    at = 32
    platforms = []
    install = []
    for _ in range(count):
        cmd,size = struct.unpack_from("<II",blob,at)
        require(size>=8 and at+size<=32+total,"Invalid Mach-O load command")
        require(cmd!=0x1D,"Unexpected code signature")
        if cmd==0x32:
            require(size>=24,"Invalid LC_BUILD_VERSION")
            platform, minimum = struct.unpack_from("<II",blob,at+8)
            require(minimum>>16==17,"Unexpected iOS deployment target")
            platforms.append(platform)
        if cmd==0xD:
            offset, = struct.unpack_from("<I",blob,at+8)
            require(24<=offset<size,"Invalid dynamic library ID")
            install.append(blob[at+offset:at+size].split(b"\0")[0])
        at += size
    require(at==32+total and platforms==[2],"Expected physical iOS rather than Simulator")
    if kind==6:
        require(install==[b"@rpath/Pilot.framework/Pilot"],"Pilot install name")
        for symbol in (b"_kiln_init\0",b"_bf_step\0",b"_bf_step_mode\0",b"_bf_get_settings\0"):
            require(symbol in blob,"Missing native entry symbol")


def inspect_ipa(path, spec):
    with zipfile.ZipFile(path) as z:
        records = z.infolist()
        require(0<len(records)<10000 and sum(f.file_size for f in records)<1024**3,"Unexpected IPA size")
        seen = set()
        for f in records:
            name = f.filename
            canonical = name.rstrip("/").lower()
            require(safe(name.rstrip("/")) and canonical not in seen,"Duplicate or unsafe IPA member")
            seen.add(canonical)
            require(name=="Payload/" or name.startswith(APP),"Files outside Kiln application")
            require(not (canonical.endswith(".mobileprovision") or "_codesignature" in canonical),
                    "Unexpected provisioning or signature")
            require((f.external_attr>>16)&0o170000!=0o120000 and not f.flag_bits&1,"Unexpected link or encryption")
        require(z.testzip() is None,"Archive integrity error")
        app = plistlib.loads(z.read(APP+"Info.plist"))
        fw = plistlib.loads(z.read(FW+"Info.plist"))
        require(app["CFBundleIdentifier"]==ID and app["CFBundlePackageType"]=="APPL","Incorrect app identity")
        require(app["CFBundleShortVersionString"]=="1.0.5","Incorrect NB4-R1 version")
        require(app["CFBundleDisplayName"]=="Kiln NB4","Wrong app display name")
        require(any("Landscape" in x for x in app.get("UISupportedInterfaceOrientations",[])),
                "Expected landscape UI")
        require("iPhoneOS" in app["CFBundleSupportedPlatforms"] and
                app["MinimumOSVersion"].split(".")[0]=="17","Incorrect device platform or minimum")
        require(app.get("NSLocalNetworkUsageDescription")==RADIO,"Wi-Fi permission text missing")
        require(app["CFBundleExecutable"]=="Kiln" and fw["CFBundleIdentifier"]==ID+".pilot"
                and fw["CFBundleExecutable"]=="Pilot" and fw["CFBundlePackageType"]=="FMWK","Framework identity")
        for member,kind in ((APP+"Kiln",2), (FW+"Pilot",6)):
            item = z.getinfo(member)
            require(item.file_size<384*1024*1024 and (item.external_attr>>16)&0o111,"Executable missing or invalid")
            macho(z.read(item),kind)
        require([f.filename for f in records if f.filename.lower().endswith(".pck")]==[APP+"Kiln.pck"],
                "Expected exactly one Northbank game pack")
        data=z.read(APP+"Kiln.pck")
        require(digest(data)==spec["pack"],"The game pack changed")
        pack(data,spec["map"])
        return sha(path),digest(z.read(FW+"Pilot"))


def project(path, spec, complete=True):
    conf=(path/"Kiln.xcodeproj/project.pbxproj").read_text("utf8")
    for token in ("PRODUCT_BUNDLE_IDENTIFIER = "+ID+";",'INFOPLIST_KEY_CFBundleDisplayName = "Kiln NB4";',
                  "IPHONEOS_DEPLOYMENT_TARGET = 17.0;","MARKETING_VERSION = 1.0.5;","Kiln.pck in Resources"):
        require(token in conf, "Incorrect Xcode settings "+token)
    require("shellScript" not in conf and "C:/" not in conf and "C:\\" not in conf,"Unexpected project path or script")
    info=plistlib.loads((path/"Kiln/Kiln-Info.plist").read_bytes())
    require(info.get("NSLocalNetworkUsageDescription")==RADIO,"Missing transmitter permission")
    require(any("Landscape" in x for x in info.get("UISupportedInterfaceOrientations",[])),"Expected landscape UI")
    data=(path/"Kiln.pck").read_bytes()
    require(digest(data)==spec["pack"],"Unexpected Xcode PCK")
    n=pack(data,spec["map"])
    require(len(spec["libraries"])==6,"Expected the Godot, MoltenVK and AccessKit slices")
    if complete:
        for name, expected in spec["libraries"].items():
            require(safe(name) and sha(path/name)==expected,"Wrong Xcode library "+name)
    return n


def source_inputs(root, spec):
    source = root / "source"
    build = (source/"tests/ios/app/NorthbankBuild.gd").read_text("utf8")
    require('const SHA256 := "'+spec["map"]+'"' in build, "Wrong compiled map identity")
    fw = (source/"firmware/Build-Firmware.ps1").read_text("utf8")
    extension = (source/"tests/ios/extension.sh").read_text("utf8")
    pins = dict(re.findall(r"'(\w+)' = '([0-9a-f]{40})'",fw))
    pins["libfpv"] = re.findall(r"\$pin = '([0-9a-f]{40})'",fw)[0]
    pins["godot-cpp"] = re.findall(r"godot-cpp\.git ([0-9a-f]{40})",extension)[0]
    entries = json.loads((root/"inputs/sources.json").read_text("utf8"))
    require(len(entries)==len(pins)==7 and {i["name"]:i["revision"] for i in entries}==pins,
            "Dependency pins do not match the build scripts")
    for item in entries:
        require(re.fullmatch(r"https://github.com/[\w-]+/[\w-]+\.git",item["url"]),"Unexpected source URL")
        if spec["mode"]=="offline":
            path=root/"inputs"/(item["revision"]+".pack")
            require(path.stat().st_size==item["size"] and sha(path)==item["sha256"],"Altered source pack")


def verify(root, spec):
    mode = spec["mode"]
    require(mode in MODES and spec["build"]=="NB4-R1" and spec["base"]==REVISION and spec["app"]==ID
            and spec["platform"]=="arm64" and spec["sdk"]=="iphoneos","Unsupported kit")
    checked=set()
    for line in (root/"SHA256SUMS").read_text("utf8").splitlines():
        value,name=line.split("  ",1)
        require(safe(name) and name not in checked and not (root/name).is_symlink(),"Invalid manifest path")
        checked.add(name)
        require(sha(root/name)==value,"Kit digest mismatch "+name)
    files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.name!=".DS_Store"}
    require(files==checked|{"SHA256SUMS"},"Unexpected files in kit. Extract in a new directory.")
    require(sha(root/"inputs/scons-4.9.1-py3-none-any.whl")==WHEEL,"SCons wheel")
    source_inputs(root,spec)
    n = project(root/"Xcode", spec, mode=="offline")
    print("PASS", mode, "kit,",len(checked),"verified files,",n,"Godot resources")
    print("PCK SHA256",spec["pack"])
    print("Map SHA256",spec["map"])


def restore(template, path, spec):
    require(sha(template)==TEMPLATE,"Expected the verified Godot 4.8 iOS template")
    with zipfile.ZipFile(template) as z:
        for name, expected in spec["libraries"].items():
            require(safe(name) and name.endswith(".a"),"Invalid library target")
            data = z.read(name.replace("Kiln.xcframework","libgodot.ios.release.xcframework"))
            require(digest(data)==expected,"Unexpected library "+name)
            out = path/name
            out.parent.mkdir(parents=True,exist_ok=True)
            with out.open("xb") as f:
                f.write(data)
    project(path,spec)


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--ipa",type=Path)
    arg.add_argument("--restore",nargs=2,type=Path,metavar=("IOS_ZIP","STAGED_XCODE"))
    args=arg.parse_args()
    spec=json.loads((BASE/"build.json").read_text("utf8"))
    if args.ipa:
        archive, pilot=inspect_ipa(args.ipa,spec)
        print("PASS unsigned ARM64 iOS device app and virtual BF framework. Northbank PCK matched.")
        print("IPA SHA256",archive)
        print("Pilot SHA256",pilot)
        print("PCK SHA256",spec["pack"])
        print("Signing, installation, live radio and device timing remain untested.")
    elif args.restore:
        restore(*args.restore,spec)
    else:
        verify(BASE,spec)


if __name__=="__main__":
    try:
        main()
    except (OSError,KeyError,IndexError,ValueError,TypeError,struct.error,zipfile.BadZipFile,plistlib.InvalidFileException) as exc:
        sys.exit("Verification failed: "+str(exc))
