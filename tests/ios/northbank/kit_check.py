"""Exercise NB4-R1 verifier failure paths on in-memory parser fixtures.

No executable code, signing operation, packaged app or hardware is involved.
The actual archives and static libraries are checked separately by verify.py.
"""
import io
import json
from pathlib import Path
import plistlib
import struct
import sys
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"tools/ios"))
from kit import verify


def negative(reason, call):
    try:
        call()
    except (ValueError,KeyError,struct.error,zipfile.BadZipFile) as ex:
        if reason not in str(ex):
            raise AssertionError(f"Unexpected diagnostic for {reason}") from ex
        return
    raise AssertionError("Verifier missed " + reason)


def header(kind, platform=2, minimum=17, cpu=0x0100000C, signature=False):
    # No code section. Supply the individual load commands the parser reads.
    commands = [struct.pack("<6I",0x32,24,platform,minimum<<16,0,0)]
    if kind==6:
        path=b"@rpath/Pilot.framework/Pilot\0".ljust(32,b"\0")
        commands.append(struct.pack("<6I",0xD,24+len(path),24,0,0,0)+path)
    if signature:
        commands.append(struct.pack("<4I",0x1D,16,0,0))
    raw=b"".join(commands)
    return struct.pack("<8I",0xFEEDFACF,cpu,0,kind,len(commands),len(raw),0,0)+raw+b"_kiln_init\0_bf_step\0_bf_step_mode\0_bf_get_settings\0"


def member_checks(spec, pck):
    app,fw=verify.APP,verify.FW
    info=dict(CFBundleIdentifier=verify.ID, CFBundlePackageType="APPL",
              CFBundleSupportedPlatforms=["iPhoneOS"], CFBundleExecutable="Kiln",
              CFBundleShortVersionString="1.0.5", CFBundleDisplayName="Kiln NB4",
              UISupportedInterfaceOrientations=["UIInterfaceOrientationLandscapeLeft"],
              MinimumOSVersion="17.0", NSLocalNetworkUsageDescription=verify.RADIO)
    pilot=dict(CFBundleIdentifier=verify.ID+".pilot",CFBundleExecutable="Pilot",CFBundlePackageType="FMWK")
    binary = header(6)

    def inspect(extra=None,meta=None,execute=True):
        entries = {app+"Info.plist":plistlib.dumps(dict(info,**(meta or {}))),
                   fw+"Info.plist":plistlib.dumps(pilot),app+"Kiln":header(2),
                   fw+"Pilot":binary,app+"Kiln.pck":pck}
        entries.update(extra or {})
        data=io.BytesIO()
        with zipfile.ZipFile(data,"w") as z:
            for name,buf in entries.items():
                item=zipfile.ZipInfo(name)
                item.external_attr=(0o100755 if execute else 0o100644)<<16
                z.writestr(item,buf)
        with patch.object(verify,"sha",side_effect=lambda f:verify.digest(f.getbuffer())):
            return verify.inspect_ipa(data,spec)

    _,h=inspect()
    if h!=verify.digest(binary):
        raise AssertionError("Fixture readback")
    negative("identity",lambda:inspect(meta=dict(CFBundleIdentifier="org.kiln.practice")))
    negative("identity",lambda:inspect(meta=dict(CFBundleIdentifier="org.kiln.practice.northbank")))
    negative("NB4-R1 version",lambda:inspect(meta=dict(CFBundleShortVersionString="1.0.1")))
    negative("NB4-R1 version",lambda:inspect(meta=dict(CFBundleShortVersionString="1.0.4")))
    negative("native entry",lambda:inspect({fw+"Pilot":binary.replace(b"_bf_step_mode",b"_old_stepmode")}))
    negative("native entry",lambda:inspect({fw+"Pilot":binary.replace(b"_bf_get_settings",b"_old_parameters_")}))
    negative("permission",lambda:inspect(meta=dict(NSLocalNetworkUsageDescription="")))
    negative("landscape",lambda:inspect(meta=dict(UISupportedInterfaceOrientations=[])))
    negative("Unexpected provisioning",lambda:inspect({app+"embedded.mobileprovision":b""}))
    negative("Duplicate",lambda:inspect({app+"kiln.pck":b""}))
    negative("unsafe",lambda:inspect({app+"../extra":b""}))
    negative("Expected exactly one",lambda:inspect({app+"extra.pck":b""}))
    negative("game pack changed",lambda:inspect({app+"Kiln.pck":b"GDPC"}))
    negative("Executable missing",lambda:inspect(execute=False))
    negative("code signature",lambda:inspect({fw+"Pilot":header(6,signature=True)}))
    negative("Simulator",lambda:inspect({app+"Kiln":header(2,platform=7)}))
    negative("thin ARM64",lambda:inspect({app+"Kiln":header(2,cpu=0x01000007)}))
    negative("deployment target",lambda:inspect({fw+"Pilot":header(6,minimum=16)}))
    negative("install name",lambda:inspect({fw+"Pilot":binary.replace(b"@rpath",b"@xxxxy")}))
    negative("native entry",lambda:inspect({fw+"Pilot":binary[:-9]}))
    negative("Northbank digest",lambda:verify.pack(pck,"0"*64))
    corrupt=bytearray(pck)
    corrupt[112]^=1
    negative("PCK checksum",lambda:verify.pack(corrupt,spec["map"]))
    negative("Trailing PCK",lambda:verify.pack(pck+b"\0",spec["map"]))
    print("PASS verifier fixtures, 23 rejected cases. No compiled Apple executable was tested.")


if __name__=="__main__":
    path=Path(sys.argv[1])
    manifest=json.loads((path/"build.json").read_text("utf8"))
    verify.verify(path,manifest)
    member_checks(manifest,(path/"Xcode/Kiln.pck").read_bytes())
