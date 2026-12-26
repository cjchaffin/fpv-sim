"""Promote a tested package without replacing any previous version."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = {"Kiln.exe", "Kiln.pck", "kiln.dll", "bf_flight.dll", "Betaflight-App.zip"}
CARD = "Flight card.txt"
SUMS = "Checksums.sha256"


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def manifest(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob("*"))
            if p.is_file() and p.name != SUMS}


def verify(path):
    expected = {}
    for row in (path / SUMS).read_text(encoding="utf8").splitlines():
        checksum, name = row.split("  ", 1)
        if name in expected or not re.fullmatch("[a-f0-9]{64}", checksum):
            raise ValueError("Invalid checksum entry")
        expected[name] = checksum
    if not PAYLOAD.issubset(expected) or CARD not in expected or manifest(path) != expected:
        raise RuntimeError("Package differs from its manifest.")
    print("Verified", len(expected), "files at", path)


def promote(work, candidate, version):
    if not work.is_absolute() or work.name != "work" or work.resolve().is_relative_to(ROOT):
        raise ValueError("Pass the absolute local work folder")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]+", candidate):
        raise ValueError("Pass a stage directory name")
    source = work / "stage" / candidate
    if source.resolve().parent != work.resolve() / "stage":
        raise ValueError("Unexpected source")
    if {p.name for p in source.iterdir()} != PAYLOAD | {"Licenses"}:
        raise ValueError("Unexpected or missing files in stage")
    for p in source.rglob("*"):
        if p.is_symlink() or not p.resolve().is_relative_to(source.resolve()):
            raise ValueError("Package contains a link")
        if p.is_file() and p.name not in PAYLOAD and p.suffix.lower() != ".txt":
            raise ValueError("Unexpected license material")
    for name in ("Godot-LICENSE.txt", "Firmware/GPL-3.0.txt", "Firmware/NOTICE.txt"):
        if not (source / "Licenses" / name).is_file():
            raise ValueError("Missing licenses")
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-z0-9]+)?", version):
        raise ValueError("Use a numeric version with an optional suffix")
    if 'const BUILD="'+version+'"' not in (work / "sim-bf/Main.gd").read_text(encoding="utf8"):
        raise ValueError("Version mismatch with scratch build")
    dest = ROOT / "outputs/Play" / version
    if dest.exists() or dest.resolve().parent != ROOT / "outputs/Play":
        raise FileExistsError(dest)
    hashes = manifest(source)
    card = (ROOT / "tools" / CARD).read_text(encoding="utf8").replace("@BUILD@", version)
    card_bytes = card.replace("\n", "\r\n").encode("utf-8-sig")
    hashes[CARD] = hashlib.sha256(card_bytes).hexdigest()
    dest.mkdir(parents=True, exist_ok=False)
    for name in sorted(PAYLOAD):
        shutil.copy2(source / name, dest / name)
    shutil.copytree(source / "Licenses", dest / "Licenses")
    (dest / CARD).write_bytes(card_bytes)
    (dest / SUMS).write_text("".join(f"{s}  {n}\n" for n, s in sorted(hashes.items())), encoding="utf8")
    verify(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("candidate")
    parser.add_argument("version")
    args = parser.parse_args()
    promote(args.work, args.candidate, args.version)
