"""Inspect an unsigned NB1 archive with the trusted NB1 source verifier."""
import argparse
from pathlib import Path
import runpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path, help="trusted checkout at 232be5a")
parser.add_argument("ipa", type=Path)
args = parser.parse_args()
verifier = runpy.run_path(str(args.source / "tools/ios/kit/verify.py"))
package, pilot = verifier["inspect_ipa"](args.ipa, {
    "pack": "1b174b27dc6a07dab32a036944b6d86afb030a6c8d6f3a183f90a892d940a525",
    "map": "2c87a769c0975a6c40f7415bbbad407da14d85eb059ab6ff10f8d642438ac65f",
})
print("IPA SHA256", package)
print("Pilot SHA256", pilot)
if package != "77eff79e40696947415a4e0ea01bf6f762b621a59e067bae5f7302594065f594":
    raise SystemExit("Different archive from the original NB1 IPA")
print("PASS original unsigned NB1 device package")
