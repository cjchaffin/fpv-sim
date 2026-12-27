"""Stage the unchanged portions of the Windows simulator that NB4 consumes."""
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
SHARED = """catalog/Catalog.gd catalog/Fleet.gd catalog/PartsData.gd aircraft/ModesView.gd
practice/Recording.gd practice/Library.gd practice/Spots.gd practice/Ghost.gd practice/Ghost.gdshader race/Course.gd
race/GateRenderer.gd race/RaceLoop.gd""".split()


def stage(target):
    target = Path(target).resolve()
    if ROOT in (target, *target.parents):
        raise ValueError("Use a separate staging directory")
    for path in SHARED:
        (target / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "game" / path, target / path)
    # Course validation needs only Northbank's key and width. No other world
    # scripts, map data, or custom course catalogue enters this project.
    (target / "site").mkdir(exist_ok=True)
    (target / "site/World.gd").write_bytes(
        b'extends RefCounted\nconst KEYS = ["Northbank"]\nstatic func limit(_location: int) -> float:\n\treturn 255.\n')
    courses = (ROOT / "game/race/StockCourses.gd").read_text(encoding="utf8")
    first = courses.index("const Course")
    last = courses.index("static func _tideway_cranes")
    assert "_northbank_apron()" in courses[first:last] and courses[first:last].count("\n\t\t\t_gate(") == 8
    (target / "race/StockCourses.gd").write_bytes(
        ("extends RefCounted\n" + courses[first:last].rstrip() + "\n").encode("utf8"))


if __name__ == "__main__":
    stage(sys.argv[1])
