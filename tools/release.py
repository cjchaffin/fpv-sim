"""Promote a tested package without replacing any previous version."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = {"Kiln.exe", "Kiln.pck", "kiln.dll", "bf_flight.dll", "Betaflight-App.zip"}
CARD = "Flight card.txt"
SUMS = "Checksums.sha256"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1<<20), b""):
            h.update(block)
    return h.hexdigest()


def manifest(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob("*"))
            if p.is_file() and p != root / SUMS}


def check_notices(source):
    wanted = manifest(ROOT / "licenses")
    wanted.update({"Firmware/" + key: value for key, value in manifest(ROOT / "firmware/licenses").items()})
    present = manifest(source / "Licenses")
    for name in ("Godot-LICENSE.txt", "Firmware/GPL-3.0.txt", "Firmware/NOTICE.txt",
                 "Runtime.txt", "Companion.txt", "App/Dependencies.txt", "Poly-Haven.txt"):
        if name not in wanted:
            raise ValueError(f"Missing source notice {name}")
    if present != wanted:
        raise ValueError("Candidate licenses differ from reviewed source notices.")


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


def flight_card(version):
    card = (ROOT / "tools" / CARD).read_text(encoding="utf8").replace("@BUILD@", version)
    return card.replace("\n", "\r\n").encode("utf-8-sig")


def promote(work, candidate, version):
    if not work.is_absolute() or work.name != "work" or work.resolve().is_relative_to(ROOT):
        raise ValueError("Pass the absolute local work folder")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", candidate):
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
    check_notices(source)
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-z0-9]+)?", version):
        raise ValueError("Use a numeric version with an optional suffix")
    exported = work / "out" / candidate
    record = json.loads((work / "out" / (candidate + ".json")).read_text(encoding="utf8"))
    if record["build"] != candidate or digest(exported / "Main.gd") != record["inputs"]["Main.gd"]:
        raise ValueError("Candidate identity or input script changed after export.")
    if 'const BUILD="'+version+'"' not in (exported / "Main.gd").read_text(encoding="utf8"):
        raise ValueError("Version mismatch with exported game")
    dest = ROOT / "outputs/Play" / version
    if dest.exists() or dest.resolve().parent != ROOT / "outputs/Play":
        raise FileExistsError(dest)
    hashes = manifest(source)
    if hashes != record["outputs"]:
        raise ValueError("Candidate changed after export. Rebuild and test in a new stage.")
    card_bytes = flight_card(version)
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
